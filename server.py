import json, math, random, time, threading, secrets, sqlite3
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).parent
MAP=['###############','#.............#','#..##.....##..#','#.............#','#.....###.....#','#.............#','#..##.....##..#','#.............#','###############']
lock=threading.RLock(); rooms={}; rng=random.Random()
db=sqlite3.connect(ROOT/'save.db',check_same_thread=False); db.execute('create table if not exists bank (token text primary key, gold integer)'); db.commit()
def walk(x,y): return 0<=int(y)<len(MAP) and 0<=int(x)<len(MAP[0]) and MAP[int(y)][int(x)]!='#'
def bank(t):
 r=db.execute('select gold from bank where token=?',(t,)).fetchone(); return r[0] if r else 0
def save(t,g):
 db.execute('insert or replace into bank values (?,?)',(t,g)); db.commit()
def spawn(r):
 r['wave']+=1; r['safe']=False; r['enemies']=[]
 for i in range(min(24,2+r['wave']*len(r['players']))):
  x,y=rng.choice([(12.5,1.5),(12.5,7.5),(7.5,1.5),(7.5,7.5)])
  r['enemies'].append(dict(id=i,x=x+rng.random()*.3,y=y,hp=35+r['wave']*7,maxhp=35+r['wave']*7))
def tick():
 while True:
  time.sleep(.05)
  with lock:
   for r in rooms.values():
    if r['safe']: continue
    alive=[p for p in r['players'].values() if p['hp']>0 and time.time()-p['seen']<15]
    for p in alive: p['stamina']=min(100,p['stamina']+.6); p['mana']=min(100,p['mana']+.25)
    for e in r['enemies']:
     if not alive: break
     p=min(alive,key=lambda p:math.hypot(p['x']-e['x'],p['y']-e['y'])); dx=p['x']-e['x'];dy=p['y']-e['y'];d=math.hypot(dx,dy)
     if d>.7:
      nx=e['x']+dx/d*.045;ny=e['y']+dy/d*.045
      if walk(nx,e['y']):e['x']=nx
      if walk(e['x'],ny):e['y']=ny
     elif rng.random()<.035:p['hp']=max(0,p['hp']-(2 if p['guard'] else 8))
    if not r['enemies']:r['safe']=True
threading.Thread(target=tick,daemon=True).start()
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'web'),**kw)
 def reply(self,obj,status=200):
  b=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0')); assert 0<n<8192
   q=json.loads(self.rfile.read(n)); action=q['action']; code=str(q.get('room','')).upper()[:12];t=q.get('token','')
   with lock:
    if action=='join':
     if not code or not code.isalnum():raise ValueError('Use letters or numbers for room')
     if len(t)!=32 or any(c not in '0123456789abcdef' for c in t):t=secrets.token_hex(16)
     r=rooms.setdefault(code,dict(wave=0,safe=True,enemies=[],players={}))
     if t not in r['players']:
      if len(r['players'])>=4 or not r['safe']:raise ValueError('Room full or wave active')
      r['players'][t]=dict(name=str(q.get('name','Adventurer'))[:20],x=2.5,y=4.5,a=0,hp=100,mana=100,stamina=100,gold=0,items=[],guard=False,seen=time.time(),last=0,move=time.time(),cls=q.get('cls','Warrior'))
     self.reply(dict(token=t));return
    r=rooms[code];p=r['players'][t];now=time.time();p['seen']=now
    if action=='move':
     dt=min(.15,max(0,now-p['move']));p['move']=now;p['a']=float(q['a'])%(2*math.pi);p['guard']=bool(q.get('guard'))
     dx=max(-1,min(1,float(q['dx'])));dy=max(-1,min(1,float(q['dy'])));norm=max(1,math.hypot(dx,dy));nx=p['x']+dx/norm*dt*3;ny=p['y']+dy/norm*dt*3
     if p['hp']>0:
      if walk(nx,p['y']):p['x']=nx
      if walk(p['x'],ny):p['y']=ny
    elif action in ('attack','spell') and p['hp']>0 and not r['safe'] and now-p['last']>.45:
     key='mana' if action=='spell' else 'stamina';cost=15 if action=='spell' else 10
     if p[key]>=cost:
      p[key]-=cost;p['last']=now
      candidates=[]
      for e in r['enemies']:
       dx=e['x']-p['x'];dy=e['y']-p['y'];d=math.hypot(dx,dy);ang=(math.atan2(dy,dx)-p['a']+math.pi)%(2*math.pi)-math.pi
       if d<(7 if action=='spell' else 1.8) and abs(ang)<.35 and all(walk(p['x']+dx*i/20,p['y']+dy*i/20) for i in range(1,20)):candidates.append((d,e))
      if candidates:
       e=min(candidates,key=lambda x:x[0])[1];e['hp']-=30 if action=='spell' else 25
       if e['hp']<=0:
        r['enemies'].remove(e);p['gold']+=5+r['wave'];
        if len(p['items'])<12 and rng.random()<.5:p['items'].append(rng.choice({'Warrior':['Steel blade','Shield'],'Wizard':['Arcane staff','Rune page'],'Monk':['Gauntlets','Technique scroll']}.get(p['cls'],['Iron ore','Potion'])))
    elif r['safe']:
     if action=='start' and any(v['hp']>0 for v in r['players'].values()):spawn(r)
     elif action=='heal' and p['gold']>=5:p['gold']-=5;p['hp']=100;p['mana']=100;p['stamina']=100
     elif action=='sell' and p['items']:p['items'].pop();p['gold']+=4
     elif action=='deposit':save(t,bank(t)+p['gold']);p['gold']=0
     elif action=='withdraw' and bank(t)>=5:save(t,bank(t)-5);p['gold']+=5
     elif action=='reset' and all(v['hp']<=0 for v in r['players'].values()):pass
    if not any(v['hp']>0 for v in r['players'].values()):r['safe']=True
    self.reply(dict(map=MAP,wave=r['wave'],safe=r['safe'],enemies=r['enemies'],me=p,others=[{k:v[k] for k in ('x','y','name','hp')} for k,v in r['players'].items() if k!=t],bank=bank(t)))
  except (ValueError,KeyError,AssertionError,TypeError) as e:self.reply({'error':str(e) or 'Invalid request'},400)
if __name__=='__main__':
 print('Aetherfall: http://localhost:8080',flush=True);ThreadingHTTPServer(('0.0.0.0',8080),Handler).serve_forever()
