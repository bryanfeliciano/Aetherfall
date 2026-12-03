import json, math, random, time, threading, secrets, sqlite3, os, argparse, copy
from collections import deque, Counter
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from rules import *
ROOT=Path(__file__).parent
lock=threading.RLock()
rooms={}
rng=random.Random()
db=sqlite3.connect(os.environ.get('AETHER_DB',str(ROOT/'save.db')),check_same_thread=False)
db.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS bank(token TEXT PRIMARY KEY,gold INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS profiles(token TEXT PRIMARY KEY,data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS market(id TEXT PRIMARY KEY,seller TEXT NOT NULL,price INTEGER NOT NULL,item TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS archive(id INTEGER PRIMARY KEY,kind TEXT,data TEXT);
""")
db.commit()

def bank(t):
    row=db.execute('SELECT gold FROM bank WHERE token=?',(t,)).fetchone()
    return row[0] if row else 0
def save(t,g):
    db.execute('INSERT OR REPLACE INTO bank VALUES(?,?)',(t,g))
def profile(t):
    row=db.execute('SELECT data FROM profiles WHERE token=?',(t,)).fetchone()
    return json.loads(row[0]) if row else {}
def persist(t,p):
    fields=('cls','secondary','level','xp','items','weapon','armor','pack','profession','skill','runes','stance','technique','ancestry','generation','relic','gold','materials')
    db.execute('INSERT OR REPLACE INTO profiles VALUES(?,?)',(t,json.dumps({k:p[k] for k in fields})))
def walk(r,x,y):
    return math.isfinite(x) and math.isfinite(y) and 0<=x<len(r['map'][0]) and 0<=y<len(r['map']) and r['map'][int(y)][int(x)]=='.'
def clear(r,x,y):
    return all(walk(r,x+dx,y+dy) for dx,dy in [(-.16,-.16),(.16,-.16),(-.16,.16),(.16,.16)])
def sight(r,x,y,xx,yy):
    d=math.hypot(xx-x,yy-y)
    n=max(1,math.ceil(d*8))
    return all(walk(r,x+(xx-x)*i/n,y+(yy-y)*i/n) for i in range(n+1))
def active(r):
    return [p for p in r['players'].values() if time.monotonic()-p['seen']<25 and p['hp']>0]
def new_room():
    seed=rng.randrange(2**31)
    return dict(seed=seed,map=dungeon(seed),wave=0,safe=True,enemies=[],players={},status='Gather your party',wipe=False)
def new_player(q,t):
    cls=q.get('cls','Warrior')
    if cls not in CLASSES: raise ValueError('Unknown class')
    p=dict(cls=cls,secondary='',level=1,xp=0,items=[],weapon=item(cls),armor=item(cls,kind='Armor'),pack=0,
           profession='Smithing',skill=0,runes=['Flame'],stance='Balanced',technique='Slash',
           ancestry=rng.choice(ANCESTRIES),generation=1,relic=None,gold=8,materials=0)
    p.update(profile(t))
    hp,mana,_,_=CLASSES[p['cls']]
    p.update(name=str(q.get('name','Adventurer'))[:20],x=2.5,y=2.5,a=0,hp=hp,mana=mana,stamina=100,
             seen=time.monotonic(),move=time.monotonic(),last=0,guard=False,guard_at=0,ready=False,
             strike=None,animation='',notice='Welcome to the crypt',maxhp=hp,maxmana=mana)
    return p
def spawn(r):
    r['wave']+=1; r['safe']=False; r['wipe']=False
    party=active(r)
    cells=[(x+.5,y+.5) for y,row in enumerate(r['map']) for x,c in enumerate(row) if c=='.' and x+y>12]
    rng.shuffle(cells)
    count=min(22,2+r['wave']+2*(len(party)-1))
    r['enemies']=[]
    for i,(x,y) in enumerate(cells[:count]):
        kind='Warden' if r['wave']%3==0 and i==0 else ('Stalker' if i%3==1 else 'Skeleton')
        hp=22+r['wave']*6+(65 if kind=='Warden' else 0)
        r['enemies'].append(dict(id=i,x=x,y=y,a=0,hp=hp,maxhp=hp,kind=kind,windup=0,next=0,learn={},frame=0))
    # Eligible fallen adventurers can appear as spectral opponents.
    if r['wave']>1 and cells and len(r['enemies'])<23:
        for eid,data in db.execute("SELECT id,data FROM archive WHERE kind='Echo' ORDER BY id DESC LIMIT 30"):
            echo=json.loads(data)
            if not echo['recovered'] and echo['wave']<=r['wave']:
                x,y=cells[-1];hp=30+r['wave']*8
                r['enemies'].append(dict(id=count,x=x,y=y,a=0,hp=hp,maxhp=hp,kind='Echo',windup=0,next=0,learn={},echo=eid,frame=0))
                break
    r['status']='Survive the wave'
    for p in party: p['ready']=False
def distance_map(r, x,y):
    start=(int(x),int(y)); dist={start:0}; queue=deque([start])
    while queue:
        ax,ay=queue.popleft()
        for nx,ny in [(ax+1,ay),(ax-1,ay),(ax,ay+1),(ax,ay-1)]:
            if (nx,ny) not in dist and walk(r,nx+.5,ny+.5):
                dist[nx,ny]=dist[ax,ay]+1;queue.append((nx,ny))
    return dist
def award(t,p,r,e):
    p['gold']+=5+r['wave'];p['materials']+=1;p['xp']+=10;p['weapon']['ep']+=2
    if p['xp']>=p['level']*25:
        p['xp']-=p['level']*25;p['level']+=1;p['notice']='Level advanced!'
    if len(p['items'])<capacity(p):
        p['items'].append(item(p['cls'],rng.choice(['Iron','Steel','Silver']) if r['wave']>1 else 'Iron',kind=rng.choice([CLASSES[p['cls']][3], 'Armor'])))
    if p['relic'] and p['level']>=3 and p['weapon']['ep']>=10:
        p['relic']['awakened']=True
    persist(t,p)
def hit(r,t,p,now):
    strike=p['strike']
    if not strike or now<strike['at']: return
    p['strike']=None
    candidates=[]
    for e in r['enemies']:
        dx=e['x']-p['x'];dy=e['y']-p['y'];d=math.hypot(dx,dy)
        angle=(math.atan2(dy,dx)-strike['aim']+math.pi)%(2*math.pi)-math.pi
        if d<strike['range'] and abs(angle)<.48 and sight(r,p['x'],p['y'],e['x'],e['y']): candidates.append((d,e))
    if candidates:
        e=min(candidates,key=lambda pair:pair[0])[1]
        signature=strike['signature']; repeats=e['learn'].get(signature,0)
        damage=strike['damage']*(max(.45,1-repeats*.15) if e['kind']=='Warden' else 1)
        e['learn'][signature]=repeats+1;e['hp']-=damage
        p['notice']=f'{e["kind"]}: {int(damage)} damage'
        if e['hp']<=0:
            r['enemies'].remove(e);award(t,p,r,e)
            if e.get('echo') and len(p['items'])<capacity(p):
                row=db.execute("SELECT data FROM archive WHERE id=?",(e['echo'],)).fetchone()
                if row:
                    snap=json.loads(row[0])
                    if not snap['recovered']:
                        p['items'].append(dict(snap['weapon'],id=uuid.uuid4().hex,ep=0))
                        snap['recovered']=True
                        db.execute('UPDATE archive SET data=? WHERE id=?',(json.dumps(snap),e['echo']))
                        persist(t,p)
def death(t,p,r):
    snap=dict(name=p['name'],cls=p['cls'],weapon=p['weapon'],ancestry=p['ancestry'],wave=r['wave'],recovered=False)
    db.execute('INSERT INTO archive(kind,data) VALUES(?,?)',('Echo',json.dumps(snap)))
    p['gold']=0;p['items']=[]
    if p['relic'] is None:
        p['relic']=dict(item=p['weapon'],awakened=False)
    p['weapon']=item(p['cls'])
    p['generation']+=1;p['ancestry']=rng.choice(ANCESTRIES)+' / '+rng.choice(ANCESTRIES)
    p['level']=1;p['xp']=0;p['secondary']='';p['strike']=None
    persist(t,p)
def update(r,now,dt):
    party=active(r)
    for t,p in r['players'].items():
        if p['hp']>0:
            p['stamina']=min(100,p['stamina']+dt*14);p['mana']=min(p['maxmana'],p['mana']+dt*7)
            if not r['safe']: hit(r,t,p,now)
    if r['safe']: return
    if not party:
        r['safe']=True;r['wipe']=True;r['enemies']=[];r['status']='Expedition ended. Restore and begin again.'
        return
    if not r['enemies']:
        r['safe']=True;r['status']='Sanctuary secured'
        for p in party: p['hp']=min(p['maxhp'],p['hp']+25)
        return
    maps=r.setdefault('navigation',{})
    if len(maps)>32: maps.clear()
    for e in r['enemies']:
        p=min(party,key=lambda p:math.hypot(p['x']-e['x'],p['y']-e['y']))
        d=math.hypot(p['x']-e['x'],p['y']-e['y'])
        if e['windup'] and now>=e['windup']:
            e['windup']=0;e['next']=now+1.2
            if d<1.25 and sight(r,e['x'],e['y'],p['x'],p['y']):
                parry=p['guard'] and now-p['guard_at']<.65
                damage=max(2,(15 if e['kind']=='Warden' else 8)+r['wave']//2-MATERIALS[p['armor']['material']][0]*.35)
                if p['guard'] and p['stamina']>=8:
                    p['stamina']-=8;damage=0 if parry else damage*.25
                    if parry: p['notice']='Parry!'
                p['hp']=max(0,p['hp']-damage)
                if not p['hp']:
                    t=next(t for t,v in r['players'].items() if v is p);death(t,p,r)
                    party=active(r)
                    if not party: break
        elif not e['windup']:
            if d<1.05 and sight(r,e['x'],e['y'],p['x'],p['y']):
                if now>=e['next']: e['windup']=now+.65
            else:
                key=(int(p['x']),int(p['y']))
                if key not in maps: maps[key]=distance_map(r,*key)
                dm=maps[key];ex,ey=int(e['x']),int(e['y'])
                if sight(r,e['x'],e['y'],p['x'],p['y']): tx,ty=p['x'],p['y']
                else:
                    nx,ny=min([(ex,ey),(ex+1,ey),(ex-1,ey),(ex,ey+1),(ex,ey-1)],key=lambda xy:dm.get(xy,999))
                    tx,ty=nx+.5,ny+.5
                dx,dy=tx-e['x'],ty-e['y'];l=max(.01,math.hypot(dx,dy))
                e['a']=math.atan2(dy,dx);step=min(l,dt*(1.25 if e['kind']=='Stalker' else .9))
                nx,ny=e['x']+dx/l*step,e['y']+dy/l*step
                if clear(r,nx,e['y']): e['x']=nx
                if clear(r,e['x'],ny): e['y']=ny
    db.commit()
def tick():
    while True:
        time.sleep(.05)
        with lock:
            now=time.monotonic()
            for code,r in list(rooms.items()):
                update(r,now,.05)
                if r['safe']:
                    for t,p in list(r['players'].items()):
                        if now-p['seen']>120: persist(t,p);del r['players'][t]
                    if not r['players']: del rooms[code]
            db.commit()
def number(v):
    if not isinstance(v,(int,float)) or not math.isfinite(v): raise ValueError('Invalid movement')
    return v
def sanctuary(action,q,t,p,r):
    if action=='start':
        if p['hp']<=0: raise ValueError('Restore first')
        p['ready']=not p['ready']
        if all(v['ready'] for v in active(r)): spawn(r)
    elif action=='heal':
        if p['hp']>0 and p['gold']<5: raise ValueError('Need 5 gold')
        if p['hp']>0: p['gold']-=5
        p.update(hp=p['maxhp'],mana=p['maxmana'],stamina=100,x=2.5,y=2.5)
    elif action=='deposit': save(t,bank(t)+p['gold']);p['gold']=0
    elif action=='withdraw':
        if bank(t)<5: raise ValueError('Need 5 bank gold')
        save(t,bank(t)-5);p['gold']+=5
    elif action in ('sell','equip','list','publish'):
        i=next((i for i in p['items'] if i['id']==q.get('item')),None)
        if i is None: raise ValueError('Select an item')
        if action=='sell': p['gold']+=value(i);p['items'].remove(i)
        elif action=='equip':
            key='armor' if i['kind']=='Armor' else 'weapon'
            p['items'].remove(i);p['items'].append(p[key]);p[key]=i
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
    elif action=='profession':
        if q.get('value') not in PROFESSIONS: raise ValueError('Unknown profession')
        p['profession']=q['value']
    elif action=='spellbook':
        spell(q.get('runes'));p['runes']=q['runes']
    elif action=='stance':
        if q.get('value') not in ('Balanced','Aggressive','Defensive') or q.get('technique') not in ('Slash','Lunge','Flurry'): raise ValueError('Unknown technique')
        p['stance']=q['value'];p['technique']=q['technique']
    elif action=='multiclass':
        if p['level']<3 or p['secondary'] or q.get('value') not in CLASSES or q['value']==p['cls']: raise ValueError('Requires level 3 and a new class')
        p['secondary']=q['value']
    elif action=='craft':
        craft=q.get('value');cost={'Steel':3,'Silver':4,'Obsidian':6,'Enchant':3,'Potion':2,'Pack':4,'Bag':8,'Repair':1}.get(craft)
        if cost is None: raise ValueError('Unknown recipe')
        specialty='Smithing' if craft in MATERIALS or craft=='Repair' else 'Enchanting' if craft=='Enchant' else 'Alchemy' if craft=='Potion' else 'Tailoring'
        if p['profession']==specialty: cost=max(1,cost-1)
        if p['materials']<cost: raise ValueError('Insufficient materials')
        if craft in ('Pack','Bag') and p['pack']>= (1 if craft=='Pack' else 2): raise ValueError('Already upgraded')
        p['materials']-=cost;p['skill']+=1
        if craft in MATERIALS: p['weapon']['material']=craft;p['weapon']['durability']=MATERIALS[craft][1]
        elif craft=='Enchant': p['weapon']['enchant']='Ember'
        elif craft=='Potion': p['hp']=p['maxhp'];p['mana']=p['maxmana']
        elif craft in ('Pack','Bag'): p['pack']=1 if craft=='Pack' else 2
        else: p['weapon']['durability']=MATERIALS[p['weapon']['material']][1]
    elif action=='appearance':
        choices={'trim':['Bronze','Silver','Gold'],'palette':['Ash','Crimson','Azure'],'heraldry':['None','Sun','Raven'],'guard':['Cross','Ring','Wing'],'grip':['Leather','Cloth'],'finish':['Matte','Polished']}
        gear=p['armor'] if q.get('slot')=='armor' else p['weapon']
        for k,values in choices.items():
            if q.get(k) in values: gear[k]=q[k]
    elif action=='publish_spell':
        db.execute('INSERT INTO archive(kind,data) VALUES(?,?)',('Library',json.dumps(dict(name=p['name'],runes=p['runes'],stance=p['stance'],technique=p['technique']))))
    elif action=='recover':
        row=db.execute("SELECT data FROM archive WHERE id=? AND kind='Echo'",(q.get('id'),)).fetchone()
        if not row or len(p['items'])>=capacity(p): raise ValueError('Unavailable')
        snap=json.loads(row[0])
        if snap['recovered'] or r['wave']<snap['wave']: raise ValueError('Echo unavailable at this depth')
        copy=dict(snap['weapon'],id=uuid.uuid4().hex,ep=0);p['items'].append(copy)
        snap['recovered']=True;db.execute('UPDATE archive SET data=? WHERE id=?',(json.dumps(snap),q['id']))
    elif action=='reforge':
        if not p['relic'] or not p['relic']['awakened'] or p['materials']<5: raise ValueError('Awaken relic and collect five materials')
        p['materials']-=5
        # Keep the ancestral identity reserved in the relic slot, while transferring
        # its accumulated EP into the current weapon exactly once.
        ancestral=p['relic']['item']
        ancestral['kind']=CLASSES[p['cls']][3]
        p['weapon']['ep']+=ancestral['ep']
        ancestral['ep']=0
        p['weapon']['material']=ancestral['material']
        p['relic']['awakened']=False
    else: raise ValueError('Unknown sanctuary action')
    persist(t,p)
def snapshot(r,t,p):
    return dict(map=r['map'],seed=r['seed'],wave=r['wave'],safe=r['safe'],status=r['status'],enemies=r['enemies'],me=p,
                others=[{k:v[k] for k in ('x','y','a','name','hp','cls','weapon','armor','ready')} for k,v in r['players'].items() if k!=t and time.monotonic()-v['seen']<25],
                bank=bank(t),capacity=capacity(p),
                market=[dict(id=i,price=price,item=json.loads(data)) for i,price,data in db.execute('SELECT id,price,item FROM market LIMIT 100')] if r['safe'] else [],
                archive=[dict(id=i,kind=kind,data=json.loads(data)) for i,kind,data in db.execute('SELECT id,kind,data FROM archive ORDER BY id DESC LIMIT 30')] if r['safe'] else [])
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
                if action=='join':
                    if not isinstance(t,str) or not profile(t): t=secrets.token_hex(24)
                    if any(t in other['players'] for key,other in rooms.items() if key!=code): raise ValueError('Leave previous room or wait for timeout')
                    if code not in rooms: rooms[code]=new_room()
                    r=rooms[code]
                    if t not in r['players']:
                        if len(r['players'])>=4 or not r['safe']: raise ValueError('Room full or wave active')
                        r['players'][t]=new_player(q,t);persist(t,r['players'][t]);db.commit()
                    result=dict(token=t)
                else:
                    r=rooms[code];p=r['players'][t];now=time.monotonic();p['seen']=now
                    if action=='move':
                        dt=min(.15,max(0,now-p['move']));p['move']=now
                        p['a']=number(q['a'])%(2*math.pi)
                        guard=bool(q.get('guard'))
                        if guard and not p['guard']: p['guard_at']=now
                        p['guard']=guard
                        dx=max(-1,min(1,number(q['dx'])));dy=max(-1,min(1,number(q['dy'])));norm=max(1,math.hypot(dx,dy))
                        if p['hp']>0:
                            speed=1.7 if guard else 3
                            nx=p['x']+dx/norm*dt*speed;ny=p['y']+dy/norm*dt*speed
                            if clear(r,nx,p['y']): p['x']=nx
                            if clear(r,p['x'],ny): p['y']=ny
                    elif action in ('attack','spell'):
                        if not r['safe'] and p['hp']>0 and not p['strike'] and now-p['last']>.65:
                            is_spell=action=='spell'
                            damage,cost=spell(p['runes']) if is_spell else (CLASSES[p['cls']][2]+MATERIALS[p['weapon']['material']][0]+p['weapon']['ep']//8,12)
                            if not is_spell:
                                if p['weapon']['durability']<=0: damage*=.5
                                if p['stance']=='Aggressive': damage*=1.25;cost+=4
                                if p['stance']=='Defensive': damage*=.8;cost-=3
                                if p['technique']=='Flurry': damage*=1.2;cost+=5
                                if p['weapon']['enchant']=='Ember': damage+=5
                            if p['secondary']: damage+=3
                            if is_spell and p['cls'] in ('Wizard','Sorcerer','Warlock','Cleric','Druid','Necromancer','Summoner'): cost=max(5,cost-3)
                            key='mana' if is_spell else 'stamina'
                            if p[key]>=cost:
                                p[key]-=cost;p['last']=now
                                if not is_spell:p['weapon']['durability']=max(0,p['weapon']['durability']-1);persist(t,p);db.commit()
                                p['strike']=dict(at=now+.19,aim=p['a'],damage=damage,range=7 if is_spell or p['cls']=='Ranger' else 2.5 if p['technique']=='Lunge' else 1.8,signature=':'.join(p['runes']) if is_spell else p['technique'])
                    elif action=='leave':
                        if not r['safe']: raise ValueError('Sanctuary only')
                        persist(t,p);db.commit();del r['players'][t]
                    elif action!='state':
                        if not r['safe']: raise ValueError('Sanctuary only')
                        sanctuary(action,q,t,p,r);db.commit()
                    result=copy.deepcopy(snapshot(r,t,p))
            self.reply(result)
        except (ValueError,KeyError,TypeError,OverflowError,AttributeError,sqlite3.Error) as e:
            with lock: db.rollback()
            self.reply({'error':str(e) or 'Invalid request'},400)
if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--host',default='127.0.0.1');args.add_argument('--port',type=int,default=8080);cfg=args.parse_args()
    threading.Thread(target=tick,daemon=True).start()
    print(f'Aetherfall: http://{cfg.host}:{cfg.port}',flush=True)
    ThreadingHTTPServer((cfg.host,cfg.port),Handler).serve_forever()
