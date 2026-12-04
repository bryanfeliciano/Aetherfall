"""Convert source art kits into compact sprite and texture atlases.
Usage: python tools/build_assets.py PATH_TO_ART_KIT_01 PATH_TO_ART_KIT_02
Build-time dependencies: Pillow, numpy, scipy. The game itself needs none.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_propagation

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'web'/'assets'
OUT.mkdir(parents=True,exist_ok=True)
K1=Path(sys.argv[1])/'source'
K2=Path(sys.argv[2])/'source'
manifest={}

def cells(path,columns,rows):
    img=Image.open(path).convert('RGB')
    for row in range(rows):
        for col in range(columns):
            yield img.crop((round(col*img.width/columns),round(row*img.height/rows),
                            round((col+1)*img.width/columns),round((row+1)*img.height/rows)))

def transparent(cell,tolerance=19):
    rgb=np.array(cell,dtype=np.int16)
    # Artwork uses a near-neutral charcoal backing. Flood from the boundary so
    # dark regions inside equipment remain opaque.
    border=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
    bg=np.median(border,axis=0)
    eligible=(np.max(np.abs(rgb-bg),axis=2)<tolerance)
    seed=np.zeros(eligible.shape,bool)
    seed[0]=eligible[0];seed[-1]=eligible[-1];seed[:,0]=eligible[:,0];seed[:,-1]=eligible[:,-1]
    mask=binary_propagation(seed,mask=eligible)
    rgba=np.dstack((rgb.astype(np.uint8),np.where(mask,0,255).astype(np.uint8)))
    image=Image.fromarray(rgba,'RGBA')
    return image

def atlas(name,entries,cellsize,columns=8,trim=True):
    w,h=cellsize
    rows=(len(entries)+columns-1)//columns
    sheet=Image.new('RGBA',(w*columns,h*rows))
    for i,(key,source) in enumerate(entries):
        img=transparent(source,9 if key.startswith(('RoyalPlate','Warhammer')) else 19)
        if trim:
            bbox=img.getbbox()
            if bbox: img=img.crop(bbox)
        img.thumbnail((w-2,h-2),Image.Resampling.NEAREST)
        x=i%columns*w+(w-img.width)//2;y=i//columns*h+h-img.height
        sheet.alpha_composite(img,(x,y))
        manifest[key]=[name,i%columns*w,i//columns*h,w,h]
    sheet.save(OUT/(name+'.png'),optimize=True)

actors=[]
for path,subjects in [(K1/'character_directions.png',['ally','adventurer']),
                     (K2/'skeleton_stalker_directions.png',['Skeleton','Stalker']),
                     (K2/'archer_sentinel_directions.png',['Archer','Sentinel']),
                     (K2/'warden_echo_directions.png',['Warden','Echo'])]:
    for i,img in enumerate(cells(path,8,2)):actors.append((subjects[i//8]+':'+str(i%8),img))
paloma=ROOT/'art_sources'/'paloma'
for i,img in enumerate(cells(paloma/'directions.png',8,2)):
    actors.append((('PalomaPlate' if i<8 else 'PalomaCloth')+':'+str(i%8),img))
for i,img in enumerate(cells(ROOT/'art_sources'/'royal_plate'/'royal_plate.png',4,2)):
    actors.append((f'RoyalPlate:{i}',img))
atlas('actors',actors,(80,112))
atlas('mimics',[(f'Mimic:{i}',img) for i,img in enumerate(cells(K2/'mimic_states.png',4,2))],(128,96),4)
props=['Chest','OpenChest','Barrels','Crate','Anvil','Forge','AlchemyBench','RuneLectern','Torch','Brazier','Altar','MerchantTable']
atlas('props',list(zip(props,cells(K2/'sanctuary_props.png',4,3))),(112,112),4)
weapons=['Sword','ArmingSword','Dagger','Axe','Mace','Bow','Staff','Greatsword']
atlas('weapons',list(zip(weapons,cells(K1/'weapon_shapes.png',8,1))),(80,160))
atlas('view_sword',[(f'SwordPose:{i}',img) for i,img in enumerate(cells(K1/'first_person_sword.png',4,1))],(208,240),4,False)
hammer=list(cells(ROOT/'art_sources'/'warhammer'/'warhammer.png',4,2))
atlas('warhammer',[(name,img) for name,img in zip(['Warhammer','Warhammer:Right','Warhammer:Rear','Warhammer:Left'],hammer[:4])],(112,160),4)
atlas('view_warhammer',[(f'WarhammerPose:{i}',img) for i,img in enumerate(hammer[4:])],(208,240),4,False)
expansion=ROOT/'art_sources'/'expansion'
for filename,subjects in [
    ('axe_mace_viewmodels.png',('Axe','Mace')),
    ('bow_dagger_viewmodels.png',('Bow','Dagger')),
    ('staff_gauntlet_viewmodels.png',('Staff','Gauntlets')),
    ('greatsword_shield_viewmodels.png',('Greatsword','Shield')),
]:
    atlas('view_'+subjects[0].lower(),[(f'{subjects[i//4]}Pose:{i%4}',img)
          for i,img in enumerate(cells(expansion/filename,4,2))],(208,240),4,False)
bosses=ROOT/'art_sources'/'bosses'
for subject in ('Manticore','Hydra','Lich','Dragon'):
    atlas('boss_'+subject.lower(),[(f'{subject}:pose:{i}',img) for i,img in enumerate(cells(bosses/(subject.lower()+'_directions.png'),4,2))],(192,176),4)
for filename,columns,rows,names in [
    ('manticore_attacks.png',4,2,['Ready','LiftOff','Flyby','Brake','StingerWindup','StingerStrike','BiteGrab','ClawStrike']),
    ('hydra_components.png',4,2,['HydraBody','HydraLeftHead','HydraCenterHead','HydraRightHead','HydraLeftBreath','HydraCenterBreath','HydraRightBreath','HydraDisabled']),
    ('lich_throne_phylactery.png',4,2,['Throne','IntactGem','CrackedGem','DestroyedGem','GuardianStatue','Reliquary','SummonCircle','GrimoireStand']),
    ('dragon_hoard_props.png',4,2,['GoldMound','SmallHoard','RichChest','Crown','AbandonedGear','RelicPedestal','Vessels','LargeBrazier']),
    ('dragon_elements.png',3,2,['DragonFlame','DragonFrost','DragonStorm','DragonVenom','DragonRadiance','DragonVoid'])
]:
    prefix='ManticoreAttack:' if filename=='manticore_attacks.png' else ''
    atlas(filename.removesuffix('.png'),[(prefix+name,img) for name,img in zip(names,cells(bosses/filename,columns,rows))],(176,160),columns)
loot=ROOT/'art_sources'/'boss_loot'
for entry in json.loads((loot/'manifest.json').read_text())['sheets']:
    atlas('loot_'+entry['file'].removesuffix('.png'),list(zip(entry['cells'],cells(loot/entry['file'],entry['columns'],entry['rows']))),(64,64),entry['columns'])
regional=[]
for filename,names in [
    ('cinder_rime_directions.png',('Cinder Husk','Rimebound Guardian')),
    ('undercroft_directions.png',('Inkbound Familiar','Failed Conjuration')),
    ('cistern_directions.png',('Jade Serpent','Drowned Custodian')),
    ('archive_directions.png',('Hourglass Revenant','Silent Archivist')),
]:
    for i,img in enumerate(cells(expansion/filename,4,2)):
        regional.append((f'{names[i//4]}:cardinal:{i%4}',img))
atlas('regional_enemies',regional,(96,112),8)
motion=['Walk1','Walk2','Walk3','Walk4','Ready','Windup','Strike','Recovery']
atlas('skeleton_motion',[(f'SkeletonMotion:{name}',im) for name,im in zip(motion,cells(expansion/'skeleton_motion.png',4,2))],(112,128),4)
door_names=['DoorClosed','DoorOpen','PortcullisClosed','PortcullisOpen','ArcaneDoorClosed','ArcaneDoorOpen','Lever','PuzzleLock','RuneInactive','RuneArmed','RuneBurst','RuneSpent']
atlas('doors',list(zip(door_names,cells(expansion/'doors_and_runes.png',4,3))),(128,160),4)
atlas('view_magic',[(f'MagicPose:{i}',img) for i,img in enumerate(cells(K2/'first_person_magic.png',4,2))],(220,220),4,False)
classes=['Warrior','Berserker','Paladin','Rogue','Ranger','Wizard','Sorcerer','Warlock','Cleric','Necromancer','Summoner','Druid','Monk','Spellsword']
atlas('classes',list(zip(classes,cells(K2/'class_silhouettes.png',7,2))),(88,112),7)
atlas('armor_styles',[(f'armor:{i}',img) for i,img in enumerate(cells(K1/'armor_variations.png',8,1))],(88,112))
icons=['Flame','Frost','Storm','Light','Void','Radiance','SwordIcon','Shield','Helmet','Pack','Scroll','Potion','ore','coal','silver','obsidian','essence','herb','hide','fiber','Gold','Grimoire','Bag','GreaterPotion']
atlas('icons',[(f'icon:{key}',img) for key,img in zip(icons,cells(K1/'inventory_rune_icons.png',6,4))],(48,48),6)
ancestries=['Human','Elf','Dwarf','Orc','Gnome','Revenant','Dragonborn']
portraits=[(f'{ancestries[i%7]}:{i//7}',img) for i,img in enumerate(cells(K1/'ancestry_portraits.png',7,2))]
portraits.extend((f'Paloma:{i}',img) for i,img in enumerate(cells(paloma/'portraits.png',2,1)))
atlas('portraits',portraits,(88,100),7)
atlas('gear',[(key,img) for key,img in zip(['Helm','Sallet','Breastplate','Pauldrons','Gauntlets','Greaves','Shield','Cape','Belt','Tabard','Backpack','Trim'],cells(K1/'modular_equipment.png',6,2))],(80,88),6)
region_props=['Bookcase','PotionCabinet','Cauldron','StudyDesk','SerpentStatue','SerpentTorch','CisternFountain','SerpentUrn','ArcaneDoor','Orrery','OrbPedestal','CrystalArchive']
atlas('region_props',list(zip(region_props,cells(ROOT/'art_sources'/'regions'/'props.png',4,3))),(112,112),4)
texture=Image.new('RGB',(256,384))
for i,img in enumerate(cells(K1/'dungeon_materials.png',4,2)):
    # Crop borders and use a uniformly sized texture tile.
    img=img.crop((3,3,img.width-3,img.height-3)).resize((64,64),Image.Resampling.NEAREST)
    texture.paste(img,(i%4*64,i//4*64))
for i,img in enumerate(cells(ROOT/'art_sources'/'regions'/'textures.png',3,2)):
    img=img.crop((3,3,img.width-3,img.height-3)).resize((64,64),Image.Resampling.NEAREST)
    texture.paste(img,(i%3*64,(2+i//3)*64))
# Hand-painted pixel-style cathedral surfaces: ivory ashlar, heraldic carpet,
# ribbed ceiling and stained glass. Deterministic build, no runtime downloads.
from PIL import ImageDraw
import random
rng=random.Random(308)
stone=texture.crop((128,0,192,64)).convert('RGB')
stone=stone.point(lambda v:min(255,int(v*.95+42)))
carpet=Image.new('RGB',(64,64),(58,24,37));g=ImageDraw.Draw(carpet)
g.rectangle((5,5,58,58),outline=(172,121,63),width=2);g.rectangle((9,9,54,54),outline=(102,63,42))
g.polygon([(32,12),(50,32),(32,52),(14,32)],outline=(184,126,67));g.polygon([(32,23),(41,32),(32,41),(23,32)],fill=(105,46,47))
ceiling=Image.new('RGB',(64,64),(47,44,53));g=ImageDraw.Draw(ceiling)
for a in (0,32,63):g.line((a,0,32,32,a,63),fill=(105,98,91),width=3)
glass=Image.new('RGB',(64,64),(83,77,71));g=ImageDraw.Draw(glass)
g.polygon([(8,60),(8,20),(32,2),(55,20),(55,60)],fill=(22,26,42),outline=(211,188,143),width=2)
for x in range(12,54,10):
    for y in range(18,59,10):
        if y<24 and abs(x-32)>15:continue
        g.rectangle((x,y,x+8,y+8),fill=rng.choice([(54,121,161),(138,48,63),(196,155,65),(80,75,155)]))
g.line((32,4,32,59),fill=(38,35,44),width=2)
for i,tile in enumerate((stone,carpet,ceiling,glass)):texture.paste(tile,(i*64,256))
# Stronger region-specific material palettes, visible from the first room.
from PIL import ImageOps
icewall=ImageOps.colorize(ImageOps.grayscale(texture.crop((64,0,128,64))),black=(19,36,58),white=(175,225,240))
icefloor=ImageOps.colorize(ImageOps.grayscale(texture.crop((64,64,128,128))),black=(23,45,72),white=(166,212,227))
wood=texture.crop((128,64,192,128))
lava=ImageOps.colorize(ImageOps.grayscale(texture.crop((192,0,256,64))),black=(18,10,23),white=(128,60,38))
g=ImageDraw.Draw(lava)
for start in (12,40):
    g.line([(start,0),(start+5,18),(start-4,41),(start+3,63)],fill=(172,74,31),width=1)
for i,tile in enumerate((icewall,icefloor,wood,lava)):texture.paste(tile,(i*64,320))

texture.save(OUT/'textures.png',optimize=True)
# Transparent pointed nave arch with stonework on both columns, anchored at floor.
arch=Image.new('RGBA',(192,168));mask=Image.new('L',arch.size,0);g=ImageDraw.Draw(mask)
outer=[(4,167),(4,70),(16,42),(44,20),(96,0),(148,20),(176,42),(188,70),(188,167)]
inner=[(22,168),(22,77),(33,54),(56,32),(96,17),(136,32),(159,54),(170,77),(170,168)]
g.polygon(outer,fill=255);g.polygon(inner,fill=0)
masonry=Image.new('RGB',arch.size)
for y in range(0,168,64):
    for x in range(0,192,64):masonry.paste(stone,(x,y))
arch=masonry.convert('RGBA');arch.putalpha(mask)
g=ImageDraw.Draw(arch);g.line([(5,167),(5,70),(17,42),(45,20),(96,1),(147,20),(175,42),(187,70),(187,167)],fill=(205,194,174,255),width=2)
g.line([(21,167),(21,77),(32,54),(56,32),(96,17),(136,32),(160,54),(171,77),(171,167)],fill=(92,82,73,255),width=2)
arch.save(OUT/'cathedral_arch.png',optimize=True);manifest['CathedralArch']=['cathedral_arch',0,0,192,168]

(OUT/'manifest.js').write_text('window.AETHER_ASSETS='+json.dumps(manifest,separators=(',',':'))+';\n')
print(len(manifest),'sprite cells;',sum(f.stat().st_size for f in OUT.iterdir()),'bytes')

# Extend the base atlas with the original modular customization overlays.
import build_customization
import build_cosmetic_parts
import build_expedition_assets

# Restore the NPC sprite and atlas entry after rebuilding the base assets.
import runpy
runpy.run_path(str(ROOT / "tools" / "build_blacksmith.py"))
