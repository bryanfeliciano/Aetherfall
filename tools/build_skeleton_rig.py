"""Run with blender -b -P tools/build_skeleton_rig.py from project root."""
import bpy, math, json
from mathutils import Vector
from pathlib import Path
from math import radians as rad
b=bpy;b.ops.object.select_all(action='SELECT');b.ops.object.delete(use_global=False)
out=Path('art_sources/skeleton').resolve(); out.mkdir(exist_ok=True,parents=True)
colors={'ivory':(.82,.74,.56),'shadow':(.55,.45,.32),'socket':(.09,.075,.065),'ember':(.99,.52,.12),'steel':(.40,.48,.53),'edge':(.7,.76,.76),'iron':(.24,.27,.28),'brass':(.68,.48,.24),'cloth':(.36,.11,.13),'hide':(.22,.14,.10)}
mats={}
for n,c in colors.items():
 m=b.data.materials.new(n);m.diffuse_color=(*c,1);mats[n]=m
def joint(n,pos,parent=None):
 o=b.data.objects.new(n,None);b.context.collection.objects.link(o);o.parent=parent;o.location=pos;o.empty_display_size=.08;return o
def oval(n,pos,scale,mat,parent):
 b.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6)
 o=b.context.object;o.name=n;o.parent=parent;o.location=pos;o.scale=scale;o.data.materials.append(mats[mat]);return o
def rod(n,a,z,r1,r2,mat,parent,verts=7):
 a,z=Vector(a),Vector(z);v=z-a
 b.ops.mesh.primitive_cone_add(vertices=verts,radius1=r1,radius2=r2,depth=v.length)
 o=b.context.object;o.name=n;o.parent=parent;o.location=(a+z)/2;o.rotation_euler=v.to_track_quat('Z','Y').to_euler();o.data.materials.append(mats[mat]);return o
pelvis=joint('Hips',(0,0,1.0))
oval('Pelvic bowl',(0,0,0),(.24,.15,.16),'shadow',pelvis)
torso=joint('Spine',(0,0,.06),pelvis)
for i in range(9):oval('Vertebra',(0,.05,i*.062),(.064,.064,.047),'ivory',torso)
for side in (-1,1):
 for i in range(5):
  h=.21+i*.062;w=.165+.045*math.sin(i*.73)
  pts=[(0,.07,h),(side*w,.035,h+.035),(side*w,-.09,h+.02),(side*.12,-.15,h-.027),(side*.025,-.14,h-.003)]
  for a,c in zip(pts,pts[1:]):rod('Rib',a,c,.024,.020,'ivory',torso)
 rod('Collarbone',(0,-.10,.49),(side*.27,0,.53),.034,.042,'ivory',torso)
rod('Sternum',(0,-.145,.23),(0,-.145,.49),.032,.042,'shadow',torso)
head=joint('Skull pivot',(0,0,.57),torso)
oval('Cranium',(0,0,.16),(.159,.145,.174),'ivory',head)
oval('Jaw',(0,-.036,.036),(.118,.114,.071),'shadow',head)
for side in (-1,1):
 oval('Orbit',(side*.067,-.124,.15),(.049,.033,.047),'socket',head)
 oval('Cinder',(side*.067,-.154,.149),(.012,.009,.011),'ember',head)
 rod('Brow',(side*.026,-.144,.182),(side*.122,-.105,.202),.018,.025,'ivory',head)
oval('Nasal cavity',(0,-.143,.105),(.022,.013,.026),'socket',head)
for i in range(6):oval('Tooth',((i-2.5)*.023,-.148,.060),(.011,.016,.022),'ivory',head)
arms=[];legs=[]
for side in (-1,1):
 arm=joint('Shoulder',(side*.27,0,.50),torso);el=joint('Elbow',(side*.046,0,-.28),arm);hand=joint('Grip',(0,0,-.26),el);arms.append((arm,el,hand))
 oval('Shoulder cap',(0,0,0),(.093,.103,.083),'iron' if side==1 else 'ivory',arm)
 rod('Humerus',(0,0,0),el.location,.042,.037,'ivory',arm)
 for x in (-.023,.023):rod('Forearm',(x,0,0),(x*.6,0,-.255),.023,.018,'ivory',el)
 oval('Hand',(0,0,0),(.048,.048,.062),'shadow',hand)
 hip=joint('Hip',(side*.129,0,-.06),pelvis);knee=joint('Knee',(side*.038,-.023,-.42),hip);legs.append((hip,knee))
 rod('Femur',(0,0,0),knee.location,.061,.044,'ivory',hip)
 oval('Patella',(0,-.012,0),(.059,.063,.06),'shadow',knee)
 for x,r in ((0,.039),(side*.043,.019)):rod('Shin',(x,0,0),(x,.032,-.40),r,r*.76,'ivory',knee)
 oval('Boot',(0,-.055,-.417),(.072,.137,.051),'hide',knee)
