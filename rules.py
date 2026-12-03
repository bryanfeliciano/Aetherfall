"""Bounded game content and deterministic connected dungeon generator."""
import random, math, uuid
CLASSES = {
    'Warrior': (130,70,24,'Sword'), 'Berserker': (145,50,29,'Axe'),
    'Paladin': (125,100,21,'Mace'), 'Rogue': (95,75,28,'Dagger'),
    'Ranger': (100,90,24,'Bow'), 'Wizard': (85,150,16,'Staff'),
    'Sorcerer': (90,140,18,'Staff'), 'Warlock': (100,125,20,'Scepter'),
    'Cleric': (110,120,18,'Mace'), 'Necromancer': (90,135,19,'Scepter'),
    'Summoner': (95,130,17,'Staff'), 'Druid': (105,115,20,'Staff'),
    'Monk': (115,85,25,'Gauntlets'), 'Spellsword': (110,115,23,'Sword'),
}
RUNES={'Flame':(24,15),'Frost':(19,12),'Storm':(28,20),'Light':(16,10)}
MATERIALS={'Iron':(0,30),'Steel':(6,50),'Silver':(3,42),'Obsidian':(10,35)}
PROFESSIONS=['Smithing','Enchanting','Alchemy','Runecrafting','Tailoring']
ANCESTRIES=['Human','Elf','Dwarf','Orc','Gnome','Revenant','Dragonborn']

def dungeon(seed):
    rng=random.Random(seed)
    w,h=21,15
    grid=[['#']*w for _ in range(h)]
    stack=[(1,1)]; grid[1][1]='.'
    while stack:
        x,y=stack[-1]
        neighbors=[(x+dx,y+dy) for dx,dy in [(2,0),(-2,0),(0,2),(0,-2)]
                   if 0<x+dx<w-1 and 0<y+dy<h-1 and grid[y+dy][x+dx]=='#']
        if not neighbors: stack.pop(); continue
        nx,ny=rng.choice(neighbors); grid[ny][nx]=grid[(ny+y)//2][(nx+x)//2]='.'; stack.append((nx,ny))
    for _ in range(45):
        x,y=rng.randrange(2,w-2),rng.randrange(2,h-2)
        if grid[y][x]=='#' and ((grid[y][x-1]==grid[y][x+1]=='.') or (grid[y-1][x]==grid[y+1][x]=='.')):
            grid[y][x]='.'
    for y in range(1,4):
        for x in range(1,5): grid[y][x]='.'
    return [''.join(row) for row in grid]

def item(cls, material='Iron', kind=None):
    return dict(id=uuid.uuid4().hex,kind=kind or CLASSES[cls][3],material=material,
                ep=0,durability=MATERIALS[material][1],trim='Bronze',palette='Ash',
                heraldry='None',enchant='None',guard='Cross',grip='Leather',finish='Matte')
def value(i): return 5+MATERIALS[i['material']][0]+i['ep']//5
def capacity(p): return 12+p['pack']*6
def spell(runes):
    if not isinstance(runes,list) or not 1<=len(runes)<=3 or any(r not in RUNES for r in runes):
        raise ValueError('Choose one to three known runes')
    return sum(RUNES[r][0] for r in runes),sum(RUNES[r][1] for r in runes)
