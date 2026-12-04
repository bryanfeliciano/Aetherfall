"""After build_skeleton_rig.py, bake posed geometry into the runtime atlas."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
assets=Path('web/assets')
colors,poses=json.loads(Path('/tmp/aether-skeleton-poses.json').read_text())
w,h=216,200
atlas=Image.new('RGBA',(w*8,h*len(poses)))
path=assets/'manifest.js'
manifest=json.loads(path.read_text().strip().removeprefix('window.AETHER_ASSETS=').removesuffix(';'))
for row,(pose,faces) in enumerate(poses.items()):
    polygons=[np.array(p) for p,_ in faces]
    centers=np.array([p.mean(axis=0) for p in polygons])
    normal=np.array([np.cross(p[1]-p[0],p[2]-p[0]) for p in polygons])
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1))[:,None]
    for direction in range(8):
        angle=direction*math.pi/4
        cam=np.array([math.sin(angle),-math.cos(angle),.025])
        right=np.array([math.cos(angle),math.sin(angle),0])
        up=np.cross(cam,right)
        projection=np.stack((right*87,-up*87),axis=1)
        center=np.array([w/2,h-3])
        tile=Image.new('RGBA',(w,h));draw=ImageDraw.Draw(tile)
        light=right*-.48+cam*.38+up*.78
        for i in np.argsort(centers@cam):
            pts=np.round(polygons[i]@projection+center).astype(int)
            shade=.64+.38*max(0,normal[i]@light)
            rgb=tuple(min(255,round(channel*shade*255)) for channel in colors[faces[i][1]])
            draw.polygon([tuple(x) for x in pts],fill=rgb)
        bounds=tile.getbbox()
        assert bounds and min(bounds[:2])>0 and bounds[2]<w and bounds[3]<h,(pose,direction,bounds)
        atlas.paste(tile,(w*direction,h*row))
        manifest[f'Ossuary:{pose}:{direction}']=['ossuary_swordsman',w*direction,h*row,w,h]
atlas.save(assets/'ossuary_swordsman.png',optimize=True)
path.write_text('window.AETHER_ASSETS='+json.dumps(manifest,separators=(',',':'))+';\n')