oval('Sword belt',(0,0,.055),(.25,.169,.063),'hide',pelvis)
oval('Buckle',(0,-.164,.057),(.063,.022,.046),'brass',pelvis)
oval('Tattered tabard',(.06,-.146,-.135),(.126,.036,.21),'cloth',pelvis)
# Sword extends forward from the hand along local -Y.
h=arms[0][2]
rod('Grip',(0,.085,0),(0,-.09,0),.027,.028,'hide',h)
oval('Pommel',(0,.10,0),(.04,.036,.04),'brass',h)
rod('Quillons',(-.115,-.10,0),(.115,-.10,0),.024,.024,'brass',h)
def blade():
 v=[(-.054,-.11,0),(0,-.11,.019),(.054,-.11,0),(0,-.11,-.019),(-.038,-.65,0),(0,-.65,.012),(.038,-.65,0),(0,-.65,-.012),(0,-.80,0)]
 f=[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(i+4,(i+1)%4+4,8) for i in range(4)]
 mesh=b.data.meshes.new('Blade');mesh.from_pydata(v,[],f);o=b.data.objects.new('Blade',mesh);b.context.collection.objects.link(o);o.parent=h
 for m in ('steel','edge'):mesh.materials.append(mats[m])
 for face in mesh.polygons:face.material_index=face.index%2
blade()
def rotate(o,xyz,frame):
 o.rotation_euler=[rad(x) for x in xyz];o.keyframe_insert(data_path='rotation_euler',frame=frame)
# Each animation phase is a keyed pose on one rigid joint hierarchy.
poses=[('Ready',-12,-18,-8,0,0),('Walk1',-8,-12,0,0,21),('Walk2',-13,-17,0,0,0),('Walk3',-22,-16,0,0,-21),('Walk4',-15,-19,0,0,0),('Draw',-43,20,-48,-15,0),('Raised',-90,18,-84,-32,0),('Impact',-65,-46,-10,22,0),('Follow',-33,-35,12,32,0),('Recover',-19,-10,-4,12,0)]
for i,(name,pitch,roll,bend,twist,step) in enumerate(poses):
 frame=i*6+1;rotate(torso,(4,0,twist),frame);rotate(head,(0,0,-twist*.55),frame)
 for j,(shoulder,el,hand) in enumerate(arms):
  rotate(shoulder,(pitch if j==0 else -18-step*.35,roll if j==0 else -18,0),frame)
  rotate(el,(bend if j==0 else -42,0,0),frame)
  rotate(hand,(-20 if name in ('Draw','Raised') else 8,0,0),frame)
 for j,(hip,knee) in enumerate(legs):
  k=step*(1 if j else -1);rotate(hip,(k,0,0),frame);rotate(knee,(max(0,-k)*.70,0,0),frame)
 b.context.scene.timeline_markers.new(name,frame=frame)
scene=b.context.scene;scene.frame_end=55;scene.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(out/'OssuarySwordsman.blend'),compress=True)
# Export posed polygons for a deterministic offline orthographic sprite bake.
poses_data={}
for i,(name,*_) in enumerate(poses):
 scene.frame_set(i*6+1);faces=[]
 for o in scene.objects:
  if o.type!='MESH':continue
  verts=[list(o.matrix_world@v.co) for v in o.data.vertices]
  for f in o.data.polygons:faces.append(([verts[k] for k in f.vertices],o.data.materials[f.material_index].name))
 poses_data[name]=faces
Path('/tmp/aether-skeleton-poses.json').write_text(json.dumps([colors,poses_data]))
