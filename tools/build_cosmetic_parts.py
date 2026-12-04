"""Generate original pixel-art blade, hilt, armor modules and sanctuary sky."""
from pathlib import Path
import math,random,json
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parents[1]/'web'/'assets'
sheet=Image.new('RGBA',(512,384));entries={}
def put(name,im,xy):
 # Grain and highlights add the worn metallic texture of the existing sprite kit.
 rng=random.Random(name);pixels=im.load();w,h=im.size
 for yy in range(h):
  for xx in range(w):
   r,g,b,a=pixels[xx,yy]
   if not a:continue
   neutral=max(r,g,b)-min(r,g,b)<45
   if neutral and max(r,g,b)>45:
    grain=rng.randint(-13,13)
    shade=.66+.20*math.sin(math.pi*(xx+.5)/w)+.16*(1-yy/h)
    edge=xx==0 or yy==0 or xx==w-1 or yy==h-1 or any(not pixels[nx,ny][3] for nx,ny in ((max(0,xx-1),yy),(min(w-1,xx+1),yy),(xx,max(0,yy-1)),(xx,min(h-1,yy+1))))
    shift=14 if edge else 0
    pixels[xx,yy]=tuple(max(0,min(255,int(v*shade+grain+shift))) for v in (r,g,b))+(a,)
 x,y=xy;sheet.alpha_composite(im,(x,y));entries[name]=['cosmetic_parts',x,y,*im.size]
def blade(name,points,index,fuller=False):
 im=Image.new('RGBA',(40,128));d=ImageDraw.Draw(im)
 d.polygon(points,fill='#89929b',outline='#d5d9d9')
 # Metallic facets and a narrow ridge inside the silhouette.
 mask=im.getchannel('A');facets=Image.new('RGBA',im.size);f=ImageDraw.Draw(facets)
 f.polygon([(20,0),(20,127),(2,127),(2,0)],fill='#c1c8cb')
 f.line((20,7,20,126),fill='#edf0ec',width=1)
 if fuller:f.line((17,20,17,119),fill='#525d65',width=2)
 facets.putalpha(Image.composite(facets.getchannel('A'),Image.new('L',im.size),mask))
 im.alpha_composite(facets);put('Blade'+name,im,(index*48,0))
