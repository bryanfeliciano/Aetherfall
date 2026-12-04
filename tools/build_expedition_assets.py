"""Original low-resolution dungeon descent sprites."""
from pathlib import Path
import json,random
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parents[1]/'web'/'assets'
sheet=Image.new('RGBA',(192,112))
for index,opened in enumerate((False,True)):
    im=Image.new('RGBA',(96,112));d=ImageDraw.Draw(im)
    outer=[(8,100),(8,30),(20,16),(34,7),(48,1),(62,7),(76,16),(88,30),(88,100)]
    inner=[(22,92),(22,36),(31,23),(48,10),(65,23),(74,36),(74,92)]
    d.polygon(outer,fill='#453e42',outline='#221e26');d.polygon(inner,fill='#10101a' if opened else '#24232c')
    rng=random.Random(91)
    for y in range(100):
        for x in range(96):
            r,g,b,a=im.getpixel((x,y))
            if a and (r,g,b)==(69,62,66):
                v=rng.randint(-10,12);im.putpixel((x,y),(max(0,r+v),max(0,g+v),max(0,b+v),255))
    for y in (32,47,62,77,92):
        d.line((9,y,21,y),fill='#918073');d.line((75,y,87,y),fill='#918073')
    if opened:
        for n in range(6):
            y=49+n*8;left=34-n*2;right=62+n*2
            d.polygon([(left,y),(right,y),(right+2,y+7),(left-2,y+7)],fill=('#393a43' if n%2 else '#55535a'))
            d.line((left,y,right,y),fill='#b5a995')
        d.line((22,36,22,86),fill='#839eae',width=2);d.line((74,36,74,86),fill='#839eae',width=2)
    else:
        for y in range(39,92,9):d.line((24,y,72,y),fill='#80726c',width=2)
        for x in range(27,73,11):d.line((x,38,x,90),fill='#504b51',width=3)
        d.rectangle((42,65,53,79),fill='#ad8350',outline='#4c3428')
    d.rectangle((4,98,92,104),fill='#5a5356',outline='#25232a')
    d.rectangle((1,105,94,109),fill='#40393e')
    sheet.alpha_composite(im,(index*96,0))
sheet.save(out/'descent.png',optimize=True)
manifest=out/'manifest.js';data=json.loads(manifest.read_text().split('=',1)[1].rstrip(';\n'))
data.update({'DescentSealed':['descent',0,0,96,112],'DescentOpen':['descent',96,0,96,112]})
manifest.write_text('window.AETHER_ASSETS='+json.dumps(data,separators=(',',':'))+';\n')
