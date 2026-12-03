"""Bounded, deterministic fantasy encounters and regional enemy traits."""
import math

BOSSES=('Manticore','Hydra','Lich','Dragon')
ELEMENTS=('Flame','Frost','Storm','Venom','Radiance','Void')
BOSS_FLOORS={3:'Manticore',5:'Hydra',7:'Lich',9:'Dragon'}
BOSS_LOOT={
    'Manticore':('ManticoreClaw','ManticoreFang','ManticoreStinger'),
    'Hydra':('HydraScale','HydraFang','HydraClaw','HydraEssence'),
    'Lich':('LichGrimoire','PhylacteryShard','AncientScroll'),
    'Dragon':('DragonFang','DragonClaw','DragonHorn','DragonBone','DragonEssence'),
}

def boss_for(floor):
    if floor<3:return None
    return BOSS_FLOORS.get(3+(floor-3)%8)

def dragon_element(floor):
    return ELEMENTS[max(0,(floor-9)//8)%len(ELEMENTS)]

DRAGON_THEMES={'Flame':'Crypt of Embers','Frost':'Glacial Catacombs','Storm':'Veiled Archive','Venom':'Serpent Cistern','Radiance':'Silver Ossuary','Void':'Obsidian Halls'}
DRAGON_HINTS={'Flame':'Scorched stone and amber embers','Frost':'Rime and pale crystals','Storm':'Violet charged crystals','Venom':'Emerald deposits and mist','Radiance':'White-gold glyphs','Void':'Purple anomalies and dark crystals'}

def encounter_label(floor):
    boss=boss_for(floor)
    return (dragon_element(floor)+' Dragon' if boss=='Dragon' else boss) or ''

def enemy_record(kind,id,x,y,hp,**extra):
    return dict(id=id,kind=kind,x=x,y=y,a=0,hp=hp,maxhp=hp,windup=0,next=0,learn={},frame=0,**extra)

def next_id(enemies):
    return max((e['id'] for e in enemies),default=-1)+1

def boss_parts(kind,x,y,identifier,wave,party_size,floor,walkable):
    hp=110+wave*10+35*max(0,party_size-1)
    boss=enemy_record(kind,identifier,x,y,hp,boss=True,attack_index=0,element=dragon_element(floor) if kind=='Dragon' else '')
    parts=[boss]
    if kind=='Hydra':
        # The five separately aimable magical heads occupy open neighboring cells.
        offsets=[(-1,-1),(0,-1),(1,-1),(-1,0),(1,0)]
        for index,(dx,dy) in enumerate(offsets):
            xx,yy=x+dx,y+dy
            if not walkable(xx,yy):continue
            parts.append(enemy_record('Hydra Head',identifier+index+1,xx,yy,22+wave*3,parent=identifier,head=index,attack_index=index))
    elif kind=='Lich':
        for dx,dy in ((-2,0),(2,0),(0,-2),(0,2),(-1,-1)):
            if walkable(x+dx,y+dy):
                parts.append(enemy_record('Phylactery',identifier+1,x+dx,y+dy,55+wave*5,parent=identifier))
                break
    return parts

def protected(enemies,e):
    part={'Hydra':'Hydra Head','Lich':'Phylactery'}.get(e['kind'])
    return bool(part and any(other['kind']==part and other.get('parent')==e['id'] for other in enemies))

def damage_factor(e,strike):
    kind=e['kind']
    repeats=e['learn'].get(strike['signature'],0)
    if kind in ('Warden','Silent Archivist') and (kind=='Warden' or strike.get('is_spell')):
        return max(.45,1-repeats*.15)
    if kind=='Rimebound Guardian':
        return min(1,.52+.16*len(e.get('rune_effects',[]))) if strike.get('is_spell') else .72
    if kind in ('Jade Serpent','Drowned Custodian') and not e['windup'] and e.get('animation')!='strike':
        return .6
    if kind=='Dragon' and strike.get('element')==e.get('element'):return .55
    return 1

def attack_profile(e):
    """Attack name, reach, windup, base damage, recovery and fictional effect."""
    kind=e['kind'];index=e.get('attack_index',0)
    if kind=='Manticore':
        return (
            ('Flyby',4.8,.95,17,1.5,'frost'),
            ('Stinger',3.0,.7,18,1.1,'venom'),
            ('BiteGrab',1.9,.8,22,1.4,'grab'),
            ('ClawStrike',2.2,.5,16,.9,''),
        )[index%4]
    if kind=='Hydra Head':return ('Breath',4.6,.65+(index%5)*.10,12,1.55+(e.get('head',0)%3)*.27,'venom')
    if kind=='Hydra':return ('BodySlam',2.1,1.0,22,1.5,'')
    if kind=='Lich':
        return (('Flame',6,.85,18,1.5,'flame'),('Frost',6,.85,14,1.5,'frost'),('Summon',6,1.1,0,2.0,''),('Storm',6,.75,19,1.4,'storm'))[index%4]
    if kind=='Dragon':
        element=e.get('element','Flame')
        return ('Breath',6.0,1.2,24,1.8,element.lower()) if index%2==0 else ('ClawStrike',2.7,.65,19,1.25,'')
    return None

def aimed(e,p,reach,width=.75):
    dx,dy=p['x']-e['x'],p['y']-e['y']
    delta=(math.atan2(dy,dx)-e['a']+math.pi)%(2*math.pi)-math.pi
    return math.hypot(dx,dy)<reach and abs(delta)<width
