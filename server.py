import hashlib, json, math, random, time, threading, secrets, sqlite3, os, argparse, copy
from collections import deque, Counter
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from rules import *
from encounters import *
ROOT=Path(__file__).parent
lock=threading.RLock()
rooms={}
rng=random.Random()
db=sqlite3.connect(os.environ.get('AETHER_DB',str(ROOT/'save.db')),check_same_thread=False)
db.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS bank(token TEXT PRIMARY KEY,gold INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS profiles(token TEXT PRIMARY KEY,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS character_accounts(token TEXT PRIMARY KEY,account TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS market(id TEXT PRIMARY KEY,seller TEXT NOT NULL,price INTEGER NOT NULL,item TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS archive(id INTEGER PRIMARY KEY,kind TEXT,data TEXT);
CREATE TABLE IF NOT EXISTS expeditions(code TEXT PRIMARY KEY,data TEXT NOT NULL);
""")
db.commit()

def account_for(t):
    row=db.execute('SELECT account FROM character_accounts WHERE token=?',(t,)).fetchone()
    return row[0] if row else t

def bank(t):
    t=account_for(t)
    row=db.execute('SELECT gold FROM bank WHERE token=?',(t,)).fetchone()
    return row[0] if row else 0
def save(t,g):
    t=account_for(t)
    db.execute('INSERT OR REPLACE INTO bank VALUES(?,?)',(t,g))
def profile(t):
    row=db.execute('SELECT data FROM profiles WHERE token=?',(t,)).fetchone()
    return json.loads(row[0]) if row else {}
def persist(t,p):
    sync_relic(p)
    prune_favorites(p)
    fields=('name','cls','secondary','level','xp','items','weapon','armor','pack','profession','skill','runes','stance','technique','ancestry','generation','relic','gold','materials','spell_form','spell_modifier','mastery','potions','resources','profession_levels','known_runes','greater_potions','order_escrow','equipment_escrow','grimoire','lineage','talent','worthiness','circle_open','circle_rank','circle_uses','training_open','style_moves','augmentation','martial_hits','favorites','backup_weapon','active_weapon_slot','mythic_materials','spell_links','spell_name','style_conditions','styles','style_name','unlocked_augments','tonics')
    db.execute('INSERT OR REPLACE INTO profiles VALUES(?,?)',(t,json.dumps({k:p[k] for k in fields})))
HUB_MAP=sanctuary_map()
HUB_SPAWN=(2.5,9.5)
ALTAR_SPAWN=(18.8,9.5)
# One authoritative station layout, used for interaction checks and client props.
STATIONS={
    'merchant':dict(title='Expedition quartermaster',kind='MerchantTable',x=3.5,y=4.5,size=1.1),
    'blacksmith':dict(title='Master Orvan — Blacksmith',kind='BlacksmithNPC',x=3.5,y=7.5,size=1.05),
    'forge':dict(title='Forge & Anvil',kind='Forge',x=3.5,y=4.5,size=1.1),
    'alchemy':dict(title='Alchemy laboratory',kind='AlchemyBench',x=3.5,y=14.5,size=1.05),
    'enchant':dict(title='Enchanting altar',kind='OrbPedestal',x=9.5,y=4.5,size=1.15),
    'rune':dict(title='Rune lectern',kind='RuneLectern',x=5.5,y=15.5,size=1.05),
    'martial':dict(title='Martial training',kind='GuardianStatue',x=13.5,y=4.5,size=1.25),
    'tailoring':dict(title='Tailoring workbench',kind='MerchantTable',x=9.5,y=15.5,size=1),
    'armory':dict(title='Equipment armory',kind='AbandonedGear',x=13.5,y=15.5,size=1),
    'bank':dict(title='Account bank',kind='RichChest',x=4,y=10.5,size=.9),
    'exchange':dict(title='Aether Exchange',kind='MerchantTable',x=18.5,y=4.5,size=1),
    'library':dict(title='Community library',kind='Bookcase',x=19.5,y=15.5,size=1.45),
    'guild':dict(title='Profession guild',kind='StudyDesk',x=3.5,y=7.5,size=1.05),
    'altar':dict(title='Ancestral altar',kind='Altar',x=20.5,y=9.5,size=2.5),
}
BROWSER_STATIONS=('merchant','blacksmith','rune','martial','armory','bank','exchange','library','altar')
STANDALONE_ACTIONS=frozenset(('craft','order','fulfill_order','cancel_order','request_equipment','accept_equipment','cancel_equipment','reject_equipment','forge_mythic','temper','salvage','brew','inscribe_words','assemble_equipment','profession'))
SUPPLY_PRICES={'potion':8,'greater_potion':18,'mana_tonic':12,'stamina_tonic':12,'cleansing_tonic':12,'pack':60,'bag':150}
PROFESSION_STATIONS={'Smithing':'forge','Alchemy':'alchemy','Enchanting':'enchant','Tailoring':'tailoring','Runecrafting':'rune'}
STATION_ACTIONS={
    'purchase_supply':'merchant','repair_gear':'merchant','commission_weapon':'blacksmith',
    'forge_mythic':'forge','temper':'forge','salvage':'forge','brew':'alchemy','inscribe_words':'enchant',
    'spellbook':'rune','train_style':'martial','clear_style':'martial','stance':'martial','multiclass':'martial',
    'assemble_equipment':'armory','appearance':'armory','profession':'guild','fulfill_order':'guild','cancel_order':'guild',
    'deposit':'bank','withdraw':'bank','sell':'exchange','list':'exchange','buy':'exchange',
    'publish':'library','publish_spell':'library','recover':'library','heal':'altar','reforge':'altar','equip_relic':'altar'
}
def station_for_action(action,q):
    if action in ('craft','order'):
        recipe=RECIPES.get(q.get('value'))
        if not recipe:raise ValueError('Unknown recipe')
        return PROFESSION_STATIONS[recipe[0]]
    return STATION_ACTIONS.get(action)

def station_near(r,p,key,facing=False):
    info=STATIONS.get(key)
    if not in_hub(r) or info is None:return False
    dx,dy=info['x']-p['x'],info['y']-p['y']
    return math.hypot(dx,dy)<=2.2 and sight(r,p['x'],p['y'],info['x'],info['y']) and (not facing or abs((math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi)<=.95)

def enter_station(r,p,key):
    if not station_near(r,p,key,True) or (p['hp']<=0 and key!='altar'):
        raise ValueError('Face the nearby sanctuary station')
    p['station']=key;p['ready']=False;p['guard']=False;p['warding']=False
    p['notice']='At '+STATIONS[key]['title']

def require_station(r,p,action,q):
    key=station_for_action(action,q)
    if key and (p.get('station')!=key or not station_near(r,p,key)):
        raise ValueError('Visit '+STATIONS[key]['title']+' in the cathedral')

def in_hub(r): return r.get('safe',False) and r.get('hub',False)
def world_map(r): return HUB_MAP if in_hub(r) else r['map']
def tile_at(r,x,y):
    grid=world_map(r)
    return grid[int(y)][int(x)] if math.isfinite(x) and math.isfinite(y) and 0<=x<len(grid[0]) and 0<=y<len(grid) else '#'
def walk(r,x,y):
    return tile_at(r,x,y)=='.'
def clear(r,x,y):
    return all(walk(r,x+dx,y+dy) for dx,dy in [(-.16,-.16),(.16,-.16),(-.16,.16),(.16,.16)])
def sight(r,x,y,xx,yy,solid_floor=False):
    d=math.hypot(xx-x,yy-y)
    n=max(1,math.ceil(d*8))
    return all(tile_at(r,x+(xx-x)*i/n,y+(yy-y)*i/n) in ('.' if solid_floor else '.O') for i in range(n+1))
def active(r):
    return [p for p in r['players'].values() if time.monotonic()-p['seen']<25 and p['hp']>0]
ROOM_FIELDS=('seed','wave','floor','safe','status','wipe','cleared','theme','chests','generator_version','traps','hub','boss_markers','party_limit','solo_owner')
RUNTIME_FIELDS=('name','x','y','a','hp','mana','stamina','stones')
THEMES=('Crypt of Embers','Glacial Catacombs','Scholastic Undercroft','Serpent Cistern','Veiled Archive','Silver Ossuary','Obsidian Halls')
REGIONAL_ENEMIES={
    'Crypt of Embers':('Cinder Husk',),
    'Glacial Catacombs':('Rimebound Guardian',),
    'Scholastic Undercroft':('Inkbound Familiar','Failed Conjuration'),
    'Serpent Cistern':('Jade Serpent','Drowned Custodian'),
    'Veiled Archive':('Hourglass Revenant','Silent Archivist'),
}
THEME_DESCRIPTIONS={
    'Crypt of Embers':'Warm sandstone, forgotten tombs and orange torchlight.',
    'Glacial Catacombs':'Cold slate, frost and ancient spectral guardians.',
    'Scholastic Undercroft':'Damp castle masonry, abandoned study alcoves and potion chambers.',
    'Serpent Cistern':'Emerald stone, carved serpents, submerged foundations and turquoise fire.',
    'Veiled Archive':'Black glazed tiles, sealed arcane inscriptions and violet-lit astronomical relics.',
    'Silver Ossuary':'Pale limestone and weathered burial halls.',
    'Obsidian Halls':'Dark volcanic masonry and violet shadows.',
}

def new_room(code=None):
    seed=rng.randrange(2**31)
    r=dict(seed=seed,map=dungeon(seed,9,THEMES[0]),generator_version=9,hub=True,wave=0,floor=1,theme=THEMES[0],safe=True,enemies=[],players={},status='Gather your party',wipe=False,orders=[],equipment_orders=[],party_limit=4,solo_owner=None,chat=[],pings=[],leader=None,cleared=0,resume_slots={},saved_at=0,chests=[],traps=[],boss_markers=[])
    if code:
        row=db.execute('SELECT data FROM expeditions WHERE code=?',(code,)).fetchone()
        if row:
            stored=json.loads(row[0]);r.update(stored)
            r['generator_version']=stored.get('generator_version',1)
            r['hub']=stored.get('hub',bool(stored.get('safe') and (stored.get('wave',0)==0 or stored.get('wipe'))))
            if r['hub'] and 'hub' not in stored:
                for slot in r['resume_slots'].values():slot.update(x=HUB_SPAWN[0],y=HUB_SPAWN[1],a=0)
            r['map']=dungeon(r['seed'],r['generator_version'],r['theme'])
            for e in r['enemies']:
                e.update(windup=0,next=0,animation='idle',animation_at=0,animation_until=0)
                for key in ('burn_until','burn_next','burn_owner','slow_until','reveal_until'): e.pop(key,None)
            if not r['hub'] and not r['wipe'] and not floor_is_playable(r,require_arena=not bool(r['enemies'])):
                validate_floor(r)
                for slot in r['resume_slots'].values():slot.update(x=2.5,y=2.5,a=0)
                if not r['safe']:
                    r['browser_edition']=True
                    r['wave']=max(0,r['wave']-1)
                    # Regenerate the current encounter while keeping completed-floor credit.
                    spawn(r,advance=False)
            r['status']='Expedition restored' if not r['safe'] else r['status']
    return r

def checkpoint(code,r,now=None):
    now=time.monotonic() if now is None else now
    slots=dict(r['resume_slots']) if not r['safe'] else {}
    slots.update({t:{k:p[k] for k in RUNTIME_FIELDS} for t,p in r['players'].items()})
    payload={k:r[k] for k in ROOM_FIELDS}
    payload['enemies']=r['enemies'];payload['resume_slots']=slots
    db.execute('INSERT OR REPLACE INTO expeditions VALUES(?,?)',(code,json.dumps(payload)))
    r['saved_at']=now

def restore_player(r,t,p):
    slot=r['resume_slots'].pop(t,None)
    if slot:
        p.update(slot)
        p.setdefault('stones',3)
        if not clear(r,p['x'],p['y']): p['x'],p['y']=HUB_SPAWN if in_hub(r) else (2.5,2.5)
        p['hp']=max(0,min(p['maxhp'],p['hp']))
        p['mana']=max(0,min(p['maxmana'],p['mana']))
        p['stamina']=max(0,min(100,p['stamina']))
        p['notice']='Expedition resumed'
    elif in_hub(r): p['x'],p['y']=HUB_SPAWN
    if in_hub(r) and p['hp']<=0:p['x'],p['y']=ALTAR_SPAWN;p['a']=0
    p['station']=None
    return p

def theme_for_floor(floor):
    return DRAGON_THEMES[dragon_element(floor)] if boss_for(floor)=='Dragon' else THEMES[(floor-1)%len(THEMES)]

def generator_for_floor(floor):
    # Rotate four exploration styles independently of the regional visual theme.
    return (9,11,13,15,17,19)[(floor-1+(floor-1)//4)%6]+int(bool(boss_for(floor)))

def advance_floor(r):
    r['floor']+=1;r['seed']=rng.randrange(2**31);r['generator_version']=generator_for_floor(r['floor'])
    r['theme']=theme_for_floor(r['floor']);r['map']=dungeon(r['seed'],r['generator_version'],r['theme'])
    r.pop('navigation',None);r.pop('floor_exit',None)
    for p in r['players'].values(): p.update(x=2.5,y=2.5,a=0)
    for slot in r['resume_slots'].values(): slot.update(x=2.5,y=2.5,a=0)
    r['status']='Descended to '+r['theme']

def new_player(q,t):
    cls=q.get('cls','Warrior')
    if cls not in CLASSES: raise ValueError('Unknown class')
    ancestry=q.get('ancestry','Random')
    if ancestry!='Random' and ancestry not in ANCESTRIES: raise ValueError('Unknown ancestry')
    p=dict(cls=cls,secondary='',level=1,xp=0,items=[],weapon=item(cls),armor=item(cls,kind='Armor'),pack=0,
           profession='Smithing',skill=0,runes=['Flame'],stance='Balanced',technique='Slash',
           ancestry=rng.choice(STANDARD_ANCESTRIES) if ancestry=='Random' else ancestry,generation=1,relic=None,gold=8,materials=0,spell_form='Bolt',spell_modifier='None',mastery={},potions=0,resources={k:0 for k in RESOURCE_NAMES},profession_levels={},known_runes=['Flame','Frost','Storm','Light'],greater_potions=0,order_escrow={},equipment_escrow={},grimoire=starter_grimoire(),lineage=[],talent='None',worthiness=0,circle_open=False,circle_rank=1,circle_uses=0,training_open=False,style_moves=[],augmentation='None',martial_hits=0,favorites=['potion','greater_potion'],mythic_materials={},spell_links=[],spell_name='',style_conditions=[],styles={},style_name='',unlocked_augments=[],tonics={'mana_tonic':0,'stamina_tonic':0,'cleansing_tonic':0})
    stored=profile(t)
    p.update(stored)
    if not stored:
        profession=q.get('profession','Smithing');palette=q.get('palette','Ash');heraldry=q.get('heraldry','None')
        style=q.get('armor_style','Plate');trim=q.get('trim','Bronze');finish=q.get('finish','Matte')
        if profession not in PROFESSIONS or palette not in PALETTES or heraldry not in HERALDRIES or style not in ARMOR_STYLES or trim not in ('Bronze','Silver','Gold') or finish not in ('Matte','Polished'):
            raise ValueError('Invalid character customization')
        p['profession']=profession
        talent=q.get('talent','None')
        if talent not in ('None','Vitality','Attunement','Resolve'):raise ValueError('Invalid starting talent')
        p['talent']=talent
        p['armor'].update(palette=palette,heraldry=heraldry,style=style,trim=trim)
        parts={key:q.get(key,'Default') for key in ARMOR_VISUALS}
        if any(value not in ARMOR_VISUALS[key] for key,value in parts.items()):raise ValueError('Invalid armor parts')
        p['armor']['visual_parts']=parts
        blade=q.get('blade_style','Original');pommel=q.get('pommel_style','Original')
        if blade not in COSMETIC_BLADES or pommel not in COSMETIC_POMMELS:raise ValueError('Invalid weapon appearance')
        p['weapon'].update(palette=palette,trim=trim,finish=finish,guard=q.get('guard_style','Cross'),grip=q.get('grip_style','Leather'),blade_style=blade,pommel_style=pommel)
        if p['weapon']['guard'] not in COSMETIC_GUARDS or p['weapon']['grip'] not in ('Leather','Cloth'):raise ValueError('Invalid weapon decoration')
    p['spell_links']=normalize_links(p['runes'],stored.get('spell_links'))
    for entry in p['grimoire'].values():entry['links']=normalize_links(entry['runes'],entry.get('links'))
    p['style_conditions']=normalize_style_conditions(p['style_moves'],stored.get('style_conditions'))
    if p['augmentation']!='None' and p['augmentation'] not in p['unlocked_augments']:p['unlocked_augments'].append(p['augmentation'])
    if 'backup_weapon' not in p:
        p['backup_weapon']=item(p['cls'],kind=SIDEARMS[p['cls']])
        if not stored:p['backup_weapon'].update({key:p['weapon'][key] for key in ('palette','trim','finish','guard','grip','blade_style','pommel_style')})
    p.setdefault('active_weapon_slot','primary')
    if stored and 'training_open' not in stored:p['training_open']=True
    # Existing spellbooks remain available after migration.
    if stored and 'circle_rank' not in stored:
        existing=[dict(runes=p['runes'],form=p['spell_form'],modifier=p['spell_modifier']),*p['grimoire'].values()]
        rank=max([1]+[max(len(entry['runes']),FORM_RANK.get(entry['form'],1),2 if entry['modifier']!='None' else 1) for entry in existing])
        p['circle_open']=True;p['circle_rank']=min(4,rank);p['circle_uses']=CIRCLE_THRESHOLDS[p['circle_rank']-1]
    for k,v in p['order_escrow'].items(): p['resources'][k]+=v
    p['order_escrow']={}
    for k,v in p['equipment_escrow'].get('cost',{}).items(): p['resources'][k]+=v
    p['equipment_escrow']={}
    hp,mana=resource_limits(p)
    p.update(name=stored.get('name') or (str(q.get('name','Adventurer')).strip()[:20] or 'Adventurer'),x=2.5,y=2.5,a=0,hp=hp,mana=mana,stamina=100,
             seen=time.monotonic(),move=time.monotonic(),last=0,guard=False,guard_at=0,warding=False,ward_exhausted=False,sprinting=False,sprint_exhausted=False,ready=False,
             strike=None,animation='',notice='Welcome to the crypt',maxhp=hp,maxmana=mana,power_at=0,secondary_at=0,ward_until=0,rage_until=0,dodge_until=0,summon=None,event=0,queued_attack=False,attack_feedback='',public_id=secrets.token_hex(8),stones=3,style_index=0,style_last=0,station=None)
    return p
def expedition_info(floor):
    start=1 if floor<=3 else 4+((floor-4)//4)*4
    length=3 if start==1 else 4
    return dict(number=1 if start==1 else 2+(start-4)//4,depth=floor-start+1,total=length,
                first=start,last=start+length-1,complete=floor==start+length-1)

def floor_exit(r):
    if in_hub(r) or not r['wave'] or r['wipe']:return None
    key=(r['seed'],r['floor'],r['generator_version'])
    cached=r.get('floor_exit')
    if not cached or cached[0]!=key:
        origin=distance_map({'map':r['map']},2.5,2.5)
        x,y=max(origin,key=lambda node:(origin[node],node))
        cached=key,(x+.5,y+.5);r['floor_exit']=cached
    x,y=cached[1];final=expedition_info(r['floor'])['complete']
    return dict(x=x,y=y,available=r['safe'] and r['cleared']>=r['wave'],final=final,
                title='Return to Cathedral' if final else 'Descent to floor '+str(expedition_info(r['floor'])['depth']+1))

def descend_floor(r,p):
    out=floor_exit(r)
    if not out or not out['available'] or p['hp']<=0:raise ValueError('Clear the floor before descending')
    dx,dy=out['x']-p['x'],out['y']-p['y']
    if math.hypot(dx,dy)>2.2 or not sight(r,p['x'],p['y'],out['x'],out['y']) or abs((math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi)>.95:
        raise ValueError('Approach and face the descent')
    p['ready']=True;p['notice']='Ready at the '+('extraction gate' if out['final'] else 'descent')
    party=active(r)
    if party and all(hero['ready'] and math.hypot(hero['x']-out['x'],hero['y']-out['y'])<=2.2 for hero in party):
        if out['final']:
            r['hub']=True
            for hero in r['players'].values():
                x,y=ALTAR_SPAWN if hero['hp']<=0 else HUB_SPAWN
                hero.update(x=x,y=y,a=0,ready=False,station=None,notice='Expedition completed — returned to the cathedral')
            r['status']='Expedition completed — next dungeon revealed'
        else:spawn(r)

def floor_is_playable(r,require_arena=True):
    grid=r['map']
    if len(grid)<5 or min(map(len,grid))<5 or grid[2][2]!='.':return False
    reachable=distance_map({'map':grid},2.5,2.5)
    if len(reachable)!=sum(row.count('.') for row in grid):return False
    if sum(d>=8 for d in reachable.values())<36 or max(reachable.values())<16:return False
    if require_arena and boss_for(r['floor']):
        return any(d>=8 and all((x+i,y+j) in reachable for i in range(-3,4) for j in range(-3,4))
                   for (x,y),d in reachable.items())
    return True

def validate_floor(r):
    for attempt in range(5):
        if floor_is_playable(r):return
        r['seed']=(r['seed']+104729)%2**31
        if attempt==3:r['generator_version']=18 if boss_for(r['floor']) else 17
        r['map']=dungeon(r['seed'],r['generator_version'],r['theme'])
        r.pop('navigation',None);r.pop('floor_exit',None)
    raise ValueError('Could not generate a traversable floor')

def spawn(r,advance=True):
    for order in list(r['equipment_orders']): close_equipment_order(r,order,'Expedition started')
    if advance and r['wave'] and r['cleared']>=r['wave']: advance_floor(r)
    if r.get('browser_edition'):validate_floor(r)
    r['hub']=False;r['hazards']=[];r['boss_markers']=[]
    for p in r['players'].values():p.update(x=2.5,y=2.5,a=0,station=None)
    r['wave']+=1; r['safe']=False; r['wipe']=False
    party=active(r)
    origin=distance_map(r,2.5,2.5)
    # Avoid spawning next to adventurers and distribute enemies among different paths.
    cells=[(x+.5,y+.5) for (x,y),distance in origin.items() if distance>=8
           and all(math.hypot(x+.5-p['x'],y+.5-p['y'])>=4 for p in party)]
    if len(cells)<24:
        cells=[(x+.5,y+.5) for (x,y),distance in origin.items() if distance>=8]
    rng.shuffle(cells)
    boss_kind=boss_for(r['floor'])
    count=min(22,2+r['wave']+2*(len(party)-1))
    if boss_kind:count=min(5,max(2,count//2))
    r['enemies']=[]
    # Hidden chest identity is server-owned and never included in a client snapshot.
    r['chests']=[]
    chest_cells=[(x+.5,y+.5) for (x,y),distance in origin.items() if distance>=6
                 and sum(walk(r,x+.5+dx,y+.5+dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))<=2]
    rng.shuffle(chest_cells)
    # Prefer separated alcoves for optional exploration.
    selected=[]
    exit_tile=floor_exit(r)
    for x,y in chest_cells:
        if exit_tile and math.hypot(x-exit_tile['x'],y-exit_tile['y'])<2:continue
        if all(math.hypot(x-ax,y-ay)>=6 for ax,ay in selected): selected.append((x,y))
        if len(selected)==(4 if r['floor']>=4 else 3): break
    for i,(x,y) in enumerate(selected):
        r['chests'].append(dict(id=i,x=x,y=y,state='closed',mimic=(r['wave']>=2 and i==1 and r['wave']%3==2)))
    # Keep chests and initial enemy positions distinct.
    occupied={(ch['x'],ch['y']) for ch in r['chests']}
    cells=[cell for cell in cells if cell not in occupied]
    if r.get('browser_edition') and not boss_kind:
        # An alerted scout follows an actual walkable route out of the first chamber.
        scout=min((node for node in origin if origin[node]>=5 and (node[0]+.5,node[1]+.5) not in occupied),key=origin.get)
        lead=(scout[0]+.5,scout[1]+.5)
        cells=[lead]+[cell for cell in cells if cell!=lead]
    for i,(x,y) in enumerate(cells[:count]):
        kind='Warden' if r['wave']%3==0 and i==0 else ('Archer' if r['wave']>=2 and i%4==2 else 'Sentinel' if r['wave']>=4 and i%4==3 else 'Stalker' if i%3==1 else 'Skeleton')
        region_enemies=REGIONAL_ENEMIES.get(r['theme'],())
        if kind=='Stalker' and region_enemies:kind=region_enemies[i%len(region_enemies)]
        hp=22+r['wave']*6+(65 if kind=='Warden' else 20 if kind=='Sentinel' else 0)
        r['enemies'].append(dict(id=i,x=x,y=y,a=0,hp=hp,maxhp=hp,kind=kind,windup=0,next=0,learn={},frame=0))
    if r.get("browser_edition") and not boss_kind:r["enemies"][0]["alert"]=True
    if boss_kind:
        # Choose a broad, reachable chamber so the modular targets have room.
        arena_cells=[(x+.5,y+.5) for (x,y),d in origin.items() if d>=8]
        arena=[cell for cell in arena_cells if all(walk(r,cell[0]+dx,cell[1]+dy) for dx in (-1,0,1) for dy in (-1,0,1))]
        if r['generator_version'] in (6,8,10,12,14,16,18,20):
            broad=[cell for cell in arena if all(walk(r,cell[0]+dx,cell[1]+dy) for dx in range(-3,4) for dy in range(-3,4))]
            if broad:arena=broad
        if arena:
            x,y=max(arena,key=lambda xy:origin.get((int(xy[0]),int(xy[1])),0))
            r['enemies']=[e for e in r['enemies'] if math.hypot(e['x']-x,e['y']-y)>2.7 and e['kind']!='Warden']
            r['enemies'].extend(boss_parts(boss_kind,x,y,next_id(r['enemies']),r['wave'],len(party),r['floor'],lambda xx,yy:walk(r,xx,yy)))
    # Eligible fallen adventurers can appear as spectral opponents.
    if r['wave']>1 and cells and len(r['enemies'])<23:
        for eid,data in db.execute("SELECT id,data FROM archive WHERE kind='Echo' ORDER BY id DESC LIMIT 30"):
            echo=json.loads(data)
            if not echo['recovered'] and echo['wave']<=r['wave']:
                x,y=cells[-1];hp=30+r['wave']*8
                r['enemies'].append(dict(id=next_id(r['enemies']),x=x,y=y,a=0,hp=hp,maxhp=hp,kind='Echo',windup=0,next=0,learn={},echo=eid,frame=0))
                break
    r['traps']=[]
    occupied.update((e['x'],e['y']) for e in r['enemies'])
    if r['wave']>=2:
        trap_cells=[cell for cell in cells if cell not in occupied]
        for x,y in trap_cells[:min(3,1+r['wave']//4)]:
            r['traps'].append(dict(id=len(r['traps']),x=x,y=y,rune=rng.choice(['Flame','Frost','Storm','Void']),state='armed'))
    r['status']='Hunt '+encounter_label(r['floor']) if boss_kind else 'Survive the wave in '+r['theme']
    for p in party:
        p['ready']=False;p['stones']=3
        for key in ('grab_until','slow_until','silence_until','venom_until','venom_next','void_until','parry_until'):p.pop(key,None)
def interact_chest(r,t,p):
    if in_hub(r) or r['wave']==0 or r['wipe'] or p['hp']<=0: raise ValueError('Explore the dungeon to open a chest')
    candidates=[]
    for chest in r['chests']:
        if chest['state']!='closed': continue
        dx,dy=chest['x']-p['x'],chest['y']-p['y']
        distance=math.hypot(dx,dy)
        angle=(math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi
        if distance<2 and abs(angle)<.85 and sight(r,p['x'],p['y'],chest['x'],chest['y']):
            candidates.append((distance,chest))
    if not candidates: raise ValueError('Face a nearby unopened chest')
    chest=min(candidates,key=lambda pair:pair[0])[1]
    if chest['mimic']:
        chest['state']='revealed'
        r['hub']=False;r['safe']=False;r['status']='Mimic awakened — defeat it before departing'
        for hero in r['players'].values(): hero['ready']=False
        hp=55+r['wave']*9
        r['enemies'].append(dict(id=max((e['id'] for e in r['enemies']),default=-1)+1,
            x=chest['x'],y=chest['y'],a=p['a']+math.pi,hp=hp,maxhp=hp,kind='Mimic',
            windup=0,next=time.monotonic()+.8,learn={},frame=0,chest=chest['id'],reveal_until=time.monotonic()+.6))
        p['notice']='The chest is alive!'
    else:
        chest['state']='opened'
        p['gold']+=12+r['wave']*3
        if not r.get('browser_edition'):p['materials']+=2
        else: smith_drops(p,r,3)
        gear=give_loot(p,r,treasure=True)
        p['potions']+=1
        if rng.random()<.25:p['greater_potions']+=1
        if r['floor']>=2 and rng.random()<.23:
            missing=[rune for rune in DISCOVERABLE_RUNES if rune not in p['known_runes']]
            if missing:p['known_runes'].append(missing[0])
        if r.get('browser_edition'):
            for ally_token,ally in r['players'].items():
                if ally is p or ally not in active(r) or math.hypot(ally['x']-chest['x'],ally['y']-chest['y'])>5:continue
                give_loot(ally,r,treasure=True);ally['potions']+=1;ally['gold']+=5;ally['notice']='Shared treasure recovered';persist(ally_token,ally)
        p['notice']='Treasure: '+(gear['material']+' '+gear['kind']+(' · '+gear['enchant'] if gear['enchant']!='None' else '') if gear else 'gold (backpack full)')+' · potion recovered'
    persist(t,p)

ARCANE_CLASSES={'Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Spellsword'}

def detonate_trap(r,trap):
    if trap['state']!='armed': return
    trap['state']='spent'
    for token,hero in r['players'].items():
        if hero['hp']<=0 or math.hypot(hero['x']-trap['x'],hero['y']-trap['y'])>1.2: continue
        if not sight(r,trap['x'],trap['y'],hero['x'],hero['y']): continue
        damage=18+r['wave']*2
        if trap['rune']=='Frost': hero['stamina']=max(0,hero['stamina']-25)
        elif trap['rune']=='Storm': hero['mana']=max(0,hero['mana']-20)
        hero['hp']=max(0,hero['hp']-damage)
        hero['notice']='Triggered '+trap['rune']+' rune'
        if hero['hp']==0: death(token,hero,r)
        persist(token,hero)

def interact_trap(r,t,p,throw=False):
    if p['hp']<=0 or r['wipe'] or in_hub(r): raise ValueError('Cannot interact with a rune')
    reach=5 if throw else 1.7
    targets=[]
    for trap in r['traps']:
        if trap['state']!='armed': continue
        dx,dy=trap['x']-p['x'],trap['y']-p['y'];distance=math.hypot(dx,dy)
        angle=(math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi
        if distance<=reach and abs(angle)<.85 and sight(r,p['x'],p['y'],trap['x'],trap['y']): targets.append((distance,trap))
    if not targets: raise ValueError('Face an armed rune within reach')
    trap=min(targets,key=lambda pair:pair[0])[1]
    if throw:
        if p['stones']<=0: raise ValueError('No pebbles remaining this wave')
        p['stones']-=1;detonate_trap(r,trap)
        if p['hp']>0:p['notice']='Pebble triggered the rune'
    elif 'Rogue' in (p['cls'],p['secondary']):
        trap['state']='disarmed';p['notice']='Rune disarmed'
        if not r.get('browser_edition'):p['materials']+=1
    elif p['cls'] in ARCANE_CLASSES or p['secondary'] in ARCANE_CLASSES:
        if p['mana']<15: raise ValueError('Dispel requires 15 mana')
        p['mana']-=15;trap['state']='dispelled';p['notice']='Rune dispelled'
    else: raise ValueError('Use X to throw a pebble from a safe distance')
    persist(t,p)

def distance_map(r, x,y):
    start=(int(x),int(y)); dist={start:0}; queue=deque([start])
    while queue:
        ax,ay=queue.popleft()
        for nx,ny in [(ax+1,ay),(ax-1,ay),(ax,ay+1),(ax,ay-1)]:
            if (nx,ny) not in dist and walk(r,nx+.5,ny+.5):
                dist[nx,ny]=dist[ax,ay]+1;queue.append((nx,ny))
    return dist
MARTIAL_LOOT=('Ember','Frost Ward','Storm','Venom')
CASTER_LOOT=('Focus','Channeling','Quickcast')
ARMOR_LOOT=('Ward','Resolve','Flow')
def roll_loot(p,depth,*,treasure=False,boss=None):
    cls=p['cls'];primary=CLASSES[cls][3]
    kind=rng.choice([primary,primary,primary,SIDEARMS[cls],'Armor','Armor'])
    if cls in ('Warrior','Berserker','Paladin') and depth>=3 and rng.random()<.14:
        kind=rng.choice(('Greatsword','Warhammer'))
    material=rng.choices(['Iron','Steel','Silver','Obsidian'],weights=[max(8,58-depth*5),30,8+min(18,depth*2),4+min(16,depth)],k=1)[0]
    if boss:
        boss_kind=boss['kind'];element=boss.get('element','')
        if boss_kind=='Dragon':material='Dragon Scale' if kind=='Armor' or primary in ('Staff','Scepter') else rng.choice(('Dragon Fang','Dragon Claw','Dragon Scale'))
        elif boss_kind=='Hydra':material='Hydra Scale' if kind=='Armor' else rng.choice(('Hydra Fang','Hydra Claw','Hydra Scale'))
        elif boss_kind=='Manticore':material='Manticore Fang' if kind!='Armor' else 'Silver'
        elif boss_kind=='Lich':material='Lich Shard' if kind!='Armor' else 'Obsidian'
    gear=item(cls,material,kind=kind)
    arcane=cls in ARCANE_CLASSES
    if kind=='Armor':
        pool=(*ARMOR_LOOT,'Attunement') if arcane else ARMOR_LOOT
        if arcane:pool=('Ward','Flow','Attunement','Attunement')
    elif kind in ('Staff','Scepter'):pool=CASTER_LOOT
    elif cls=='Spellsword':pool=(*MARTIAL_LOOT,*CASTER_LOOT)
    else:pool=MARTIAL_LOOT
    chance=1 if boss else min(.72,(.50 if treasure else .24)+.025*depth)
    if rng.random()<chance:
        gear['enchant']=rng.choice(pool)
        gear['word_modifier']=rng.choices(('Balanced','Potent','Efficient','Stable'),weights=(70,12,10,8),k=1)[0]
    if boss:gear.update(affinity=element or ('Venom' if boss_kind in ('Hydra','Manticore') else 'Void'),provenance=boss_kind+' trophy')
    return gear

def give_loot(p,r,*,treasure=False,boss=None):
    if len(p['items'])>=capacity(p):
        p['gold']+=8 if treasure else 3
        return None
    gear=roll_loot(p,r['floor'],treasure=treasure,boss=boss);p['items'].append(gear)
    return gear

def smith_drops(p,r,count=1):
    pool=['ore','coal']
    if r['wave']>=2:pool.append('silver')
    if r['wave']>=3:pool.append('obsidian')
    for _ in range(count):p['resources'][rng.choice(pool)]+=1

def award(t,p,r,e):
    p['gold']+=5+r['wave']
    if not r.get('browser_edition'):
        p['materials']+=1
        drops=['ore','coal','herb','hide','fiber','essence','crystal']
        if r['wave']>=2:drops.append('silver')
        if r['wave']>=3:drops.append('obsidian')
        for resource in rng.sample(drops,2):p['resources'][resource]+=1
    else:smith_drops(p,r,2)
    p['xp']+=10;p['weapon']['ep']+=2
    if p['xp']>=p['level']*25:
        p['xp']-=p['level']*25;level_up(p,heal=True)
    give_loot(p,r,boss=e if e['kind'] in BOSSES else None)
    if rng.random()<.22:p['potions']+=1
    if e['kind'] in ('Warden',*BOSSES): p['worthiness']+=3
    if p['relic'] and p['level']>=3 and p['worthiness']>=5 and not p['relic'].get('awakened'):
        p['relic']['awakened']=True;p['notice']='Your ancestral relic awakens'
    persist(t,p)
def award_mythic(p,e,legacy_materials=True):
    kind=e['kind'];element=e.get('element','')
    materials=list(BOSS_LOOT.get(kind,()))
    if kind=='Dragon':materials.append('DragonScale')
    for material in materials:
        if legacy_materials or material in MYTHIC_FORGE:
            key=material+(':'+element if element else '')
            p['mythic_materials'][key]=p['mythic_materials'].get(key,0)+1
    if legacy_materials:p['materials']+=3
    p['gold']+=25
    if kind=='Lich':
        missing=[rune for rune in DISCOVERABLE_RUNES if rune not in p['known_runes']]
        if missing:p['known_runes'].append(missing[0])
        if CLASSES[p['cls']][3] in ('Staff','Scepter') and len(p['items'])<capacity(p):
            gear=item(p['cls'],'Lich Shard');gear.update(affinity='Void',enchant='Focus',mythic_source='Lich treasury',provenance='Lich treasury')
            p['items'].append(gear)

def enemy_protected(r,e):
    return protected(r['enemies'],e)

def hit(r,t,p,now):
    strike=p['strike']
    if not strike or now<strike['at']: return
    p['strike']=None
    candidates=[]
    for e in r['enemies']:
        dx=e['x']-p['x'];dy=e['y']-p['y'];d=math.hypot(dx,dy)
        angle=(math.atan2(dy,dx)-strike['aim']+math.pi)%(2*math.pi)-math.pi
        if d<strike['range'] and abs(angle)<strike.get('angle',.48) and sight(r,p['x'],p['y'],e['x'],e['y']): candidates.append((d,e))
    if candidates and strike.get('is_spell'): study_cast(p);persist(t,p)
    if candidates and strike.get('is_melee'): p['martial_hits']+=1;persist(t,p)
    if not candidates: p['attack_feedback']='Missed — move closer or aim at an enemy'
    for _,e in sorted(candidates,key=lambda pair:(enemy_protected(r,pair[1]),pair[0]))[:strike.get('targets',1)]:
        signature=strike['signature']; repeats=e['learn'].get(signature,0)
        if enemy_protected(r,e):
            p['attack_feedback']='Destroy the '+('phylactery' if e['kind']=='Lich' else 'Hydra heads')+' first'
            p['notice']=p['attack_feedback'];continue
        if e['kind']=='Rimebound Guardian' and strike.get('is_spell') and strike.get('element'):
            known=e.setdefault('rune_effects',[])
            if strike['element'] not in known:known.append(strike['element'])
        damage=strike['damage']*damage_factor(e,strike)
        if e['kind']=='Sentinel' and strike.get('effect') not in ('stun','frost') and strike['range']<3:
            damage*=.65
        e['learn'][signature]=repeats+1;e['hp']-=damage;e['alert']=True
        if len(e['learn'])>32:e['learn'].pop(next(iter(e['learn'])))
        if e['kind']=='Manticore' and strike.get('effect') in ('stun','frost'):
            for hero in r['players'].values():hero['grab_until']=0
        effect=strike.get('effect')
        if effect in ('frost','stun'): e['slow_until']=now+(2 if effect=='frost' else 1)*strike.get('effect_duration',1);e['windup']=0;e['next']=now+1
        if effect=='drain': p['hp']=min(p['maxhp'],p['hp']+damage*.35)
        if effect in ('burn','venom'): e['burn_until']=now+3;e['burn_next']=now+.8;e['burn_owner']=t
        p['mastery'][signature]=min(100,p['mastery'].get(signature,0)+1)
        if len(p['mastery'])>100: p['mastery'].pop(next(iter(p['mastery'])))
        persist(t,p)
        p['notice']=f'{e["kind"]}: {int(damage)} damage';p['attack_feedback']=p['notice']
        if e['hp']<=0:
            defeat(r,t,p,e)

def defeat(r,t,p,e):
    if e not in r['enemies']:return
    r['enemies'].remove(e)
    if e['kind'] in ('Hydra Head','Phylactery'):
        r.setdefault('boss_markers',[]).append(dict(kind='HydraDisabled' if e['kind']=='Hydra Head' else 'DestroyedGem',x=e['x'],y=e['y'],size=.7))
        p['notice']='Head disabled' if e['kind']=='Hydra Head' else 'Phylactery shattered — the Lich is vulnerable'
        return
    if e.get('summoned') or e.get('echo_fragment'):return
    if e['kind']=='Failed Conjuration' and len(r['enemies'])<=24:
        for dx in (-.55,.55):
            x=e['x']+dx;y=e['y']
            if clear(r,x,y):r['enemies'].append(enemy_record('Failed Conjuration',next_id(r['enemies']),x,y,max(8,e['maxhp']//3),echo_fragment=True))
    award(t,p,r,e)
    if e['kind'] in BOSSES:
        award_mythic(p,e,not r.get('browser_edition'))
        if e['kind']=='Lich' and len(p['items'])<capacity(p):
            for echo_id,data in db.execute("SELECT id,data FROM archive WHERE kind='Echo' ORDER BY id DESC LIMIT 30"):
                recovered=json.loads(data)
                if recovered.get('recovered'):continue
                p['items'].append(dict(recovered['weapon'],id=uuid.uuid4().hex,ep=0,provenance='Lich treasury — '+recovered['name']))
                recovered['recovered']=True
                db.execute('UPDATE archive SET data=? WHERE id=?',(json.dumps(recovered),echo_id))
                break
        p['notice']=e['kind']+' defeated — mythic loot recovered';persist(t,p)
    if e['kind']=='Mimic':
        chest=next((chest for chest in r['chests'] if chest['id']==e.get('chest')),None)
        if chest: chest['state']='defeated'
        p['gold']+=15+r['wave']*3;p['potions']+=1
        if not r.get('browser_edition'):p['materials']+=2
        p['notice']='Mimic defeated — treasure recovered';persist(t,p)
    if e.get('echo') and len(p['items'])<capacity(p):
        row=db.execute("SELECT data FROM archive WHERE id=?",(e['echo'],)).fetchone()
        if row:
            snap=json.loads(row[0])
            if not snap['recovered']:
                p['items'].append(dict(snap['weapon'],id=uuid.uuid4().hex,ep=0))
                snap['recovered']=True
                db.execute('UPDATE archive SET data=? WHERE id=?',(json.dumps(snap),e['echo']))
                persist(t,p)
    # Nearby teammates earn progression and currency even if they did not land the final hit.
    for ally_token,ally in r['players'].items():
        if ally is p or ally['hp']<=0 or time.monotonic()-ally['seen']>=25: continue
        if math.hypot(ally['x']-e['x'],ally['y']-e['y'])>6: continue
        ally['gold']+=max(1,r['wave']//2);ally['xp']+=5
        if not r.get('browser_edition'):ally['materials']+=1
        else:
            smith_drops(ally,r)
            if e['kind'] not in BOSSES and rng.random()<.35:give_loot(ally,r)
        if e['kind'] in ('Warden',*BOSSES): ally['worthiness']+=2
        if e['kind'] in BOSSES:award_mythic(ally,e,not r.get('browser_edition'));give_loot(ally,r,boss=e)
        if ally['relic'] and ally['level']>=3 and ally['worthiness']>=5: ally['relic']['awakened']=True
        if ally['xp']>=ally['level']*25:
            ally['xp']-=ally['level']*25;level_up(ally)
        persist(ally_token,ally)

def death(t,p,r):
    refund_orders(r,p)
    snap=dict(name=p['name'],cls=p['cls'],weapon=p['weapon'],ancestry=p['ancestry'],wave=r['wave'],recovered=False)
    db.execute('INSERT INTO archive(kind,data) VALUES(?,?)',('Echo',json.dumps(snap)))
    p['gold']=0;p['items']=[]
    for key in ('grab_until','slow_until','silence_until','venom_until','venom_next','void_until','parry_until'):p.pop(key,None)
    if p['relic'] is None:
        p['relic']=dict(item=copy.deepcopy(p['weapon']),awakened=False,equipped=False)
    elif p['relic'].get('equipped'):
        p['relic']['item']=copy.deepcopy(p['weapon']);p['relic']['equipped']=False
    p['lineage'].append(dict(generation=p['generation'],name=p['name'],ancestry=p['ancestry'],talent=p['talent'],level=p['level'],wave=r['wave']))
    p['lineage']=p['lineage'][-20:]
    p['guard']=False;p['warding']=False;p['ward_exhausted']=False;p['sprinting']=False;p['sprint_exhausted']=False
    p['weapon']=item(p['cls'])
    p['backup_weapon']=item(p['cls'],kind=SIDEARMS[p['cls']])
    p['active_weapon_slot']='primary'
    p['generation']+=1
    # Use one parent's existing lineage and a randomized second parent's ancestry.
    parent=rng.choice(p['ancestry'].split(' / '))
    second=rng.choice(STANDARD_ANCESTRIES)
    p['ancestry']=parent if parent==second else parent+' / '+second
    p['talent']=rng.choice(['Vitality','Attunement','Resolve'])
    p['worthiness']=0
    p['level']=1;p['xp']=0;p['secondary']='';p['strike']=None;p['mastery']={};p['potions']=0;p['greater_potions']=0;p['queued_attack']=False;p['summon']=None;p['power_at']=0;p['secondary_at']=0;p['ward_until']=0;p['rage_until']=0;p['dodge_until']=0
    p['maxhp'],p['maxmana']=resource_limits(p)
    p['training_open']=False;p['style_moves']=[];p['style_conditions']=[];p['styles']={};p['style_name']='';p['unlocked_augments']=[];p['augmentation']='None';p['martial_hits']=0;p['style_index']=0;p['style_last']=0
    p['circle_open']=False;p['circle_rank']=1;p['circle_uses']=0;p['grimoire']=starter_grimoire();p['runes']=['Flame'];p['spell_form']='Bolt';p['spell_modifier']='None';p['spell_links']=[];p['spell_name']='';p['tonics']={key:0 for key in TONIC_NAMES}
    persist(t,p)
def enemy_hit(r,p,now,amount,effect=''):
    damage=max(2,amount-MATERIALS[p['armor']['material']][0]*.35)
    if p['dodge_until']>now:return
    if p['ward_until']>now:damage*=.35
    if p['armor'].get('enchant')=='Frost Ward':damage*=.9
    if p['armor'].get('enchant')=='Ember':damage*=.95
    if p['armor'].get('word_modifier')=='Stable':damage*=.95
    if p['armor'].get('enchant')=='Ward':damage*=1-.12*word_power(p['armor'])
    if p['armor'].get('enchant')=='Resolve' and p['guard']:damage*=1-.18*word_power(p['armor'])
    if p['armor'].get('affinity','').lower()==effect and effect:damage*=.65
    if p['stance']=='Defensive':damage*=.85
    if p['augmentation']=='Stonehide':damage*=.85
    damage*=component_factors(p['armor'],'armor')[0]
    if p['talent']=='Resolve' and p['guard']:damage*=.85
    parry=p['guard'] and now-p['guard_at']<.65
    guard_cost=6 if p['armor'].get('word_modifier')=='Efficient' else 8
    if p['guard'] and p['warding'] and p['mana']>=guard_cost:
        p['mana']-=guard_cost;damage=0 if parry else damage*.25
        p['notice']='Ward deflection!' if parry else 'Ward absorbed damage'
    elif p['guard'] and not p['warding'] and p['stamina']>=guard_cost:
        p['stamina']-=guard_cost;damage=0 if parry else damage*.25
        if parry:p['notice']='Parry!'
    else:parry=False
    token=next(t for t,v in r['players'].items() if v is p)
    if parry:p['worthiness']+=1;p['parry_until']=now+1.3;persist(token,p)
    p['hp']=max(0,p['hp']-damage)
    if damage>0:
        if effect=='silence':p['silence_until']=now+1.5;p['notice']='Ink disrupts your spell circle'
        elif effect=='delay':p['last']=max(now,p['last'])+.4;p['notice']='Time distortion'
        elif effect=='grab':p['grab_until']=now+1.4;p['notice']='Grabbed — evade to escape'
        elif effect=='frost':p['slow_until']=now+1.5;p['stamina']=max(0,p['stamina']-8)
        elif effect=='venom':p['venom_until']=now+3;p['venom_next']=now+.75;p['notice']='Venom affliction'
        elif effect=='storm':p['mana']=max(0,p['mana']-10)
        elif effect=='void':p['mana']=max(0,p['mana']-8);p['void_until']=now+1.5
        elif effect=='radiance':p['ward_until']=0;p['mana']=max(0,p['mana']-5)
        elif effect=='flame':
            hazards=r.setdefault('hazards',[])
            if len(hazards)<12:hazards.append(dict(x=p['x'],y=p['y'],until=now+2.5,next=now+.5))
    if p['hp']<=0:death(token,p,r)

def update(r,now,dt):
    if not r['wipe'] and not in_hub(r):
        for trap in r['traps']:
            if trap['state']=='armed' and any(math.hypot(hero['x']-trap['x'],hero['y']-trap['y'])<.48 for hero in active(r)):
                detonate_trap(r,trap)
    party=active(r)
    r['hazards']=[zone for zone in r.get('hazards',[]) if zone['until']>now and not r['safe']]
    for zone in r['hazards']:
        if zone['next']<=now:
            zone['next']=now+.5
            for hero in party:
                if hero['hp']>0 and math.hypot(hero['x']-zone['x'],hero['y']-zone['y'])<.85:enemy_hit(r,hero,now,5)
    party=active(r)
    for t,p in r['players'].items():
        if p['hp']>0 and now-p['seen']<25:
            factor=ancestry_multiplier(p)
            if not r['safe'] and p.get('venom_until',0)>now and p.get('venom_next',0)<=now:
                p['venom_next']=now+.75;enemy_hit(r,p,now,4)
                if p['hp']<=0:continue
            if now-p['move']>.5:
                p['sprinting']=False
                if p['warding']: p['warding']=False;p['guard']=False
            if not p['sprinting']:
                p['stamina']=min(100,p['stamina']+dt*14*factor*(.9 if p['augmentation']=='Quickstep' else 1)*(1+.2*word_power(p['armor']) if p['armor'].get('enchant')=='Flow' else 1))
            if p['warding']:
                p['mana']=max(0,p['mana']-dt*10)
                if p['mana']<8: p['warding']=False;p['guard']=False;p['ward_exhausted']=True;p['notice']='Ward depleted'
            else:
                p['mana']=min(p['maxmana'],p['mana']+dt*7*factor*(1+.20*word_power(p['armor']) if p['armor'].get('enchant')=='Attunement' else 1))
            if not r['safe']:
                hit(r,t,p,now)
                if p['queued_attack'] and not p['strike'] and now>=p['last']:
                    p['queued_attack']=False
                    combat_action('attack',p,r,now)
                    persist(t,p)
                summon=p['summon']
                if summon and now>summon['until']: p['summon']=None
                elif summon and now>=summon['next']:
                    summon['next']=now+1.2
                    nearby=[e for e in r['enemies'] if not enemy_protected(r,e) and math.hypot(e['x']-p['x'],e['y']-p['y'])<5 and sight(r,p['x'],p['y'],e['x'],e['y'])]
                    if nearby:
                        enemy=min(nearby,key=lambda e:math.hypot(e['x']-p['x'],e['y']-p['y']))
                        enemy['hp']-=summon['damage'];enemy['alert']=True
                        if enemy['hp']<=0: defeat(r,t,p,enemy)
    if r['safe']: return
    if not party:
        if any(p['hp']>0 for p in r['players'].values()) or any(slot['hp']>0 for slot in r['resume_slots'].values()):
            r['status']='Expedition paused — waiting for adventurers'
            return
        r['safe']=True;r['hub']=True;r['wipe']=True;r['enemies']=[];r['status']='Expedition ended. Restore and begin again.'
        for p in r['players'].values():
            x,y=ALTAR_SPAWN if p['hp']<=0 else HUB_SPAWN;p.update(x=x,y=y,a=0,station=None)
        for p in r['players'].values(): p['queued_attack']=False;p['strike']=None
        return
    if not r['enemies']:
        first_clear=r['cleared']<r['wave']
        if first_clear:
            for token,hero in r['players'].items():
                if hero in party:
                    changed=False
                    if not hero['circle_open']:
                        hero['circle_open']=True;hero['circle_rank']=circle_rank(hero['circle_uses']);changed=True
                    if not hero['training_open']:hero['training_open']=True;changed=True
                    if changed:hero['notice']='Spell inscription and style training unlocked';persist(token,hero)
        r['safe']=True;r['hub']=False;r['cleared']=r['wave'];r['resume_slots'].clear();r['status']='Floor cleared — '+('find the extraction gate' if expedition_info(r['floor'])['complete'] else 'find the descent to the next floor')
        for p in r['players'].values():
            p['queued_attack']=False;p['strike']=None
            if first_clear and p['hp']>0:
                p.update(hp=p['maxhp'],mana=p['maxmana'],stamina=100,guard=False,warding=False,sprinting=False,ward_exhausted=False,sprint_exhausted=False)
                for key in ('grab_until','slow_until','silence_until','venom_until','venom_next','void_until'):p.pop(key,None)
                if p['notice']!='Spell inscription and style training unlocked':p['notice']='Floor cleared — health, mana and stamina restored'
            elif not first_clear and p in party:
                p['hp']=min(p['maxhp'],p['hp']+25)
        return
    if r['status'].startswith('Expedition paused'): r['status']='Survive the wave in '+r['theme']
    maps=r.setdefault('navigation',{})
    if len(maps)>32: maps.clear()
    for e in list(r['enemies']):
        if not enemy_protected(r,e) and e.get('burn_until',0)>now and e.get('burn_next',0)<=now:
            e['burn_next']=now+1;e['hp']-=5*ancestry_multiplier(r['players'][e['burn_owner']]) if e.get('burn_owner') in r['players'] else 5
            if e['hp']<=0:
                owner=e.get('burn_owner')
                if owner in r['players'] and r['players'][owner]['hp']>0: defeat(r,owner,r['players'][owner],e)
                else:
                    hero=min(party,key=lambda h:math.hypot(h['x']-e['x'],h['y']-e['y']))
                    defeat(r,next(t for t,v in r['players'].items() if v is hero),hero,e)
                continue
        if e['kind']=='Phylactery':continue
        if e['kind']=='Hydra' and enemy_protected(r,e):continue
        p=min(party,key=lambda p:math.hypot(p['x']-e['x'],p['y']-e['y']))
        d=math.hypot(p['x']-e['x'],p['y']-e['y'])
        # Dormant foes wait beyond their awareness radius, encouraging exploration
        # and avoiding navigation work for distant encounters.
        if r.get('browser_edition') and not e.get('windup') and not e.get('alert'):
            if d<=3.2 or d<=10 and sight(r,e['x'],e['y'],p['x'],p['y']):
                e['alert']=True;e['next']=max(e.get('next',0),now+.25)
            else:
                e['animation']='idle'
                continue
        profile=attack_profile(e)
        reach=profile[1] if profile else 5.5 if e['kind']=='Archer' else 1.5 if e['kind']=='Mimic' else 1.25
        if e['windup'] and e.get('attack_profile'):profile=tuple(e['attack_profile']);reach=profile[1]
        raging=e['kind']=='Warden' and e['hp']<e['maxhp']/2
        if e.get('reveal_until',0)>now: continue
        if e.get('slow_until',0)>now and e.get('next',0)>now: continue
        if e['windup'] and now>=e['windup']:
            e.update(animation='strike',animation_at=now,animation_until=now+.24)
            e['windup']=0;e['next']=now+(.65 if raging else 1.2)
            if profile:
                name,reach,_,amount,recovery,effect=profile
                e['next']=now+recovery;e['attack_index']=e.get('attack_index',0)+1
                if name=='Summon':
                    if sum(bool(other.get('summoned')) for other in r['enemies'])<3 and len(r['enemies'])<28:
                        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                            if clear(r,e['x']+dx,e['y']+dy):
                                r['enemies'].append(enemy_record('Skeleton',next_id(r['enemies']),e['x']+dx,e['y']+dy,18+r['wave']*2,summoned=True));break
                else:
                    for hero in list(party):
                        if aimed(e,hero,reach,1.05 if name=='Flyby' else .75) and sight(r,e['x'],e['y'],hero['x'],hero['y']):
                            enemy_hit(r,hero,now,amount+r['wave']//2,effect)
                    if name=='Flyby':
                        # The airborne creature crosses the chamber along its telegraphed line.
                        for _ in range(10):
                            xx=e['x']+math.cos(e['a'])*.18;yy=e['y']+math.sin(e['a'])*.18
                            if not clear(r,xx,yy):break
                            e['x'],e['y']=xx,yy
            elif d<reach and sight(r,e['x'],e['y'],p['x'],p['y']):
                amount=20 if raging else 15 if e['kind']=='Warden' else 7 if e['kind']=='Archer' else 14 if e['kind']=='Mimic' else 8
                effect={'Inkbound Familiar':'silence','Hourglass Revenant':'delay','Cinder Husk':'flame'}.get(e['kind'],'')
                enemy_hit(r,p,now,amount+r['wave']//2,effect)
            party=active(r)
            if not party:break
        elif not e['windup']:
            if d<reach-.2 and sight(r,e['x'],e['y'],p['x'],p['y']):
                if now>=e['next']:
                    e['a']=math.atan2(p['y']-e['y'],p['x']-e['x'])
                    e['windup']=now+(profile[2] if profile else .45 if raging else .85 if e['kind']=='Archer' else .65)
                    if profile:e['attack_profile']=list(profile);e['attack_name']=profile[0]
                    e.update(animation='windup',animation_at=now,animation_until=e['windup'])
                elif e.get('animation_until',0)<=now:
                    e.update(animation='recovery',animation_at=now,animation_until=e['next'])
            else:
                if e['kind'] in ('Hydra Head','Hydra'):continue
                key=(int(p['x']),int(p['y']))
                if key not in maps: maps[key]=distance_map(r,*key)
                dm=maps[key];ex,ey=int(e['x']),int(e['y'])
                if sight(r,e['x'],e['y'],p['x'],p['y'],solid_floor=True): tx,ty=p['x'],p['y']
                else:
                    nx,ny=min([(ex,ey),(ex+1,ey),(ex-1,ey),(ex,ey+1),(ex,ey-1)],key=lambda xy:dm.get(xy,999))
                    tx,ty=nx+.5,ny+.5
                if e.get('animation')=='strike' and e.get('animation_until',0)>now:continue
                e.update(animation='walk',animation_at=e.get('animation_at',now) if e.get('animation')=='walk' else now,animation_until=now+.15)
                dx,dy=tx-e['x'],ty-e['y'];l=max(.01,math.hypot(dx,dy))
                e['a']=math.atan2(dy,dx);step=min(l,dt*(1.25 if e['kind'] in ('Stalker','Inkbound Familiar','Jade Serpent') else .9)*(.35 if e.get('slow_until',0)>now else 1))
                nx,ny=e['x']+dx/l*step,e['y']+dy/l*step
                if clear(r,nx,e['y']): e['x']=nx
                if clear(r,e['x'],ny): e['y']=ny
def tick():
    while True:
        time.sleep(.05)
        with lock:
            now=time.monotonic()
            for code,r in list(rooms.items()):
                before=(r['wave'],r['safe'],r['cleared'])
                update(r,now,.05)
                expire_equipment_orders(r,now)
                if db.in_transaction or before!=(r['wave'],r['safe'],r['cleared']) or (not r['safe'] and now-r['saved_at']>=1):
                    checkpoint(code,r,now)
                if r['safe']:
                    for t,p in list(r['players'].items()):
                        if now-p['seen']>120:
                            refund_orders(r,p);persist(t,p);r['resume_slots'].pop(t,None);del r['players'][t]
                    if not r['players']:
                        checkpoint(code,r,now);del rooms[code]
                db.commit()
def number(v):
    if not isinstance(v,(int,float)) or not math.isfinite(v): raise ValueError('Invalid movement')
    return v
def refund_orders(r,p):
    for order in list(r['equipment_orders']):
        if p['public_id'] in (order['requester'],order['recipient']): close_equipment_order(r,order,'Party member left')
    for k,v in p['order_escrow'].items(): p['resources'][k]+=v
    p['order_escrow']={}
    r['orders']=[order for order in r['orders'] if order['requester']!=p['public_id']]

def validate_recipe(p,recipe,slot):
    if recipe not in RECIPES or slot not in ('weapon','backup_weapon','armor'): raise ValueError('Unknown recipe or slot')
    if recipe in ('Greatsword','Warhammer') and len(p['items'])>=capacity(p): raise ValueError('Free an inventory slot')
    if recipe in ('Pack','Bag') and p['pack']>=(1 if recipe=='Pack' else 2): raise ValueError('Already upgraded')
    if recipe=='Rune Research' and not p['circle_open']: raise ValueError('Complete your first wave before rune research')
    if recipe=='Rune Research' and all(rune in p['known_runes'] for rune in DISCOVERABLE_RUNES): raise ValueError('All research runes discovered')

def advance_profession(p,specialty=None):
    specialty=specialty or p['profession'];p['skill']+=1
    p['profession_levels'][specialty]=p['profession_levels'].get(specialty,0)+1

def max_durability(gear):
    profile=TEMPER_PROFILES.get(gear.get('temper','Balanced'),TEMPER_PROFILES['Balanced'])
    return round(MATERIALS[gear['material']][1]*profile[1])

# NPC commissions use fixed server-side recipes and existing persistent component stocks.
SMITH_BASE={
    'Iron':(12,{'ore':2}), 'Steel':(25,{'ore':3,'coal':2}),
    'Silver':(35,{'ore':2,'silver':2}), 'Obsidian':(45,{'obsidian':3,'coal':2}),
}

def smith_stats(p,gear):
    damage,reach,cost,windup,recovery=WEAPONS[gear['kind']]
    strength,energy,timing=component_factors(gear,'weapon')
    damage=(damage+MATERIALS[gear['material']][0]+gear['ep']//8+(p['level']-1)*2)*strength
    if gear['durability']<=0:damage*=.5
    if gear['enchant']=='Ember':damage+=5*word_power(gear)
    cost=math.ceil(cost*energy)
    if gear.get('word_modifier')=='Efficient':cost=max(1,math.ceil(cost*.9))
    mana=cast=power=1.
    if gear['kind'] in ('Staff','Scepter') and gear['material'] in ('Dragon Scale','Lich Shard'):
        mana=.8 if gear['material']=='Dragon Scale' else .88
        cast=.85
    if gear['enchant']=='Focus':mana*=1-.16*word_power(gear)
    if gear['enchant']=='Quickcast':cast*=1-.15*word_power(gear)
    if gear['enchant']=='Channeling':power*=1+.12*word_power(gear)
    if gear.get('word_modifier')=='Efficient':mana*=.9
    return dict(damage=round(damage,2),reach=reach,stamina=cost,windup=round(windup*timing*1000),
                recovery=round(recovery*timing*(.92 if gear.get('word_modifier')=='Stable' else 1)*1000),
                durability=max_durability(gear),mana=round(mana*100),cast=round(cast*100),power=round(power*100))

def smith_catalog(p):
    stock={key:p['resources'].get(key,0) for key in ('ore','coal','silver','obsidian')}
    stock.update({key:count for key,count in p['mythic_materials'].items() if key.split(':')[0] in MYTHIC_FORGE and count>0})
    materials=[(material,material,gold,cost,'') for material,(gold,cost) in SMITH_BASE.items()]
    for key in sorted(p['mythic_materials']):
        base,_,element=key.partition(':')
        if base in MYTHIC_FORGE and p['mythic_materials'][key]>0:
            material=MYTHIC_FORGE[base][0]
            materials.append((key,material,60+3*MATERIALS[material][0],{key:1,'ore':2},element))
    recipes=[]
    for key,material,gold,cost,element in materials:
        for kind in WEAPONS:
            gear=dict(kind=kind,material=material,ep=0,durability=MATERIALS[material][1],enchant='None')
            if element:gear['affinity']=element
            if material=='Manticore Stinger':gear['enchant']='Venom'
            recipes.append(dict(id=key+'|'+kind,gear=gear,gold=gold,cost=cost,stats=smith_stats(p,gear),
                                craftable=p['gold']>=gold and all(stock.get(k,0)>=v for k,v in cost.items()) and len(p['items'])<capacity(p)))
    return dict(stock=stock,recipes=recipes,current={slot:smith_stats(p,p[slot]) for slot in ('weapon','backup_weapon')})

def commission_weapon(p,recipe_id):
    recipe=next((recipe for recipe in smith_catalog(p)['recipes'] if recipe['id']==recipe_id),None)
    if not recipe:raise ValueError('Unknown blacksmith commission')
    if not recipe['craftable']:raise ValueError('Need components, carried gold and a free backpack slot')
    template=recipe['gear']
    gear=item(p['cls'],template['material'],template['kind'])
    gear.update(template,provenance='Master Orvan')
    if template['material'] not in SMITH_BASE:gear['mythic_source']=recipe_id.split('|')[0].split(':')[0]
    for key,count in recipe['cost'].items():
        stock=p['resources'] if key in p['resources'] else p['mythic_materials']
        stock[key]-=count
    p['gold']-=recipe['gold'];p['items'].append(gear)
    p['notice']='Master Orvan completed your '+gear['material']+' '+gear['kind']

def apply_gear_recipe(gear,recipe):
    if recipe in MATERIALS:
        gear['material']=recipe;gear['durability']=max_durability(gear)
        if gear.get('mythic_source')=='ManticoreStinger' and gear.get('enchant')=='Venom':gear['enchant']='None'
        for key in ('affinity','mythic_source'):gear.pop(key,None)
    elif recipe=='Enchant': gear['enchant']='Ember';gear.pop('word_modifier',None)
    elif recipe=='Frost Ward': gear['enchant']='Frost Ward';gear.pop('word_modifier',None)
    elif recipe=='Repair': gear['durability']=max_durability(gear)
    else: raise ValueError('Not an equipment recipe')

def apply_recipe(p,recipe,slot):
    if recipe in EQUIPMENT_RECIPES: apply_gear_recipe(p[slot],recipe)
    elif recipe in ('Greatsword','Warhammer'): p['items'].append(item(p['cls'],'Steel',kind=recipe))
    elif recipe=='Potion': p['potions']+=1
    elif recipe=='Greater Potion': p['greater_potions']+=1
    elif recipe in ('Pack','Bag'): p['pack']=1 if recipe=='Pack' else 2
    elif recipe=='Rune Research': p['known_runes'].append(next(r for r in DISCOVERABLE_RUNES if r not in p['known_runes']))
    p['notice']=recipe+' crafted'

def craft_recipe(p,recipe,slot):
    validate_recipe(p,recipe,slot)
    cost,fallback=recipe_cost(recipe,p['profession'],p['profession_levels'].get(p['profession'],0))
    if all(p['resources'][k]>=v for k,v in cost.items()):
        for k,v in cost.items(): p['resources'][k]-=v
    elif p['materials']>=fallback: p['materials']-=fallback
    else: raise ValueError('Insufficient ingredients or generic materials')
    apply_recipe(p,recipe,slot);advance_profession(p)

FAVORITE_LIMIT=8
POTION_HEAL={'potion':('potions',45),'greater_potion':('greater_potions',85)}
TONIC_NAMES=('mana_tonic','stamina_tonic','cleansing_tonic')

def favorite_candidates(p):
    owned=[p['weapon'],p['backup_weapon'],*p['items']]
    if p['relic'] and p['relic'].get('awakened'): owned.append(p['relic']['item'])
    return set(POTION_HEAL)|set(TONIC_NAMES)|{i['id'] for i in owned if i['kind'] in WEAPONS}

def prune_favorites(p):
    valid=favorite_candidates(p)
    p['favorites']=[key for key in dict.fromkeys(p.get('favorites',[])) if key in valid][:FAVORITE_LIMIT]

def consume_potion(p,action):
    if action in TONIC_NAMES:
        if p['hp']<=0 or p['tonics'].get(action,0)<=0:raise ValueError('No tonic available')
        p['tonics'][action]-=1
        if action=='mana_tonic':p['mana']=min(p['maxmana'],p['mana']+55)
        elif action=='stamina_tonic':p['stamina']=min(100,p['stamina']+55)
        else:
            for timer in ('venom_until','slow_until','silence_until','void_until','grab_until'):p[timer]=0
        p['notice']=action.replace('_',' ').title()+' consumed'
        return
    key,heal=POTION_HEAL[action]
    if p['hp']<=0 or p[key]<=0: raise ValueError('No healing potion available')
    p[key]-=1
    p['hp']=min(p['maxhp'],p['hp']+heal)
    p['notice']='Healing potion consumed'

def sync_relic(p):
    relic=p.get('relic')
    if not relic: return
    relic_id=relic['item']['id']
    equipped=next((gear for gear in (p['weapon'],p['backup_weapon']) if gear['id']==relic_id),None)
    if equipped: relic['item']=copy.deepcopy(equipped)
    relic['equipped']=p['weapon']['id']==relic_id

def replace_loadout_weapon(p,field,weapon):
    previous=p[field]
    if p['relic'] and previous['id']==p['relic']['item']['id']:
        p['relic']['item']=copy.deepcopy(previous)
    else:
        p['items'].append(previous)
    p[field]=weapon
    sync_relic(p)

def equip_item(p,i):
    p['items'].remove(i)
    if i['kind']=='Armor':
        p['items'].append(p['armor'])
        p['armor']=i
    else:
        replace_loadout_weapon(p,'weapon',i)

def assign_backup(p,key):
    weapon=next((i for i in p['items'] if i['id']==key and i['kind'] in WEAPONS),None)
    if weapon is None: raise ValueError('Select an owned weapon from your inventory')
    field='backup_weapon' if p['active_weapon_slot']=='primary' else 'weapon'
    p['items'].remove(weapon)
    replace_loadout_weapon(p,field,weapon)
    p['notice']=weapon['material']+' '+weapon['kind']+' assigned as backup'

def swap_weapon_slots(p):
    p['weapon'],p['backup_weapon']=p['backup_weapon'],p['weapon']
    p['active_weapon_slot']='backup' if p['active_weapon_slot']=='primary' else 'primary'
    sync_relic(p)

def check_weapon_swap(p,now,safe):
    if p['hp']<=0: raise ValueError('Restore first')
    if not safe and (p['strike'] or now<p['last']):
        raise ValueError('Wait for attack recovery before swapping weapons')

def finish_weapon_swap(p,now,safe):
    p['queued_attack']=False
    p['guard']=False;p['warding']=False
    if not safe: p['last']=now+.5
    p['event']+=1
    p['animation']='swap'
    p['notice']=p['weapon']['material']+' '+p['weapon']['kind']+' equipped'

def swap_weapon(p,now,safe):
    check_weapon_swap(p,now,safe)
    swap_weapon_slots(p)
    finish_weapon_swap(p,now,safe)

def equip_ancestral_relic(p):
    relic=p['relic']
    if not relic or not relic['awakened'] or relic.get('equipped'): raise ValueError('Awaken the dormant relic first')
    if p['backup_weapon']['id']==relic['item']['id']:
        swap_weapon_slots(p)
    else:
        if len(p['items'])>=capacity(p): raise ValueError('Free one inventory slot')
        replace_loadout_weapon(p,'weapon',copy.deepcopy(relic['item']))
    p['notice']='Ancestral relic equipped'

def toggle_favorite(p,key):
    if key not in favorite_candidates(p): raise ValueError('Select an owned weapon or potion')
    if key in p['favorites']:
        p['favorites'].remove(key)
    elif len(p['favorites'])<FAVORITE_LIMIT:
        p['favorites'].append(key)
    else: raise ValueError('Favorites are full (8 maximum)')

def activate_favorite(p,key,now,safe):
    if key not in p['favorites'] or key not in favorite_candidates(p):
        raise ValueError('Favorite unavailable')
    if p['hp']<=0: raise ValueError('Restore first')
    if key in POTION_HEAL or key in TONIC_NAMES:
        consume_potion(p,key)
        return
    if p['weapon']['id']==key: return
    if p['backup_weapon']['id']==key:
        swap_weapon(p,now,safe)
        return
    check_weapon_swap(p,now,safe)
    if p['relic'] and p['relic']['item']['id']==key:
        equip_ancestral_relic(p)
    else:
        equip_item(p,next(i for i in p['items'] if i['id']==key))
    finish_weapon_swap(p,now,safe)

GATE_POSITIONS=((8.5,7.5),(10.5,3.5),(15.5,3.5),(20.5,6.5),(20.5,12.5),(15.5,15.5),(6.5,12.5))
def gateways(r):
    if not in_hub(r): return []
    next_floor=r['floor']+int(r['wave']>0 and r['cleared']>=r['wave'])
    first=max(1,next_floor-len(GATE_POSITIONS)+1)
    return [dict(floor=floor,theme=theme_for_floor(floor),layout=layout_name(r['generator_version'] if floor==r['floor'] else generator_for_floor(floor)),x=x,y=y,available=floor==next_floor,encounter=encounter_label(floor),hint=DRAGON_HINTS[dragon_element(floor)] if boss_for(floor)=='Dragon' else '')
            for floor,(x,y) in zip(range(first,next_floor+1),GATE_POSITIONS)]

def enter_gate(r,p,floor):
    gate=next((g for g in gateways(r) if g['floor']==floor and g['available']),None)
    if not gate or p['hp']<=0:raise ValueError('That gate is not available')
    dx,dy=gate['x']-p['x'],gate['y']-p['y']
    if math.hypot(dx,dy)>2.2 or abs((math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi)>.9:
        raise ValueError('Face the unlocked gateway')
    p['ready']=True;p['station']=None
    p['notice']='Ready at '+gate['theme']
    if all(hero['ready'] for hero in active(r)):spawn(r)

def forge_mythic(p,key,slot):
    if slot not in ('weapon','backup_weapon','armor') or not isinstance(key,str):
        raise ValueError('Choose an equipped item and owned material')
    material,_,element=key.partition(':')
    recipe=MYTHIC_FORGE.get(material)
    if not recipe or p['mythic_materials'].get(key,0)<1 or p['materials']<3:
        raise ValueError('Requires the recovered mythic component and three materials')
    name,allowed=recipe
    if slot=='armor' and allowed!='both':raise ValueError('This material is for weapons')
    if material.startswith('Dragon') and element not in ELEMENTS:raise ValueError('Missing dragon provenance')
    if material.startswith(('Hydra','Manticore')):element='Venom'
    elif material=='PhylacteryShard':element='Void'
    gear=p[slot]
    p['mythic_materials'][key]-=1
    if not p['mythic_materials'][key]:del p['mythic_materials'][key]
    p['materials']-=3
    gear.update(material=name,affinity=element,mythic_source=key,creator=p['name']);gear['durability']=max_durability(gear)
    if material=='ManticoreStinger':gear['enchant']='Venom'
    advance_profession(p);p['notice']=name+' forged'

def safe_name(value,default):
    if not isinstance(value,str):raise ValueError('Invalid name')
    return ''.join(c for c in value.strip() if c.isprintable())[:32] or default

def apply_style(p,entry,safe):
    augment=entry['augmentation']
    if not safe and augment!=p['augmentation']:raise ValueError('Change body augmentation at the sanctuary')
    p.update(style_moves=list(entry['moves']),style_conditions=list(entry['conditions']),augmentation=augment,style_name=entry['name'],style_index=0,style_last=0)

def select_style(p,slot,now,safe):
    if slot not in p['styles']:raise ValueError('Train that style first')
    if p['hp']<=0 or p['strike'] or (not safe and now<p['last']):raise ValueError('Wait for recovery')
    apply_style(p,p['styles'][slot],safe)
    if not safe:p['last']=now+.35
    p['notice']='Style equipped: '+p['style_name']

def choose_style(p,r,now,reach):
    moves=p['style_moves'];conditions=normalize_style_conditions(moves,p['style_conditions'])
    index=p['style_index'] if now-p['style_last']<2.5 else 0
    for offset in range(len(moves)):
        candidate=(index+offset)%len(moves);condition=conditions[candidate]
        valid=condition=='Always' or (condition=='After parry' and p.get('parry_until',0)>now) or (condition=='After evade' and p['dodge_until']+.65>now) or (condition=='Low stamina' and p['stamina']<45)
        if condition=='Target staggered':
            valid=any(e.get('slow_until',0)>now and abs((math.atan2(e['y']-p['y'],e['x']-p['x'])-p['a']+math.pi)%(2*math.pi)-math.pi)<.65 and math.hypot(e['x']-p['x'],e['y']-p['y'])<reach and sight(r,p['x'],p['y'],e['x'],e['y']) for e in r['enemies'])
        if valid:return candidate,moves[candidate]
    return None

def experiment_brew(p,ingredients,method):
    result,count=brew_result(ingredients,method)
    cost=Counter(ingredients)
    if any(p['resources'][resource]<qty for resource,qty in cost.items()):raise ValueError('Insufficient ingredients')
    for resource,qty in cost.items():p['resources'][resource]-=qty
    if result in TONIC_NAMES:p['tonics'][result]+=count
    else:p[POTION_HEAL[result][0]]+=count
    advance_profession(p,'Alchemy');p['notice']='Brewed '+str(count)+' '+result.replace('_',' ')

def temper_item(p,slot,profile):
    if slot not in ('weapon','backup_weapon') or profile not in TEMPER_PROFILES:raise ValueError('Choose a weapon and temper')
    gear=p[slot]
    if gear.get('temper','Balanced')==profile:raise ValueError('Already tempered that way')
    if p['resources']['ore']<2 or p['resources']['coal']<1:raise ValueError('Requires two ore and one coal')
    p['resources']['ore']-=2;p['resources']['coal']-=1
    gear['temper']=profile;gear['durability']=min(gear['durability'],max_durability(gear))
    advance_profession(p,'Smithing');p['notice']=profile+' temper applied'

def inscribe_words(p,slot,word,modifier):
    if slot not in ('weapon','backup_weapon','armor') or word not in (WORDS_ARMOR if slot=='armor' else WORDS_WEAPON) or modifier not in WORD_MODIFIERS:raise ValueError('Choose valid words for the equipment slot')
    cost=3 if modifier=='Potent' else 2
    if p['resources']['essence']<cost or p['resources']['crystal']<1:raise ValueError('Insufficient essence or crystal')
    p['resources']['essence']-=cost;p['resources']['crystal']-=1
    p[slot].update(enchant=word,word_modifier=modifier)
    advance_profession(p,'Enchanting');p['notice']=word+' inscription applied'

EQUIPMENT_RECIPES=tuple(name for name in RECIPES if name in (*MATERIALS,'Enchant','Frost Ward','Repair'))
EQUIPMENT_ORDER_TTL=120

def owned_gear(p,key):
    return next((gear for gear in (p['weapon'],p['backup_weapon'],p['armor'],*p['items']) if gear['id']==key),None)

def assert_unreserved(p,gear):
    if gear and p['equipment_escrow'].get('target')==gear['id']:
        raise ValueError('Equipment reserved for your friend; cancel the request first')

def equipment_spec(gear,q, specialist):
    operation=q.get('operation')
    if operation=='recipe':
        name=q.get('value')
        if name not in EQUIPMENT_RECIPES:raise ValueError('Choose an equipment recipe')
        profession=RECIPES[name][0]
        cost,_=recipe_cost(name,profession,specialist['profession_levels'].get(profession,0))
        spec=dict(operation=operation,value=name,label=name)
    elif operation=='temper':
        name=q.get('value')
        if gear['kind']=='Armor' or name not in TEMPER_PROFILES or gear.get('temper','Balanced')==name:
            raise ValueError('Choose a different weapon temper')
        profession='Smithing';cost={'ore':2,'coal':1}
        spec=dict(operation=operation,value=name,label=name+' temper')
    elif operation=='word':
        word=q.get('value');modifier=q.get('modifier')
        if word not in (WORDS_ARMOR if gear['kind']=='Armor' else WORDS_WEAPON) or modifier not in WORD_MODIFIERS:
            raise ValueError('Invalid inscription for equipment')
        profession='Enchanting';cost={'essence':3 if modifier=='Potent' else 2,'crystal':1}
        spec=dict(operation=operation,value=word,modifier=modifier,label=word+' / '+modifier)
    else:raise ValueError('Unknown equipment operation')
    return spec,profession,cost

def party_member(r,key):
    return next(((token,hero) for token,hero in r['players'].items() if hero['public_id']==key), (None,None))

def specialist_ready(r,hero,profession):
    station=PROFESSION_STATIONS[profession]
    return (hero in active(r) and hero['profession']==profession and hero.get('station')==station
            and station_near(r,hero,station))

def close_equipment_order(r,order,reason=None):
    token,owner=party_member(r,order['requester'])
    if owner is not None:
        if reason:
            for k,v in owner['equipment_escrow'].get('cost',{}).items():owner['resources'][k]+=v
            owner['notice']='Equipment request returned: '+reason
        owner['equipment_escrow']={}
        persist(token,owner)
    r['equipment_orders'].remove(order)

def expire_equipment_orders(r,now):
    for order in list(r['equipment_orders']):
        _,owner=party_member(r,order['requester'])
        _,specialist=party_member(r,order['recipient'])
        if (not in_hub(r) or now>=order['expires'] or owner not in active(r)
                or specialist not in active(r)):
            close_equipment_order(r,order,'Request expired or party member disconnected')

def equipment_order_action(action,q,t,p,r):
    if not in_hub(r) or p['hp']<=0:raise ValueError('Equipment requests require a living adventurer in the cathedral')
    if action=='request_equipment':
        if p['equipment_escrow'] or p['order_escrow'] or len(r['equipment_orders'])>=12:
            raise ValueError('Complete or cancel your existing work order first')
        _,specialist=party_member(r,q.get('recipient'))
        gear=owned_gear(p,q.get('item'))
        if not gear or specialist is None or specialist is p:raise ValueError('Choose owned equipment and another adventurer')
        if p['relic'] and gear['id']==p['relic']['item']['id']:raise ValueError('Ancestral relics require the ancestral altar')
        spec,profession,cost=equipment_spec(gear,q,specialist)
        if not specialist_ready(r,specialist,profession):raise ValueError('Friend must specialize in '+profession+' and be at '+STATIONS[PROFESSION_STATIONS[profession]]['title'])
        if any(p['resources'][k]<v for k,v in cost.items()):raise ValueError('Required ingredients: '+', '.join(str(v)+' '+k for k,v in cost.items()))
        preview=copy.deepcopy(gear)
        order=dict(id=secrets.token_hex(8),requester=p['public_id'],recipient=specialist['public_id'],
                   owner_name=p['name'],recipient_name=specialist['name'],target=gear['id'],gear=preview,
                   profession=profession,cost=cost,expires=time.monotonic()+EQUIPMENT_ORDER_TTL,**spec)
        for k,v in cost.items():p['resources'][k]-=v
        p['equipment_escrow']={'target':gear['id'],'cost':cost}
        r['equipment_orders'].append(order)
        p['notice']='Equipment request sent to '+specialist['name']
        specialist['notice']=p['name']+' sent an equipment request'
        return
    order=next((o for o in r['equipment_orders'] if o['id']==q.get('id')),None)
    if not order:raise ValueError('Request no longer available')
    if action=='cancel_equipment':
        if order['requester']!=p['public_id']:raise ValueError('Only the owner can cancel')
        close_equipment_order(r,order,'Cancelled')
        return
    if order['recipient']!=p['public_id']:raise ValueError('Only the invited specialist can respond')
    if action=='reject_equipment':
        close_equipment_order(r,order,'Declined');p['notice']='Request declined'
        return
    if not specialist_ready(r,p,order['profession']):raise ValueError('Return to the required specialist station')
    _,owner=party_member(r,order['requester'])
    if owner not in active(r) or time.monotonic()>=order['expires']:raise ValueError('Requester unavailable or request expired')
    gear=owned_gear(owner,order['target'])
    if gear is None or owner['equipment_escrow'].get('target')!=order['target']:
        raise ValueError('Reserved item unavailable')
    if order['operation']=='recipe':apply_gear_recipe(gear,order['value'])
    elif order['operation']=='temper':
        gear['temper']=order['value'];gear['durability']=min(gear['durability'],max_durability(gear))
    else:gear.update(enchant=order['value'],word_modifier=order['modifier'])
    advance_profession(p,order['profession'])
    owner['notice']='Equipment improved by '+p['name']+': '+order['label']
    p['notice']='Completed '+owner['name']+"'s equipment request"
    close_equipment_order(r,order)

def sanctuary(action,q,t,p,r):
    if action in ('request_equipment','accept_equipment','cancel_equipment','reject_equipment'):
        equipment_order_action(action,q,t,p,r);persist(t,p);return
    if action in ('sell','list','salvage'):assert_unreserved(p,owned_gear(p,q.get('item')))
    if action in ('craft','temper','inscribe_words','forge_mythic','assemble_equipment','appearance'):
        slot=q.get('slot','weapon')
        if action!='craft' or q.get('value') in EQUIPMENT_RECIPES:assert_unreserved(p,p.get(slot))
    if action=='order' and p['equipment_escrow']:raise ValueError('Complete or cancel your equipment request first')
    if action=='enter_gate': enter_gate(r,p,q.get('floor'))
    elif action=='start':
        if p['hp']<=0: raise ValueError('Restore first')
        p['ready']=not p['ready']
        if all(v['ready'] for v in active(r)): spawn(r)
    elif action=='return_sanctuary':
        r['hub']=True
        for hero in r['players'].values():
            x,y=ALTAR_SPAWN if hero['hp']<=0 else HUB_SPAWN;hero.update(x=x,y=y,a=0,ready=False,station=None,notice='Returned to the cathedral')
        r['status']='Cathedral sanctuary — next gate revealed'
    elif action=='commission_weapon':
        commission_weapon(p,q.get('recipe'))
    elif action=='purchase_supply':
        supply=q.get('value');price=SUPPLY_PRICES.get(supply)
        if price is None:raise ValueError('Unknown supply')
        if supply=='pack' and p['pack']>=1 or supply=='bag' and p['pack']>=2:raise ValueError('Already upgraded')
        if p['gold']<price:raise ValueError('Insufficient gold')
        p['gold']-=price
        if supply=='pack':p['pack']=1
        elif supply=='bag':p['pack']=2
        elif supply=='potion':p['potions']+=1
        elif supply=='greater_potion':p['greater_potions']+=1
        else:p['tonics'][supply]+=1
        p['notice']='Supply purchased'
    elif action=='repair_gear':
        slot=q.get('slot')
        if slot not in ('weapon','backup_weapon','armor'):raise ValueError('Choose equipped gear')
        gear=p[slot];missing=max(0,max_durability(gear)-gear['durability'])
        if not missing:raise ValueError('Equipment already repaired')
        cost=max(1,(missing+2)//3)
        if p['gold']<cost:raise ValueError('Insufficient gold')
        p['gold']-=cost;gear['durability']=max_durability(gear);p['notice']='Equipment repaired'
    elif action=='heal':
        if p['hp']>0 and p['gold']<5: raise ValueError('Need 5 gold')
        if p['hp']>0: p['gold']-=5
        x,y=(p['x'],p['y']) if in_hub(r) else (2.5,2.5)
        p.update(hp=p['maxhp'],mana=p['maxmana'],stamina=100,x=x,y=y)
    elif action=='deposit': save(t,bank(t)+p['gold']);p['gold']=0
    elif action=='withdraw':
        if bank(t)<5: raise ValueError('Need 5 bank gold')
        save(t,bank(t)-5);p['gold']+=5
    elif action in ('sell','equip','list','publish','salvage'):
        i=next((i for i in p['items'] if i['id']==q.get('item')),None)
        if i is None: raise ValueError('Select an item')
        if action=='sell': p['gold']+=value(i);p['items'].remove(i)
        elif action=='salvage':
            p['items'].remove(i)
            resource='hide' if i['kind']=='Armor' else 'silver' if i['material']=='Silver' else 'obsidian' if i['material']=='Obsidian' else 'ore'
            p['resources'][resource]+=1
            p['materials']+=1+min(3,i['ep']//10)
            p['notice']='Salvaged '+i['material']+' '+i['kind']
        elif action=='equip': equip_item(p,i)
        elif action=='list':
            price=q.get('price')
            if not isinstance(price,int) or not 1<=price<=10000: raise ValueError('Price must be 1–10000')
            db.execute('INSERT INTO market VALUES(?,?,?,?)',(i['id'],t,price,json.dumps(i)));p['items'].remove(i)
        else: db.execute('INSERT INTO archive(kind,data) VALUES(?,?)',('Armory',json.dumps(dict(name=p['name'],item=i))))
    elif action=='buy':
        row=db.execute('SELECT seller,price,item FROM market WHERE id=?',(q.get('item'),)).fetchone()
        if not row or row[0]==t or bank(t)<row[1] or len(p['items'])>=capacity(p): raise ValueError('Purchase unavailable')
        save(t,bank(t)-row[1]);save(row[0],bank(row[0])+row[1]);p['items'].append(json.loads(row[2]))
        db.execute('DELETE FROM market WHERE id=?',(q['item'],))
    elif action=='assign_backup': assign_backup(p,q.get('item'))
    elif action=='profession':
        if q.get('value') not in PROFESSIONS: raise ValueError('Unknown profession')
        p['profession']=q['value']
    elif action=='spellbook':
        runes=q.get('runes');form=q.get('form','Bolt');modifier=q.get('modifier','None');links=q.get('links')
        compiled=validate_circle(p,runes,form,modifier,links)
        name=safe_name(q.get('name',''),' '.join(runes)+' '+form)
        p.update(runes=list(runes),spell_form=form,spell_modifier=modifier,spell_links=compiled['links'],spell_name=name)
        slot=q.get('slot')
        if slot in ('1','2','3'):
            p['grimoire'][slot]=dict(runes=list(runes),form=form,modifier=modifier,links=compiled['links'],name=name)
    elif action=='stance':
        if q.get('value') not in ('Balanced','Aggressive','Defensive') or q.get('technique') not in ('Slash','Lunge','Flurry'): raise ValueError('Unknown technique')
        p['stance']=q['value'];p['technique']=q['technique']
    elif action=='train_style':
        moves=q.get('moves');augment=q.get('augmentation','None');conditions=q.get('conditions')
        validate_style(p,moves,augment,conditions,browser=bool(r.get('browser_edition')))
        if augment!='None' and augment!=p['augmentation'] and augment not in p['unlocked_augments']:
            if r.get('browser_edition'):p['gold']-=40
            else:p['materials']-=4
            p['unlocked_augments'].append(augment)
        entry=dict(moves=list(moves),conditions=normalize_style_conditions(moves,conditions),augmentation=augment,name=safe_name(q.get('name',''),'Custom style'))
        slot=q.get('slot')
        if slot in ('1','2','3'):p['styles'][slot]=entry
        apply_style(p,entry,True);p['notice']='Custom style trained'
    elif action=='clear_style':
        p['style_moves']=[];p['style_conditions']=[];p['style_name']='';p['augmentation']='None';p['style_index']=0;p['style_last']=0;p['notice']='Default fighting style restored'
    elif action=='brew':experiment_brew(p,q.get('ingredients'),q.get('method'))
    elif action=='temper':temper_item(p,q.get('slot'),q.get('profile'))
    elif action=='inscribe_words':inscribe_words(p,q.get('slot'),q.get('word'),q.get('modifier'))
    elif action=='multiclass':
        if p['level']<3 or p['secondary'] or q.get('value') not in CLASSES or q['value']==p['cls']: raise ValueError('Requires level 3 and a new class')
        p['secondary']=q['value']
    elif action=='forge_mythic':forge_mythic(p,q.get('material'),q.get('slot','weapon'))
    elif action=='craft':
        craft_recipe(p,q.get('value'),q.get('slot','weapon'))
    elif action=='order':
        recipe=q.get('value');slot=q.get('slot','weapon')
        if recipe not in RECIPES: raise ValueError('Unknown recipe')
        if len(r['orders'])>=12 or any(o['requester']==p['public_id'] for o in r['orders']): raise ValueError('One outstanding order per player')
        validate_recipe(p,recipe,slot)
        specialty=RECIPES[recipe][0]
        cost,fallback=recipe_cost(recipe,specialty,0)
        if not all(p['resources'][k]>=v for k,v in cost.items()): raise ValueError('Work orders require the listed raw materials')
        for k,v in cost.items(): p['resources'][k]-=v
        p['order_escrow']=dict(cost)
        r['orders'].append(dict(id=secrets.token_hex(8),requester=p['public_id'],name=p['name'],recipe=recipe,slot=slot,cost=cost,target=p[slot]['id'] if recipe in (*MATERIALS,'Enchant','Frost Ward','Repair') else None))
        p['notice']='Work order posted'
    elif action in ('fulfill_order','cancel_order'):
        order=next((o for o in r['orders'] if o['id']==q.get('id')),None)
        if not order: raise ValueError('Order no longer available')
        owner=next(((token,hero) for token,hero in r['players'].items() if hero['public_id']==order['requester']),None)
        if not owner: raise ValueError('Requester disconnected')
        owner_token,hero=owner
        if action=='cancel_order':
            if hero is not p: raise ValueError('Only requester can cancel')
            for k,v in order['cost'].items(): p['resources'][k]+=v
        else:
            if hero is p or RECIPES[order['recipe']][0]!=p['profession']: raise ValueError('Requires another player with the matching profession')
            slot=order['slot']
            if order.get('target'):
                slot=next((field for field in ('weapon','backup_weapon','armor') if hero[field]['id']==order['target']),None)
                if slot is None: raise ValueError('Requester must equip the original work order target')
            validate_recipe(hero,order['recipe'],slot)
            apply_recipe(hero,order['recipe'],slot)
            advance_profession(p);p['gold']+=2
            persist(owner_token,hero)
        hero['order_escrow']={};persist(owner_token,hero)
        r['orders'].remove(order)
    elif action=='assemble_equipment':
        slot=q.get('slot');chosen=q.get('components');category='weapon' if slot=='backup_weapon' else slot
        if category not in COMPONENTS or not isinstance(chosen,dict) or set(chosen)!=set(COMPONENTS[category]): raise ValueError('Choose every component on the selected equipment slot')
        if any(value not in COMPONENTS[category][key] for key,value in chosen.items()): raise ValueError('Unknown component')
        gear=p[slot];old=equipment_components(gear,category);cost=sum(old[k]!=v for k,v in chosen.items())
        if cost>p['materials']: raise ValueError('Insufficient materials for assembly')
        p['materials']-=cost;gear['components']=dict(chosen);p['notice']='Equipment components assembled'
    elif action=='appearance':
        choices={'trim':['Bronze','Silver','Gold'],'palette':list(PALETTES),'heraldry':HERALDRIES,'guard':COSMETIC_GUARDS,'grip':['Leather','Cloth'],'finish':['Matte','Polished'],'style':ARMOR_STYLES}
        slot=q.get('slot','weapon')
        if slot not in ('weapon','backup_weapon','armor'):raise ValueError('Unknown equipment slot')
        gear=p[slot]
        if slot=='armor':
            parts=gear.setdefault('visual_parts',{})
            for key,values in ARMOR_VISUALS.items():
                if q.get(key) in values:parts[key]=q[key]
        else:
            # Independent visual fields; the functional component record is never modified here.
            for key,values in (('blade_style',COSMETIC_BLADES),('pommel_style',COSMETIC_POMMELS)):
                if q.get(key) in values:gear[key]=q[key]

        for k,values in choices.items():
            if q.get(k) in values: gear[k]=q[k]
        for channel in ('cloth_color','trim_color','metal_color'):
            if q.get('reset_colors'): gear.pop(channel,None)
            color=q.get(channel)
            if isinstance(color,str) and len(color)==7 and color[0]=='#' and all(c in '0123456789abcdefABCDEF' for c in color[1:]): gear[channel]=color.lower()
        p['notice']='Appearance saved — combat statistics unchanged'
    elif action=='publish_spell':
        db.execute('INSERT INTO archive(kind,data) VALUES(?,?)',('Library',json.dumps(dict(name=p['name'],runes=p['runes'],form=p['spell_form'],modifier=p['spell_modifier'],links=p['spell_links'],spell_name=p['spell_name'],stance=p['stance'],technique=p['technique']))))
    elif action=='recover':
        row=db.execute("SELECT data FROM archive WHERE id=? AND kind='Echo'",(q.get('id'),)).fetchone()
        if not row or len(p['items'])>=capacity(p): raise ValueError('Unavailable')
        snap=json.loads(row[0])
        if snap['recovered'] or r['wave']<snap['wave']: raise ValueError('Echo unavailable at this depth')
        recovered=dict(snap['weapon'],id=uuid.uuid4().hex,ep=0);p['items'].append(recovered)
        snap['recovered']=True;db.execute('UPDATE archive SET data=? WHERE id=?',(json.dumps(snap),q['id']))
    elif action=='reforge':
        relic=p['relic']
        currency='gold' if r.get('browser_edition') else 'materials';cost=50 if currency=='gold' else 5
        if not relic or not relic['awakened'] or p[currency]<cost:raise ValueError('Awaken relic and collect '+str(cost)+' '+currency)
        form=q.get('form',CLASSES[p['cls']][3])
        if form not in WEAPONS: raise ValueError('Unknown relic form')
        p[currency]-=cost
        gear=next((weapon for weapon in (p['weapon'],p['backup_weapon']) if weapon['id']==relic['item']['id']),relic['item'])
        gear['kind']=form
        gear['durability']=max_durability(gear)
        p['notice']='Relic reforged; ancestral identity preserved'
    elif action=='equip_relic': equip_ancestral_relic(p)
    else: raise ValueError('Unknown sanctuary action')
    persist(t,p)
def combat_action(action,p,r,now):
    factor=ancestry_multiplier(p)
    if action=='dodge':
        if p['stamina']<22 or now<p['dodge_until']+.5: return
        p['stamina']-=22;p['dodge_until']=now+.35;p['grab_until']=0
        for _ in range(8):
            x=p['x']-math.cos(p['a'])*.12*factor;y=p['y']-math.sin(p['a'])*.12*factor
            if clear(r,x,y): p['x'],p['y']=x,y
        p['notice']='Evade';return
    if p['strike'] or now<p['last']:
        if action=='attack': p['queued_attack']=True;p['attack_feedback']='Attack queued'
        return
    if action in ('power','secondary_power'):
        cls=p['secondary'] if action=='secondary_power' else p['cls']
        if not cls: raise ValueError('Choose a secondary class first')
        clock='secondary_at' if action=='secondary_power' else 'power_at'
        name,key,cost,cooldown,effect,damage=POWERS[cls]
        damage*=factor
        if now<p[clock] or p[key]<cost: return
        p[key]-=cost;p[clock]=now+cooldown;p['last']=now+.55
        p['notice']=name;p['event']+=1;p['animation']='power'
        if effect=='heal':
            for ally in active(r):
                if math.hypot(ally['x']-p['x'],ally['y']-p['y'])<5: ally['hp']=min(ally['maxhp'],ally['hp']+damage)
            return
        if effect=='ward':
            for ally in active(r):
                if math.hypot(ally['x']-p['x'],ally['y']-p['y'])<5: ally['ward_until']=now+5*factor
            return
        if effect=='rage': p['rage_until']=now+5*factor;return
        if effect=='summon': p['summon']=dict(until=now+9*factor,next=now,damage=damage);return
        if effect=='dash':
            for _ in range(8):
                x=p['x']+math.cos(p['a'])*.12*factor;y=p['y']+math.sin(p['a'])*.12*factor
                if clear(r,x,y): p['x'],p['y']=x,y
        reach=7 if effect in ('pierce','frost','burst','drain') else 2.4
        p['strike']=dict(at=now+.15,aim=p['a'],damage=damage,range=reach,signature=name,
                         effect='burn' if effect=='burst' else effect,targets=3 if effect in ('burst','pierce') else 1,angle=.65)
        return
    if action=='spell':
        if p.get('silence_until',0)>now:p['attack_feedback']='Spell circle disrupted';return
        compiled=compile_spell(p['runes'],p['spell_form'],p['spell_modifier'],p['spell_links'])
        key='mana';cost=compiled['cost'];delay=compiled['cast_time'];recovery=compiled['recovery']
        expertise=min(.2,p['mastery'].get(compiled['signature'],0)*.005)
        cost=max(1,math.ceil(cost*(1-expertise)));delay*=1-expertise
        if p['cls'] in ('Wizard','Sorcerer','Warlock','Cleric','Druid','Necromancer','Summoner'): cost=max(5,cost-3)
        if p['weapon']['kind'] in ('Staff','Scepter') and p['weapon']['material'] in ('Dragon Scale','Lich Shard'):
            cost=max(1,math.ceil(cost*(.8 if p['weapon']['material']=='Dragon Scale' else .88)));delay*=.85
        if p['weapon'].get('enchant')=='Focus':cost=max(1,math.ceil(cost*(1-.16*word_power(p['weapon']))))
        if p['weapon'].get('enchant')=='Channeling':compiled['damage']*=1+.12*word_power(p['weapon'])
        if p['weapon'].get('enchant')=='Quickcast':delay*=1-.15*word_power(p['weapon']);recovery*=1-.08*word_power(p['weapon'])
        if p['weapon'].get('word_modifier')=='Efficient':cost=max(1,math.ceil(cost*.9))
        effect={'Frost':'frost','Flame':'burn','Storm':'stun','Light':'drain','Void':'burn','Radiance':'drain'}[compiled['element']]
        if p['spell_modifier']=='Lingering': effect='burn' if effect=='burn' else 'frost'
        strike=dict(compiled,effect=effect,is_spell=True)
    else:
        damage,reach,cost,delay,recovery=WEAPONS.get(p['weapon']['kind'],WEAPONS['Sword'])
        damage+=MATERIALS[p['weapon']['material']][0]+p['weapon']['ep']//8+(p['level']-1)*2
        strength,energy,timing=component_factors(p['weapon'],'weapon')
        damage*=strength;cost=math.ceil(cost*energy);delay*=timing;recovery*=timing
        if p['weapon']['durability']<=0: damage*=.5
        if p['stance']=='Aggressive': damage*=1.25;cost+=4
        if p['stance']=='Defensive': damage*=.8;cost-=3
        if p['technique']=='Flurry': damage*=1.15;cost+=5;recovery*=.75
        if p['technique']=='Lunge': reach+=.65;delay+=.08
        if p['weapon']['enchant']=='Ember': damage+=5*word_power(p['weapon'])
        if p['weapon'].get('word_modifier')=='Efficient':cost=max(1,math.ceil(cost*.9))
        if p['rage_until']>now: damage*=1.5
        strike=dict(damage=damage,range=reach,signature=p['technique'],targets=1,effect='venom' if p['weapon']['enchant']=='Venom' else 'stun' if p['weapon']['enchant']=='Storm' else 'frost' if p['weapon']['enchant']=='Frost Ward' else 'stun' if p['weapon']['kind']=='Warhammer' else None,is_melee=p['weapon']['kind']!='Bow')
        selected=choose_style(p,r,now,reach) if p['style_moves'] and strike['is_melee'] else None
        if selected:
            index,move=selected
            strength,energy,timing,extra_reach,targets,effect=MARTIAL_MOVES[move]
            strike.update(damage=damage*strength,range=reach+extra_reach,signature=move,targets=targets,effect=effect or strike['effect'])
            cost=math.ceil(cost*energy);delay*=timing;recovery*=timing
            if p['augmentation']=='Emberheart':
                strike['damage']*=1.15;strike['effect']=strike['effect'] or 'burn';cost+=4
            strike['style_next']=(index+1)%len(p['style_moves'])
        key='stamina'
    if p['weapon'].get('word_modifier')=='Stable':recovery*=.92
    if p['weapon'].get('enchant') in ('Storm','Frost Ward'):strike['effect_duration']=word_power(p['weapon'])
    if p[key]<cost: p['attack_feedback']='Insufficient '+key;return
    p['attack_feedback']='Windup';p['animation']=action;p['animation_windup']=delay;p['animation_duration']=max(delay+.14,recovery);p[key]-=cost;p['last']=now+recovery;p['event']+=1
    strike['damage']*=factor*(1+min(.2,p['mastery'].get(strike['signature'],0)*.005))
    p['strike']=dict(strike,at=now+delay,aim=p['a'])
    if 'style_next' in strike:
        p['style_index']=strike['style_next'];p['style_last']=now
        p['attack_feedback']=strike['signature']+' windup'
    if action=='attack': p['weapon']['durability']=max(0,p['weapon']['durability']-1)

def character_list(account):
    if not isinstance(account,str) or not account or not profile(account) or account_for(account)!=account:return []
    tokens=[account]+[row[0] for row in db.execute('SELECT token FROM character_accounts WHERE account=? AND token<>? ORDER BY rowid',(account,account))]
    return [dict(token=token,name=data.get('name','Adventurer'),cls=data['cls'],ancestry=data['ancestry'],level=data['level'],
                 profession=data.get('profession','Smithing'),talent=data.get('talent','None'),armor=data['armor'],weapon=data['weapon']) for token in tokens if (data:=profile(token))]

def party_info(r,t):
    if r.get('leader') not in r['players']:r['leader']=next(iter(r['players']),None)
    now=time.monotonic()
    r['pings']=[ping for ping in r['pings'] if ping['until']>now and ping['seed']==r['seed'] and ping['hub']==in_hub(r)]
    return dict(pings=r['pings'],limit=r['party_limit'],leader=r['players'][r['leader']]['public_id'] if r['leader'] else None,
                members=[dict(id=hero['public_id'],name=hero['name'],cls=hero['cls'],ancestry=hero['ancestry'],level=hero['level'],
                              hp=hero['hp'],maxhp=hero['maxhp'],mana=hero['mana'],maxmana=hero['maxmana'],ready=hero['ready'],
                              online=now-hero['seen']<25,profession=hero['profession'],self=token==t) for token,hero in r['players'].items()],
                chat=r['chat'])

def party_message(r,p,q,now):
    if now-p.get('chat_at',-100)<.65:raise ValueError('Wait before sending another message')
    message=q.get('message','')
    if not isinstance(message,str):raise ValueError('Invalid message')
    message=' '.join(message.split())[:140]
    if not message or not message.isprintable():raise ValueError('Enter a printable message')
    p['chat_at']=now
    r['chat'].append(dict(id=secrets.token_hex(6),name=p['name'],message=message))
    del r['chat'][:-30]
    if q.get('ping') is True and message in ('Need healing','Need help','Regroup at entrance'):
        r['pings'].append(dict(x=p['x'],y=p['y'],name=p['name'],message=message,until=now+12,seed=r['seed'],hub=in_hub(r)))
        del r['pings'][:-8]

def snapshot(r,t,p):
    return dict(map_key='cathedral' if in_hub(r) else str(r['seed'])+':'+str(r['floor'])+':'+str(r['generator_version']),
                expedition=expedition_info(r['floor']),descent=floor_exit(r),supplies=SUPPLY_PRICES,
                repairs={slot:max(0,(max_durability(p[slot])-p[slot]['durability']+2)//3) for slot in ('weapon','backup_weapon','armor')},party=party_info(r,t),map=world_map(r),hub=in_hub(r),stations=[dict(id=key,**data) for key,data in STATIONS.items()] if in_hub(r) else [],gateways=gateways(r),encounter=encounter_label(r['floor']),hazards=r.get('hazards',[]) if not r['safe'] else [],boss_markers=r.get('boss_markers',[]) if not in_hub(r) else [],seed=r['seed'],generator_version=r['generator_version'],layout=layout_name(r['generator_version']),floor=r['floor'],theme=r['theme'],theme_description=THEME_DESCRIPTIONS.get(r['theme'],'')+(' · '+DRAGON_HINTS[dragon_element(r['floor'])] if boss_for(r['floor'])=='Dragon' else ''),cleared=r['cleared'],wave=r['wave'],safe=r['safe'],status=r['status'],traps=r['traps'] if not r['wipe'] and not in_hub(r) else [],chests=[{k:v for k,v in ch.items() if k!='mimic'} for ch in r['chests']] if not r['wipe'] and not in_hub(r) else [],enemies=[{k:v for k,v in e.items() if k!='burn_owner'} for e in r['enemies']],me=p,
                others=[dict(moving=v.get('moving',False),attacking=bool(v['strike']),**{k:v[k] for k in ('x','y','a','name','hp','cls','ancestry','weapon','armor','ready','public_id','profession','station','profession_levels')}) for k,v in r['players'].items() if k!=t and time.monotonic()-v['seen']<25],
                bank=bank(t),capacity=capacity(p),equipment_orders=[o for o in r['equipment_orders'] if p['public_id'] in (o['requester'],o['recipient'])],equipment_recipes={name:RECIPES[name] for name in EQUIPMENT_RECIPES},orders=r['orders'] if p.get('station')=='guild' and in_hub(r) else [],recipes={name:recipe for name,recipe in RECIPES.items() if PROFESSION_STATIONS[recipe[0]]==p.get('station')} if in_hub(r) else {},
                market=[dict(id=i,price=price,item=json.loads(data)) for i,price,data in db.execute('SELECT id,price,item FROM market LIMIT 100')] if in_hub(r) and p.get('station')=='exchange' else [],
                archive=[dict(id=i,kind=kind,data=json.loads(data)) for i,kind,data in db.execute('SELECT id,kind,data FROM archive ORDER BY id DESC LIMIT 30')] if in_hub(r) and p.get('station')=='library' else [])
def move_player(r,p,q,now):
    dt=min(.15,max(0,now-p['move']));p['move']=now
    p['moving']=bool(q.get('dx') or q.get('dy'))
    p['a']=number(q['a'])%(2*math.pi)
    dx=max(-1,min(1,number(q['dx'])));dy=max(-1,min(1,number(q['dy'])))
    norm=max(1,math.hypot(dx,dy))
    arcane=p['weapon']['kind'] in ('Staff','Scepter')
    guard_requested=bool(q.get('guard'))
    if not guard_requested or not arcane or p['mana']>=20: p['ward_exhausted']=False
    if guard_requested and arcane and p['mana']<8: p['ward_exhausted']=True
    guard=guard_requested and p['hp']>0 and (not arcane or (p['mana']>=8 and not p['ward_exhausted']))
    if guard and not p['guard']: p['guard_at']=now
    p['guard']=guard;p['warding']=guard and arcane
    requested=bool(q.get('sprint'))
    if not requested or p['stamina']>=20: p['sprint_exhausted']=False
    p['sprinting']=False
    if p['hp']<=0: return
    sprint=requested and not guard and not p['strike'] and not p['sprint_exhausted'] and p['stamina']>=18*dt and (dx or dy)
    speed=(1.7 if guard else 4.8 if sprint else 3)*ancestry_multiplier(p)*component_factors(p['armor'],'armor')[1]*(1.12 if p['augmentation']=='Quickstep' else .9 if p['augmentation']=='Stonehide' else 1)
    if p.get('grab_until',0)>now:speed*=.35
    elif p.get('slow_until',0)>now:speed*=.65
    x,y=p['x'],p['y']
    nx=x+dx/norm*dt*speed;ny=y+dy/norm*dt*speed
    # Walking stops at the ledge. Sprinting over the edge causes a fall, with
    # a bounded penalty and recovery at the entrance rather than an invalid tile.
    pit_edge=lambda xx,yy: any(tile_at(r,xx+ox,yy+oy)=='O' for ox,oy in ((-.16,-.16),(.16,-.16),(-.16,.16),(.16,.16)))
    def fall():
        p.update(x=2.5,y=2.5,a=p['a'],stamina=0,sprinting=False,sprint_exhausted=True,guard=False,warding=False,notice='Fell into the chasm — recovered at entrance')
        p['hp']=max(0,p['hp']-max(10,round(p['maxhp']*.22)))
        if p['hp']<=0:
            token=next(t for t,hero in r['players'].items() if hero is p)
            death(token,p,r)
    if dx and pit_edge(nx,p['y']):
        if sprint and not r['safe']:fall();return
        p['notice']='Chasm edge — use a bridge'
    elif clear(r,nx,p['y']): p['x']=nx
    if dy and pit_edge(p['x'],ny):
        if sprint and not r['safe']:fall();return
        p['notice']='Chasm edge — use a bridge'
    elif clear(r,p['x'],ny): p['y']=ny
    if p.get('station') and not station_near(r,p,p['station']):p['station']=None
    if p['ready'] and not in_hub(r):
        out=floor_exit(r)
        if not out or math.hypot(p['x']-out['x'],p['y']-out['y'])>2.2:p['ready']=False
    if sprint:
        distance=math.hypot(p['x']-x,p['y']-y)
        if distance>0:
            p['sprinting']=True;p['stamina']=max(0,p['stamina']-18*distance/speed)
            if p['stamina']<2:p['sprint_exhausted']=True

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'web'),**kw)
    def reply(self,obj,status=200):
        b=json.dumps(obj,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_POST(self):
        try:
            if self.path!='/api': raise ValueError('Unknown endpoint')
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=8192: raise ValueError('Invalid size')
            q=json.loads(self.rfile.read(n));action=q['action'];code=str(q.get('room','')).upper();t=q.get('token','')
            if not 1<=len(code)<=12 or not code.isascii() or not code.isalnum(): raise ValueError('Room code: 1–12 letters/numbers')
            with lock:
                if action=='characters':
                    account=q.get('account') or t
                    characters=character_list(account);result=dict(characters=characters,account=account if characters else '')
                elif action=='room_info':
                    exists=code in rooms or db.execute('SELECT 1 FROM expeditions WHERE code=?',(code,)).fetchone()
                    r=rooms.get(code) or (new_room(code) if exists else None)
                    result=dict(exists=bool(exists),members=len(r['players']) if r else 0,limit=r['party_limit'] if r else 4,
                                floor=r['floor'] if r else 1,safe=r['safe'] if r else True)
                elif action=='join':
                    account=q.get('account','')
                    creating=bool(q.get('create_new'))
                    mode=q.get('mode','legacy')
                    if mode not in ('legacy','host','solo','join','resume'):raise ValueError('Unknown expedition mode')
                    if account and (not isinstance(account,str) or not profile(account) or account_for(account)!=account):raise ValueError('Unknown account')
                    if creating:
                        if account and len(character_list(account))>=4:raise ValueError('Four character slots maximum')
                        t=secrets.token_hex(24)
                    elif not isinstance(t,str) or not profile(t):
                        if account:raise ValueError('Select a saved character or create a new one')
                        t=secrets.token_hex(24)
                    elif account and account_for(t)!=account:raise ValueError('Character is not owned by this account')
                    account=account or account_for(t)
                    for key,other in rooms.items():
                        occupied=set(other['players'])| (set(other['resume_slots']) if not other['safe'] else set())
                        if any(account_for(member)==account and (member!=t or key!=code) for member in occupied):
                            raise ValueError('Leave previous expedition before switching character or room')
                    # Unloaded active checkpoints still reserve their character roster after restart.
                    if profile(account):
                        members={entry['token'] for entry in character_list(account)}
                        for previous,payload in db.execute('SELECT code,data FROM expeditions'):
                            if previous in rooms:continue
                            record=json.loads(payload)
                            if not record.get('safe',True) and any(member in members and (member!=t or previous!=code) for member in record.get('resume_slots',{})):
                                raise ValueError('Resume previous active expedition before switching character or room')
                    exists=code in rooms or db.execute('SELECT 1 FROM expeditions WHERE code=?',(code,)).fetchone()
                    if mode in ('host','solo') and exists:raise ValueError('Room code already exists; choose a new code or resume')
                    if mode in ('join','resume') and not exists:raise ValueError('Room not found; create a new expedition')
                    r=rooms.get(code) or new_room(code)
                    if mode=='solo':r['party_limit']=1;r['solo_owner']=t
                    if t not in r['players']:
                        if len(r['players'])>=r['party_limit'] or (not r['safe'] and t not in r['resume_slots']):raise ValueError('Room full or wave active')
                        if r['party_limit']==1 and r.get('solo_owner') not in (None,t):raise ValueError('Solo expedition is reserved')
                        r['players'][t]=restore_player(r,t,new_player(q,t));persist(t,r['players'][t])
                        db.execute('INSERT OR IGNORE INTO character_accounts VALUES(?,?)',(t,account))
                    rooms[code]=r;r['browser_edition']=True
                    r['players'][t]['seen']=time.monotonic()
                    r['players'][t]['station']=None
                    if not r['leader']:r['leader']=t
                    checkpoint(code,r);db.commit()
                    result=dict(token=t,account=account)
                else:
                    r=rooms[code];p=r['players'][t];now=time.monotonic();p['seen']=now
                    if action in STANDALONE_ACTIONS:raise ValueError('Reserved for the standalone RPG')
                    if action=='enter_station' and q.get('station') not in BROWSER_STATIONS:raise ValueError('Station unavailable in browser edition')
                    if action=='start' and not in_hub(r):raise ValueError('Find the descent to advance')
                    if action=='return_sanctuary' and not in_hub(r):
                        if not expedition_info(r['floor'])['complete']:raise ValueError('Continue to the next floor')
                        action='descend'
                    if action=='descend':
                        descend_floor(r,p);checkpoint(code,r);db.commit()
                    elif action=='party_message':party_message(r,p,q,now)
                    elif action=='move':
                        move_player(r,p,q,now)
                    elif action in ('attack','spell','power','secondary_power','dodge',*POTION_HEAL,*TONIC_NAMES):
                        if action in POTION_HEAL or action in TONIC_NAMES:
                            consume_potion(p,action);persist(t,p)
                        elif action=='attack' and r['safe'] and p['hp']>0:
                            if now>=p['last']: p['event']+=1;p['last']=now+.5;p['attack_feedback']='Practice swing';p['animation']='attack';p.pop('animation_windup',None);p.pop('animation_duration',None)
                        elif not r['safe'] and p['hp']>0:
                            combat_action(action,p,r,now)
                            persist(t,p)
                    elif action=='enter_station':
                        enter_station(r,p,q.get('station'))
                    elif action=='exit_station':
                        p['station']=None
                    elif action=='interact':
                        interact_chest(r,t,p)
                    elif action in ('disarm_trap','throw_pebble'):
                        interact_trap(r,t,p,throw=action=='throw_pebble')
                    elif action=='swap_weapon':
                        swap_weapon(p,now,r['safe']);persist(t,p)
                    elif action=='toggle_favorite':
                        toggle_favorite(p,q.get('item'));persist(t,p)
                    elif action=='activate_favorite':
                        activate_favorite(p,q.get('item'),now,r['safe']);persist(t,p)
                    elif action=='select_spell':
                        slot=q.get('slot')
                        if slot not in ('1','2','3') or slot not in p['grimoire']: raise ValueError('Inscribe that grimoire slot first')
                        if p['strike']: raise ValueError('Wait for casting recovery')
                        chosen=p['grimoire'][slot]
                        p['runes']=list(chosen['runes']);p['spell_form']=chosen['form'];p['spell_modifier']=chosen['modifier'];p['spell_links']=normalize_links(p['runes'],chosen.get('links'));p['spell_name']=chosen.get('name','')
                        p['notice']='Grimoire slot '+slot+' equipped';persist(t,p)
                    elif action=='select_style':
                        choice=p['styles'].get(q.get('slot'))
                        if choice and choice['augmentation']!=p['augmentation']:
                            require_station(r,p,'train_style',q)
                        select_style(p,q.get('slot'),now,r['safe']);persist(t,p)
                    elif action=='switch_stance':
                        if p['hp']<=0 or p['strike'] or now<p['last']: raise ValueError('Wait for recovery')
                        stances=['Balanced','Aggressive','Defensive']
                        p['stance']=stances[(stances.index(p['stance'])+1)%3]
                        p['last']=now+.3;persist(t,p)
                    elif action=='leave':
                        if not r['safe']: raise ValueError('Sanctuary only')
                        refund_orders(r,p);persist(t,p);r['resume_slots'].pop(t,None);del r['players'][t]
                    elif action!='state':
                        if not r['safe']: raise ValueError('Sanctuary only')
                        require_station(r,p,action,q)
                        sanctuary(action,q,t,p,r)
                    if db.in_transaction or action in ('start','leave','potion','greater_potion','interact','disarm_trap','throw_pebble'):
                        checkpoint(code,r);db.commit()
                    result=copy.deepcopy(snapshot(r,t,p))
                    if p.get('station')=='blacksmith' and in_hub(r):
                        quote_state=[p['level'],p['gold'],len(p['items']),p['pack'],p['weapon'],p['backup_weapon'],p['resources'],p['mythic_materials']]
                        result['smith_key']=hashlib.sha256(json.dumps(quote_state,sort_keys=True).encode()).hexdigest()
                        if q.get('known_smith')!=result['smith_key']:result['smith']=smith_catalog(p)
                    result['stations']=[station for station in result['stations'] if station['id'] in BROWSER_STATIONS]
                    result.update(orders=[],equipment_orders=[],equipment_recipes={},recipes={})
                    for key in ('resources','profession_levels','mythic_materials','order_escrow','equipment_escrow','materials','profession','skill'):
                        result['me'].pop(key,None)
                    for other in result['others']:
                        other.pop('profession',None);other.pop('profession_levels',None)
                    result['gateways']=[gate for gate in result['gateways'] if gate['available'] or expedition_info(gate['floor'])['depth']==1]
                    if q.get('known_map')==result['map_key']:result.pop('map',None)
            self.reply(result)
        except (ValueError,KeyError,TypeError,OverflowError,AttributeError,sqlite3.Error) as e:
            with lock: db.rollback()
            self.reply({'error':str(e) or 'Invalid request'},400)
if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--host',default='127.0.0.1');args.add_argument('--port',type=int,default=8080);cfg=args.parse_args()
    threading.Thread(target=tick,daemon=True).start()
    print(f'Aetherfall: http://{cfg.host}:{cfg.port}',flush=True)
    ThreadingHTTPServer((cfg.host,cfg.port),Handler).serve_forever()
