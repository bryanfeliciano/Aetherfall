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
texture=Image.new('RGB',(256,256))
for i,img in enumerate(cells(K1/'dungeon_materials.png',4,2)):
    # Crop borders and use a uniformly sized texture tile.
    img=img.crop((3,3,img.width-3,img.height-3)).resize((64,64),Image.Resampling.NEAREST)
    texture.paste(img,(i%4*64,i//4*64))
for i,img in enumerate(cells(ROOT/'art_sources'/'regions'/'textures.png',3,2)):
    img=img.crop((3,3,img.width-3,img.height-3)).resize((64,64),Image.Resampling.NEAREST)
    texture.paste(img,(i%3*64,(2+i//3)*64))
texture.save(OUT/'textures.png',optimize=True)
(OUT/'manifest.js').write_text('window.AETHER_ASSETS='+json.dumps(manifest,separators=(',',':'))+';\n')
print(len(manifest),'sprite cells;',sum(f.stat().st_size for f in OUT.iterdir()),'bytes')
