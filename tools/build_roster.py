"""Bake the editable parametric character meshes into directional pixel sprites.
Run from project root with Python, NumPy and Pillow. No runtime dependencies.
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from math import sin,cos,pi
assets=Path('web/assets')
path=assets/'manifest.js'
manifest=json.loads(path.read_text().strip()[len('window.AETHER_ASSETS='):-1])
humans=['Archer','Sentinel','Stalker','Warden','Echo','Cinder Husk','Rimebound Guardian','Drowned Custodian','Hourglass Revenant','Silent Archivist','Lich','BlacksmithNPC']
beasts=['Manticore','Dragon','Hydra','Hydra Head','Jade Serpent','Mimic','Inkbound Familiar','Failed Conjuration']
races=['Human','Elf','Gnome','Dwarf','Orc','Dragonborn','Revenant','Paloma']
palette=['#af8965','#657580','#743e3c','#42332c','#c69a51','#decfb4','#24212a']
def render_model(name,pose,style):
    skin,metal,cloth,leather,gold,bone,dark=palette
    skin={'Orc':'#8c996a','Revenant':'#98a1a2','Elf':'#c4a984','Echo':'#84b5be','Cinder Husk':'#4c3732','Rimebound Guardian':'#8ebbc8','Drowned Custodian':'#738f89','Dragonborn':'#92765d'}.get(name,skin)
    cloth={'Lich':'#433453','Silent Archivist':'#443551','Stalker':'#354333','Archer':'#484f36','Warden':'#6d3434','Hourglass Revenant':'#9a8050','Drowned Custodian':'#34504b','BlacksmithNPC':'#71472d'}.get(name,cloth)
    pts=[];colors=[]
    def tri(a,b,c,col):
        pts.append([a,b,c]);colors.append(col)
    def box(x,y,z,w,d,h,col):
        corners=[(x+sx*w,y+sy*d,z+sz*h) for sz in (-1,1) for sy in (-1,1) for sx in (-1,1)]
        for a,b,c,d in ((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)):
            tri(corners[a],corners[b],corners[c],col);tri(corners[a],corners[c],corners[d],col)
    def ring(x,y,z,rx,ry,n=8):return [(x+rx*cos(2*pi*i/n),y+ry*sin(2*pi*i/n),z) for i in range(n)]
    def shape(x,y,levels,col):
        rings=[ring(x,y,*level) for level in levels]
        for bottom,top in zip(rings,rings[1:]):
            for i in range(8):
                j=(i+1)%8;tri(bottom[i],bottom[j],top[i],col);tri(top[i],bottom[j],top[j],col)
        for i in range(1,7):tri(rings[-1][0],rings[-1][i],rings[-1][i+1],col)
    def ball(x,y,z,a,b,c,col):
        shape(x,y,[(z-c,.24*a,.24*b),(z-.55*c,.84*a,.84*b),(z+.2*c,a,b),(z+.75*c,.72*a,.72*b),(z+c,.23*a,.23*b)],col)
    def stick(a,b,r,s,col):
        a,b=np.array(a),np.array(b);v=b-a;v=v/max(.001,np.linalg.norm(v));u=np.cross(v,[1,0,0] if abs(v[0])<.8 else [0,1,0]);u=u/np.linalg.norm(u);w=np.cross(v,u)
        ends=[u*cos(i*pi/3)+w*sin(i*pi/3) for i in range(6)]
        for i,e in enumerate(ends):
            f=ends[(i+1)%6];tri(a+r*e,a+r*f,b+s*e,col);tri(b+s*e,a+r*f,b+s*f,col)
    gait=[0,.18,-.18,0,0,0][pose];lift=[0,.05,-.05,.65,-.18,.12][pose]
    if name in ('Dragon','Manticore','Hydra','Hydra Head','Jade Serpent','Inkbound Familiar','Failed Conjuration'):
        hide={'Dragon':'#6d4539','Manticore':'#96623a','Hydra':'#476d61','Hydra Head':'#476d61','Jade Serpent':'#447e66','Inkbound Familiar':'#554974','Failed Conjuration':'#9c577a'}[name]
        serpent=name in ('Hydra Head','Jade Serpent')
        ball(0,.06,.48,.42,.62,.31,hide)
        tail=[(0,.45,.49),(.14,.76,.46),(.28,.92,.69),(.25,.87,.91+lift*.3)]
        for i,(a,b) in enumerate(zip(tail,tail[1:])):stick(a,b,.14-i*.032,.12-i*.04,hide)
        if name=='Manticore':stick(tail[-1],(.21,.66,.99+lift*.3),.10,.008,bone)
        if not serpent:
            for side in (-1,1):
                for j,y in enumerate((-.31,.39)):
                    knee=(side*.36,y+.07,.25);foot=(side*.39,y-.12+gait*(1 if j else -1),.06)
                    stick((side*.28,y,.52),knee,.12,.08,hide);stick(knee,foot,.08,.06,hide);ball(*foot,.092,.15,.055,dark)
        necks=[] if name=='Hydra' else [0]
        for nx in necks:
            ht=1.02+lift*.27+(abs(nx)*.45);x=nx*1.5
            stick((nx,-.32,.55),(x,-.40,ht),.14,.09,hide)
            if name=='Manticore':ball(x,-.41,ht,.27,.22,.26,'#593d33')
            ball(x,-.49,ht,.18,.21,.15,hide);ball(x,-.66,ht-.04,.14,.18,.082,hide)
            for side in (-1,1):
                stick((x+side*.11,-.44,ht+.08),(x+side*.17,-.34,ht+.27),.047,.003,bone)
                ball(x+side*.13,-.60,ht+.035,.026,.035,.022,gold)
                stick((x+side*.09,-.76,ht-.05),(x+side*.09,-.76,ht-.15),.022,.002,bone)
        if name in ('Dragon','Manticore','Inkbound Familiar','Failed Conjuration'):
            for side in (-1,1):
                a=(side*.25,.03,.64);b=(side*.61,.04,1.10+gait+lift*.2);tip=(side*.98,.37,.89+gait)
                for end in (tip,(side*.68,.59,.62),(side*.35,.63,.54)):
                    tri(a,b,end,cloth);stick(b,end,.032,.008,hide)
                stick(a,b,.075,.040,hide)
    elif name=='Mimic':
        shape(0,0,[(.13,.55,.38),(.48,.55,.38)],leather)
        gap=[.18,.20,.16,.40,.06,.22][pose]
        shape(0,.04,[(.48+gap,.56,.38),(.63+gap,.55,.38),(.72+gap,.40,.27)],'#92653d')
        for x in np.linspace(-.38,.38,9):
            stick((x,-.315,.48),(x,-.33,.60),.032,.001,bone);stick((x,-.32,.50+gap),(x,-.34,.40+gap),.033,.001,bone)
        for x in (-.22,.22):ball(x,-.29,.68+gap,.045,.035,.028,gold)
    else:
        smith=name=='BlacksmithNPC';bird=name=='Paloma';caster=name in ('Lich','Silent Archivist','Hourglass Revenant') or style=='Cloth'
        wide=1.25 if smith or name in ('Dwarf','Orc','Warden','Sentinel') else 1
        for side in (-1,1):
            x=side*.135*wide;foot=(x,-.05+side*gait,.10)
            stick((x,0,.83),(x,-.035+side*gait*.6,.47),.12,.084,leather);stick((x,-.035+side*gait*.6,.47),foot,.09,.08,metal if style!='Cloth' and not smith else leather);ball(*foot,.105,.165,.085,dark)
        shape(0,0,[(.79,.20*wide,.16),(1.03,.23*wide,.17),(1.31,.33*wide,.19),(1.4,.20*wide,.13)],metal if not (smith or caster) else cloth)
        if caster or smith or bird:shape(0,-.015,[(.28 if caster else .55,.29*wide,.18),(.87,.25*wide,.18),(1.28,.25*wide,.19)],cloth)
        shape(0,0,[(.84,.257*wide,.191),(.91,.257*wide,.191)],leather)
        ball(0,-.193,.88,.057,.019,.043,gold)
        if name in races and not caster and not bird:
            # Dyed surcoat panel makes palette changes legible even on plate.
            box(0,-.187,1.11,.106,.014,.192,cloth)
            box(0,-.162,.66,.123,.017,.167,cloth)
            for edge in (-1,1):
                box(edge*.109,-.196,1.11,.012,.013,.192,gold)
        if bird:ball(0,-.03,1.04,.36,.30,.36,'#9194a3')
        for side in (-1,1):
            elbow=(side*.40*wide,-.035,1.04+(.16*lift if side<0 else 0));hand=(side*(.33 if pose!=4 else .16)*wide,-.19-(.39 if pose==4 and side<0 else 0),.89+(lift if side<0 else -.26*gait))
            armcol=skin if smith else cloth if caster else metal
            ball(side*.29*wide,0,1.32,.14,.14,.13,armcol)
            stick((side*.30*wide,0,1.30),elbow,.101,.082,armcol);stick(elbow,hand,.084,.051,skin if smith else leather);ball(*hand,.066,.062,.074,skin)
            if side<0 and name not in races:
                x,y,z=hand
                if smith or name in ('Warden','Sentinel','Rimebound Guardian'):
                    stick(hand,(x-.04,y-.10,z+.43),.027,.030,leather);box(x-.04,y-.11,z+.43,.138,.055,.057,'#53595e');box(x-.17,y-.11,z+.43,.026,.066,.067,'#9c9d96')
                elif name=='Archer':
                    for q in (-1,1):
                        stick(hand,(x,y+.085,z+q*.35),.032,.012,leather);stick((x,y+.085,z+q*.35),(x,y+.085,z),.006,.006,bone)
                elif caster:
                    stick((x,y,.14),(x,y,1.74+lift*.12),.028,.024,leather);ball(x,y,1.76+lift*.12,.066,.066,.09,'#8e8ebb')
                else:
                    stick((x-.10,y,z+.055),(x+.10,y,z+.055),.024,.024,gold);stick((x,y,z+.06),(x-.15,y-.28,z+.61),.058,.004,metal)
        head=1.52
        if name in ('Lich','Revenant','Echo'):skin=bone
        if bird:skin='#858699'
        ball(0,-.012,head,.153,.14,.194,skin)
        for side in (-1,1):
            ball(side*.063,-.143,head+.026,.031,.014,.014,dark)
            stick((side*.03,-.145,head+.055),(side*.115,-.115,head+.065),.014,.012,bone if smith else leather)
            if name in ('Elf','Gnome','Orc','Dragonborn'):stick((side*.13,.0,head+.03),(side*.228,.055,head+.12),.047,.002,skin)
        ball(0,-.158,head-.005,.037,.048,.048,skin)
        if bird or name=='Dragonborn':stick((0,-.13,head),(0,-.33,head-.045),.082,.018,gold if bird else skin)
        if smith or name in ('Dwarf','Gnome','Silent Archivist'):
            ball(0,.065,head+.075,.154,.12,.14,'#b4aca0')
            for i in range(-3,4):
                x=i*.03;stick((x,-.124,head-.037),(x*.66,-.13,head-.26+abs(i)*.027),.044,.008,'#b9b0a1' if smith else leather)
        if name in ('Lich','Warden') or style=='Royal Plate':
            for i in range(7):
                a=i*2*pi/7;stick((.14*cos(a),.13*sin(a),1.65),(.16*cos(a),.15*sin(a),1.80),.04,.003,gold)
        elif name in ('Sentinel','Archer','Stalker','Silent Archivist','Drowned Custodian') or caster:
            ball(0,.016,1.61,.174,.15,.135,cloth if caster else metal)
        if smith:
            # Battered bib, stitched edges, pocket, rivets and leather gauntlets.
            box(.075,-.184,1.04,.077,.012,.047,'#986342')
            for side in (-1,1):
                stick((side*.17,-.156,1.18),(side*.24,-.084,1.385),.025,.030,leather)
                ball(side*.174,-.174,1.19,.019,.013,.02,gold)
                for j in range(6):ball(side*(.20+j*.009),-.154,.84-j*.043,.008,.007,.01,'#be9468')
                ball(side*.169,-.006,.22,.105,.13,.145,leather)
                ball(side*.169,-.09,.10,.118,.16,.067,'#473d35')
                ball(side*.148,-.008,1.54,.033,.034,.056,skin)
                stick((side*.11,-.115,1.53),(side*.115,-.115,1.40),.034,.021,'#cdc0a6')
                stick((side*.02,-.157,1.50),(side*.08,-.147,1.46),.022,.015,'#c9bfae')
            for j in range(5):
                x=(j-2)*.029
                stick((x,-.156,1.445),(x*.58,-.147,1.28+abs(j-2)*.029),.022,.006,'#d0c4ae' if j%2 else '#9f9485')
            stick((.17,-.173,.905),(.215,-.18,1.08),.019,.014,metal)
            box(-.07,-.183,.872,.041,.016,.029,gold)
        if name in ('Dwarf','Gnome'):pts=(np.array(pts)*[1,1,.87 if name=='Dwarf' else .76]).tolist()
    return np.asarray(pts),colors
def bake(name,style=None):
    hero=name in races;smith=name=='BlacksmithNPC'
    ident='Figure '+name+(' '+style if hero else '')
    sheet='fig_'+ident[7:].lower().replace(' ','_')
    poses=6
    size=196 if smith else 112
    atlas=Image.new('RGBA',(size*8,size*poses))
    for pose in range(poses):
        mesh,colors=render_model(name,pose,style)
        normal=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]);normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=1))[:,None]
        rgb=np.array([[int(c[i:i+2],16) for i in (1,3,5)] for c in colors])
        for d in range(8):
            angle=d*pi/4;cam=np.array([sin(angle),-cos(angle),.035]);right=np.array([cos(angle),sin(angle),0]);up=np.cross(cam,right)
            scale=size*(.46 if name in beasts else .515 if hero else .428)
            points=np.rint(mesh@np.stack([right*scale,-up*scale],axis=1)+[size/2,size*.96]).astype(int)
            shades=(rgb*(.59+.44*np.maximum(0,normal@(-right*.44+up*.70+cam*.50)))[:,None]).clip(0,255).astype(int)
            tile=Image.new('RGBA',(size,size));draw=ImageDraw.Draw(tile)
            for i in np.argsort(mesh.mean(axis=1)@cam):draw.polygon([tuple(v) for v in points[i]],fill=tuple(shades[i]))
            bounds=tile.getbbox();assert bounds and min(bounds[:2])>0 and max(bounds[2:])<size,(name,pose,d,bounds)
            atlas.paste(tile,(d*size,pose*size));manifest[f'{ident}:{pose}:{d}']=[sheet,d*size,pose*size,size,size]
    atlas.save(assets/(sheet+'.png'))
if __name__=='__main__':
 for name in humans+beasts+races:
    for style in (('Plate','Cloth','Royal Plate') if name in races else (None,)):bake(name,style)
 path.write_text('window.AETHER_ASSETS='+json.dumps(manifest,separators=(',',':'))+';\n')
