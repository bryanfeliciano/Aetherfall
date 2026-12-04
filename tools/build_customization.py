"""Build small original transparent pixel-art equipment overlays."""
from pathlib import Path
import json
from PIL import Image, ImageDraw

out=Path(__file__).resolve().parents[1]/'web'/'assets'
sheet=Image.new('RGBA',(256,64))
entries={}
def cell(name,index,draw,size=(32,32)):
    im=Image.new('RGBA',size)
    draw(ImageDraw.Draw(im))
    x=(index%8)*32;y=(index//8)*32
    sheet.alpha_composite(im,(x,y));entries[name]=['customization',x,y,*size]
gold='#d5b76c';shadow='#755333';silver='#b8bec5'
def crescent(d):
    d.ellipse((5,3,26,26),fill=gold);d.ellipse((12,1,30,21),fill=(0,0,0,0))
def wolf(d):
    d.polygon([(5,5),(12,9),(16,5),(20,9),(27,5),(25,20),(16,28),(7,20)],fill=gold)
    d.polygon([(10,14),(14,16),(10,18)],fill=shadow);d.polygon([(22,14),(18,16),(22,18)],fill=shadow)
    d.rectangle((14,22,18,24),fill=shadow)
def tower(d):
    d.rectangle((8,8,24,27),fill=gold)
    for x in (7,14,21):d.rectangle((x,3,x+4,9),fill=gold)
    d.rectangle((14,18,18,27),fill=shadow)
def flame(d):
    d.polygon([(16,2),(24,13),(27,21),(22,28),(9,28),(4,21),(7,14),(12,19)],fill=gold)
    d.polygon([(17,13),(21,22),(17,26),(12,24)],fill=shadow)
def ring(d):
    d.ellipse((3,7,29,24),outline=shadow,width=3);d.ellipse((4,7,28,22),outline=silver,width=2)
    d.rectangle((13,13,19,17),fill=silver)
def wing(d):
    d.polygon([(1,7),(8,12),(16,14),(24,12),(31,7),(28,18),(16,20),(4,18)],fill=shadow)
    d.line([(1,7),(8,12),(16,14),(24,12),(31,7)],fill=silver,width=2)
def hood(d):
    d.polygon([(5,9),(11,3),(21,3),(27,9),(29,27),(22,30),(10,30),(3,27)],fill='#302a37')
    d.polygon([(5,9),(11,3),(16,3),(9,13),(8,27),(3,27)],fill='#615567')
    d.polygon([(21,3),(27,9),(29,27),(22,30),(24,16)],fill='#251f2b')
    d.polygon([(9,11),(16,7),(23,11),(23,25),(9,25)],fill='#111016')
    d.line([(5,9),(11,3),(21,3),(27,9)],fill='#796b82',width=2)
    d.line([(8,17),(6,25),(11,28)],fill='#463c50',width=1)
    d.line([(24,17),(26,25),(22,28)],fill='#4a4053',width=1)
def mantle(d):
    d.polygon([(3,3),(12,5),(16,12),(20,5),(29,3),(31,15),(25,22),(20,18),(16,13),(12,18),(7,22),(1,15)],fill='#4d3b47')
    d.polygon([(3,3),(12,5),(13,12),(7,19),(1,15)],fill='#66505e')
    d.polygon([(20,5),(29,3),(31,15),(25,22),(21,13)],fill='#382b36')
    d.line([(3,3),(12,5),(16,12),(20,5),(29,3)],fill='#a28b8c',width=2)
    for x,y in ((5,9),(9,10),(24,9),(27,8)):d.line([(x,y),(x-2 if x<16 else x+2,y+8)],fill='#8b6d7b')
    d.rectangle((14,12,17,16),fill=gold)
for i,(name,draw) in enumerate([('Crescent',crescent),('Wolf',wolf),('Tower',tower),('Flame',flame),('RingGuard',ring),('WingGuard',wing),('Hood',hood),('Mantle',mantle)]):cell('Custom'+name,i,draw)
sheet.save(out/'customization.png',optimize=True)
manifest=out/'manifest.js';data=json.loads(manifest.read_text().split('=',1)[1].rstrip(';\n'));data.update(entries)
manifest.write_text('window.AETHER_ASSETS='+json.dumps(data,separators=(',',':'))+';\n')
