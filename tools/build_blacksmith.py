"""Build the original sanctuary blacksmith pixel sprite."""
import json, random
from pathlib import Path
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parents[1]/'web/assets'
im=Image.new('RGBA',(40,56))
d=ImageDraw.Draw(im)
def poly(points,c): d.polygon(points,fill=c)
def rect(box,c): d.rectangle(box,fill=c)
# Broad, weathered smith, rolled sleeves, a braided beard and leather apron.
poly([(8,52),(8,38),(4,35),(4,23),(9,17),(13,16),(13,6),(17,2),(24,2),(28,7),(28,15),(34,18),(37,25),(35,36),(29,40),(32,53),(24,54),(20,48),(17,54)],'#211917')
rect((10,38,18,50),'#4b4441');rect((22,38,29,50),'#4b4441')
rect((8,50,18,54),'#29211d');rect((22,50,32,54),'#29211d')
poly([(10,18),(17,15),(24,15),(32,18),(34,27),(29,34),(28,46),(12,46),(10,34),(6,27)],'#a09a83')
poly([(10,20),(14,18),(16,22),(14,35),(7,35),(5,30),(6,25)],'#a86c48')
poly([(29,18),(34,21),(36,27),(34,36),(29,35),(27,25)],'#a86c48')
rect((7,25,10,31),'#d49664');rect((30,24,33,31),'#d49664')
poly([(15,16),(18,19),(23,19),(26,16),(29,43),(25,47),(13,46),(11,43)],'#593b28')
rect((14,25,26,29),'#7b5136');rect((14,37,26,38),'#3c2a22');rect((19,37,22,39),'#bb9156')
poly([(14,7),(17,4),(24,4),(27,8),(26,15),(23,19),(17,18),(14,13)],'#bf8560')
poly([(13,8),(14,5),(17,3),(24,3),(27,5),(28,9),(25,8),(24,5),(17,5),(15,9)],'#c5bdb0')
rect((16,9,18,9),'#342b28');rect((23,9,25,9),'#342b28');rect((20,10,21,12),'#e1a578')
poly([(15,12),(18,13),(20,12),(23,13),(26,12),(25,18),(22,23),(19,23),(16,18)],'#c5bdb0')
rect((19,16,22,17),'#ede2d2');rect((20,20,21,22),'#8a847a')
# Hammer resting at his side, dark handle and iron head.
rect((33,30,34,49),'#735237');rect((29,30,38,34),'#3b3c40');rect((30,30,37,31),'#91918c')
rect((31,35,35,37),'#a86c48')
# Add fine-grain fabric and leather texture at the native display resolution.
im=im.resize((80,112),Image.Resampling.NEAREST)
rng=random.Random(217)
pixels=im.load()
for y in range(6,108):
    for x in range(6,76):
        r,g,b,a=pixels[x,y]
        if a and rng.random()<.27:
            shade=rng.choice((-13,-8,7,12))
            pixels[x,y]=tuple(max(0,min(255,v+shade)) for v in (r,g,b))+(a,)
d=ImageDraw.Draw(im)
# Apron seam, brass studs, loose grey locks and forehead creases.
for y in range(57,89,4):
    d.line((26,y,26,y+1),fill='#a1794f')
    d.line((53,y,53,y+1),fill='#a1794f')
for x,y in ((29,38),(51,38),(30,69),(50,69)):
    d.rectangle((x,y,x+1,y+1),fill='#c9a66c')
d.line((31,15,36,13),fill='#e0d9c7')
d.line((47,13,51,16),fill='#e0d9c7')
d.line((35,16,45,16),fill='#996748')
d.line((33,22,36,23),fill='#86573c')
d.line((48,22,51,23),fill='#86573c')
for x in (34,38,42,46):
    d.line((x,31,x+1,36),fill='#9e9687')
d.line((38,43,41,43),fill='#ddd4c0')
d.line((60,61,73,61),fill='#bebcb1')
d.line((60,66,73,66),fill='#28292e')
im.save(root/'blacksmith.png')
manifest=root/'manifest.js'
data=json.loads(manifest.read_text().strip().removeprefix('window.AETHER_ASSETS=').removesuffix(';'))
data['BlacksmithNPC']=['blacksmith',0,0,80,112]
manifest.write_text('window.AETHER_ASSETS='+json.dumps(data,separators=(',',':'))+';\n')