blade('Broad',[(20,1),(32,22),(33,115),(27,127),(13,127),(7,115),(8,22)],0,True)
blade('Tapered',[(20,0),(30,90),(29,121),(24,127),(16,127),(11,121),(10,90)],1)
blade('Flamberge',[(20,1),(27,16),(24,30),(29,44),(25,58),(30,72),(25,86),(29,100),(27,127),(13,127),(11,100),(15,86),(10,72),(15,58),(11,44),(16,30),(13,16)],2)
blade('Curved',[(31,0),(35,21),(34,43),(29,66),(22,90),(25,127),(14,127),(10,90),(15,61),(22,31)],3)
def module(name,index,fn):
 im=Image.new('RGBA',(32,32));fn(ImageDraw.Draw(im));put(name,im,((index%16)*32,128+(index//16)*32))
steel='#aab3b9';light='#e0e3df';dark='#4b535a';gold='#cda75e'
def pommel(d,kind):
 if kind=='Wheel':d.ellipse((5,5,27,27),fill=dark,outline=light,width=2);d.ellipse((10,10,22,22),fill=steel,outline=dark,width=2)
 elif kind=='Faceted':d.polygon([(16,3),(26,9),(28,20),(16,29),(4,20),(6,9)],fill=steel,outline=light);d.polygon([(16,3),(16,29),(4,20),(6,9)],fill=dark)
 else:d.polygon([(10,5),(22,5),(25,11),(21,27),(11,27),(7,11)],fill=steel,outline=light);d.line((16,6,16,25),fill=dark,width=2)
for i,name in enumerate(('Wheel','Faceted','Stopper')):module('Pommel'+name,i,lambda d,n=name:pommel(d,n))
def breast(d,kind):
 d.polygon([(4,4),(13,2),(19,2),(28,4),(30,16),(24,29),(8,29),(2,16)],fill=dark,outline=light)
 d.polygon([(6,5),(16,3),(26,5),(27,15),(22,26),(10,26),(5,15)],fill=steel)
 if kind=='Fluted':
  for x in (10,14,18,22):d.line((x,7,16+(x-16)//2,26),fill=light,width=1)
 elif kind=='Brigandine':
  d.rectangle((7,6,25,24),fill='#55414b')
  for y in (9,15,21):
   for x in (9,15,21):d.point((x,y),fill=gold)
 else:
  for y in (9,16,23):d.line((7,y,25,y),fill=dark,width=2);d.line((8,y-1,24,y-1),fill=light)
for i,name in enumerate(('Fluted','Brigandine','Ribbed'),3):module('Breast'+name,i,lambda d,n=name:breast(d,n))
def shoulders(d,kind):
 for x,mirror in ((0,False),(19,True)):
  pts=[(x,7),(x+5,3),(x+12,5),(x+13,17),(x+4,23),(x,19)]
  if kind=='Winged':pts=[(x,2),(x+5,9),(x+12,5),(x+13,17),(x+4,24),(x,19)]
  if kind=='Rounded':d.ellipse((x,4,x+13,23),fill=steel,outline=dark,width=2)
  else:d.polygon(pts,fill=steel,outline=dark)
  d.line((x+2,9,x+10,7),fill=light,width=2)
  if kind=='Fluted':d.line((x+3,13,x+10,11),fill=dark,width=1);d.line((x+3,17,x+10,15),fill=dark,width=1)
for i,name in enumerate(('Rounded','Fluted','Winged'),6):module('Shoulder'+name,i,lambda d,n=name:shoulders(d,n))
def helmet(d,kind):
 pts=[(5,8),(10,3),(22,3),(27,8),(27,27),(21,30),(11,30),(5,27)] if kind=='Great Helm' else [(5,10),(10,3),(22,3),(27,10),(25,29),(19,29),(19,17),(13,17),(13,29),(7,29)]
 d.polygon(pts,fill=steel,outline=dark,width=1);d.line((7,9,10,5,22,5,25,9),fill=light,width=2)
 d.rectangle((8,13,24,16),fill='#17161a');d.line((16,5,16,12),fill=light)
for i,name in enumerate(('Great Helm','Barbute'),9):module('Helmet'+name.replace(' ',''),i,lambda d,n=name:helmet(d,n))
def face(d,kind):
 if kind=='Visor':d.polygon([(4,9),(28,9),(25,24),(16,28),(7,24)],fill=steel,outline=dark);d.rectangle((6,12,26,15),fill='#131216')
 elif kind=='Slit':d.rectangle((5,8,27,24),fill=steel,outline=dark);d.rectangle((7,13,25,15),fill='#131216')
 else:
  d.rectangle((5,8,27,24),fill=steel,outline=dark)
  for x in range(8,26,4):d.line((x,12,x,23),fill='#17161a',width=2)
for i,name in enumerate(('Visor','Slit','Grille'),11):module('Face'+name,i,lambda d,n=name:face(d,n))
sheet.save(out/'cosmetic_parts.png',optimize=True)
# Seamless azimuthal night panorama with a soft violet galactic band and stars.
w,h=1536,256;sky=Image.new('RGB',(w,h));pix=sky.load();rng=random.Random(20261204)
for y in range(h):
 for x in range(w):
  a=math.tau*x/w
  band=math.exp(-((y-(93+36*math.sin(a*2+.7)))/40)**2)
  clouds=band*(.45+.25*math.sin(a*9+y*.045)+.2*math.cos(a*17-y*.08))
  v=y/h
  pix[x,y]=(int(9+9*v+20*clouds),int(12+10*v+13*clouds),int(28+15*v+36*clouds))
d=ImageDraw.Draw(sky)
for _ in range(680):
 x,y=rng.randrange(w),rng.randrange(h);v=rng.randint(95,235)
 d.point((x,y),fill=(v,v,min(255,v+18)))
 if rng.random()<.035:
  d.line((x-1,y,x+1,y),fill=(v,v,min(255,v+15)));d.line((x,y-1,x,y+1),fill=(v,v,min(255,v+15)))
sky.save(out/'sanctuary_sky.png',optimize=True)
entries['SanctuarySky']=['sanctuary_sky',0,0,w,h]
manifest=out/'manifest.js';data=json.loads(manifest.read_text().split('=',1)[1].rstrip(';\n'));data.update(entries);data.pop('CathedralArch',None)
manifest.write_text('window.AETHER_ASSETS='+json.dumps(data,separators=(',',':'))+';\n')
