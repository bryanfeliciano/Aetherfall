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
SIDEARMS={cls:('Short Sword' if cls in ('Warrior','Berserker','Paladin','Rogue','Cleric','Spellsword') else 'Dagger') for cls in CLASSES}
RUNES={'Flame':(24,15),'Frost':(19,12),'Storm':(28,20),'Light':(16,10)}
MATERIALS={'Iron':(0,30),'Steel':(6,50),'Silver':(3,42),'Obsidian':(10,35),
           'Dragon Scale':(23,125),'Dragon Fang':(20,80),'Dragon Claw':(20,85),
           'Hydra Scale':(19,105),'Hydra Fang':(15,70),'Hydra Claw':(15,75),
           'Manticore Fang':(13,65),'Manticore Claw':(13,65),'Manticore Stinger':(11,55),
           'Lich Shard':(14,65)}
MYTHIC_FORGE={'DragonScale':('Dragon Scale','both'),'DragonFang':('Dragon Fang','weapon'),'DragonClaw':('Dragon Claw','weapon'),
              'HydraScale':('Hydra Scale','both'),'HydraFang':('Hydra Fang','weapon'),'HydraClaw':('Hydra Claw','weapon'),
              'ManticoreFang':('Manticore Fang','weapon'),'ManticoreClaw':('Manticore Claw','weapon'),
              'ManticoreStinger':('Manticore Stinger','weapon'),'PhylacteryShard':('Lich Shard','weapon')}
PROFESSIONS=['Smithing','Enchanting','Alchemy','Runecrafting','Tailoring']
ANCESTRIES=['Human','Elf','Dwarf','Orc','Gnome','Revenant','Dragonborn','Paloma']
STANDARD_ANCESTRIES=[name for name in ANCESTRIES if name!='Paloma']
HERALDRIES=['None','Sun','Raven','Cross','Star','Diamond','Crescent','Wolf','Tower','Flame']
ARMOR_STYLES=['Plate','Cloth','Royal Plate']
COSMETIC_GUARDS=['Cross','Ring','Wing','None']
COSMETIC_BLADES=['Original','Broad','Tapered','Flamberge','Curved']
COSMETIC_POMMELS=['Original','Wheel','Faceted','Stopper','None']
ARMOR_VISUALS={
    'head':['Default','Helm','Sallet','Hood','Great Helm','Barbute'],
    'cape':['Default','Cape'],
    'shoulders':['Default','Pauldrons','Mantle','Rounded','Fluted','Winged'],
    'breastplate':['Default','Fluted','Brigandine','Ribbed'],
    'faceplate':['Default','Visor','Slit','Grille'],
}

def ancestry_multiplier(player):
    # A deliberate challenge ancestry: no compensation or special bonuses.
    return .65 if player['ancestry'].split(' / ')[0]=='Paloma' else 1.0

def resource_limits(player):
    hp,mana,_,_=CLASSES[player['cls']]
    hp+=5*(player['level']-1)+(10 if player['talent']=='Vitality' else 0)
    mana+=3*(player['level']-1)+(10 if player['talent']=='Attunement' else 0)
    factor=ancestry_multiplier(player)
    return round(hp*factor),round(mana*factor)

def level_up(player,heal=False):
    old_hp=player['maxhp']
    player['level']+=1
    player['maxhp'],player['maxmana']=resource_limits(player)
    if heal: player['hp']=min(player['maxhp'],player['hp']+player['maxhp']-old_hp)
    player['notice']='Level advanced!'


def legacy_dungeon(seed):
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

def dungeon(seed,version=2,theme=None):
    """Connected room-and-corridor map; version one preserves older saves."""
    if version==1:
        return legacy_dungeon(seed)
    if version in (17,18):return stronghold_dungeon(seed,mythic=version==18)
    if version in (19,20):return catacomb_dungeon(seed,mythic=version==20)
    if version in (9,10):
        return organic_dungeon(seed,theme,mythic=version==10)
    if version in (11,12):
        return cave_dungeon(seed,theme,mythic=version==12)
    if version in (13,14):
        return labyrinth_dungeon(seed,mythic=version==14)
    if version in (15,16):
        return pit_dungeon(seed,mythic=version==16)
    if version in (7,8):
        return cave_dungeon(seed,theme,mythic=version==8)
    if version in (5,6):
        return organic_dungeon(seed,theme,mythic=version==6)
    if version in (3,4):
        return themed_dungeon(seed,theme,mythic=version==4)
    if version!=2:
        raise ValueError('Unknown dungeon generator version')
    rng=random.Random(seed)
    width,height=31,23
    grid=[['#']*width for _ in range(height)]
    rooms={}
    def carve(x,y):
        if 0<x<width-1 and 0<y<height-1: grid[y][x]='.'
    # Six independently sized chambers in nonoverlapping sectors.
    # The entrance always contains the original spawn and sanctuary furniture.
    for sy in range(2):
        for sx in range(3):
            left,top=1+sx*10,1+sy*11
            if (sx,sy)==(0,0):
                x,y,w,h=1,1,7,6
            else:
                w,h=rng.randint(5,8),rng.randint(5,8)
                x=left+rng.randint(0,9-w)
                y=top+rng.randint(0,10-h)
            for yy in range(y,y+h):
                for xx in range(x,x+w): carve(xx,yy)
            rooms[sx,sy]=(x+w//2,y+h//2)
    # Random spanning tree plus two extra corridors create looped routes.
    edges=[((x,y),(x+1,y)) for y in range(2) for x in range(2)]
    edges += [((x,0),(x,1)) for x in range(3)]
    rng.shuffle(edges)
    components={node:node for node in rooms}
    chosen=[];extras=[]
    for a,b in edges:
        if components[a]!=components[b]:
            former=components[b];replacement=components[a]
            components={node:replacement if group==former else group for node,group in components.items()}
            chosen.append((a,b))
        else: extras.append((a,b))
    for a,b in chosen+extras[:1]:
        x,y=rooms[a];tx,ty=rooms[b]
        # Horizontal or vertical first, leaving intersections intact.
        if rng.random()<.5:
            for xx in range(min(x,tx),max(x,tx)+1): carve(xx,y)
            for yy in range(min(y,ty),max(y,ty)+1): carve(tx,yy)
        else:
            for yy in range(min(y,ty),max(y,ty)+1): carve(x,yy)
            for xx in range(min(x,tx),max(x,tx)+1): carve(xx,ty)
    # A few small alcoves break up corridor silhouettes and provide loot niches.
    for _ in range(18):
        x,y=rng.randrange(1,width-1),rng.randrange(1,height-1)
        if grid[y][x]=='#' and sum(grid[y+dy][x+dx]=='.' for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))==1:
            carve(x,y)
    return [''.join(row) for row in grid]

def sanctuary_map():
    # Long central nave, paired pillars, side aisles and seven gate alcoves.
    width,height=25,19
    grid=[['#']*width for _ in range(height)]
    for y in range(1,height-1):
        for x in range(1,width-1):
            grid[y][x]='.'
    for x in (7,12,17):
        for y in (5,13):
            grid[y][x]='#'
    for x in (4,9,14,19):
        for y in (1,17):
            grid[y][x]='#'
    return [''.join(row) for row in grid]

def themed_dungeon(seed,theme,mythic=False):
    """Connected layouts with a distinct room arrangement for each region."""
    rng=random.Random(seed)
    width,height=31,23
    grid=[['#']*width for _ in range(height)]
    layouts={
        'Crypt of Embers':[(1,1,7,6),(12,2,7,5),(23,2,6,7),(3,13,7,7),(13,12,7,8),(23,14,6,7)],
        'Glacial Catacombs':[(1,1,6,6),(10,2,6,5),(20,2,9,6),(2,12,5,9),(10,14,6,6),(20,12,9,9)],
        'Scholastic Undercroft':[(1,1,7,6),(10,1,8,7),(20,1,10,8),(1,13,8,8),(11,12,8,9),(21,13,9,8)],
        'Serpent Cistern':[(1,1,7,6),(11,3,8,7),(22,2,7,7),(2,14,7,6),(11,13,8,8),(22,14,7,6)],
        'Veiled Archive':[(1,1,7,6),(12,1,7,7),(23,1,7,6),(2,14,6,7),(11,11,10,10),(23,14,7,7)],
        'Silver Ossuary':[(1,1,7,6),(11,2,6,7),(21,2,8,5),(2,14,7,7),(12,13,6,8),(22,13,7,8)],
        'Obsidian Halls':[(1,1,7,6),(10,2,8,8),(21,2,9,8),(2,12,8,9),(12,13,7,8),(22,13,7,8)],
    }
    rooms=layouts.get(theme,layouts['Crypt of Embers'])
    def carve(x,y):
        if 0<x<width-1 and 0<y<height-1:grid[y][x]='.'
    centers=[]
    for x,y,w,h in rooms:
        for yy in range(y,y+h):
            for xx in range(x,x+w):carve(xx,yy)
        centers.append((x+w//2,y+h//2))
    # Connect the nave of rooms with themed corridor widths and loop geometry.
    edges=[(0,1),(1,2),(0,3),(3,4),(4,5),(2,5),(1,4)]
    corridor=2 if theme in ('Scholastic Undercroft','Serpent Cistern','Veiled Archive') else 1
    for i,j in edges:
        x,y=centers[i];xx,yy=centers[j]
        for a in range(min(x,xx),max(x,xx)+1):
            for offset in range(corridor):carve(a,y+offset)
        for b in range(min(y,yy),max(y,yy)+1):
            for offset in range(corridor):carve(xx+offset,b)
    # Interior columns leave room centers and corridor routes navigable.
    if theme in ('Serpent Cistern','Veiled Archive','Obsidian Halls'):
        for x,y,w,h in rooms[1:]:
            for px,py in ((x+1,y+1),(x+w-2,y+h-2)):
                grid[py][px]='#'
    if mythic:
        for y in range(11,22):
            for x in range(20,30):carve(x,y)
    for _ in range(15):
        x,y=rng.randrange(1,width-1),rng.randrange(1,height-1)
        if grid[y][x]=='#' and sum(grid[y+dy][x+dx]=='.' for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))==1:carve(x,y)
    return [''.join(row) for row in grid]

def organic_dungeon(seed,theme,mythic=False):
    """Seeded irregular chambers, branching passages and alternate routes."""
    rng=random.Random(seed)
    width,height=39,29
    grid=[['#']*width for _ in range(height)]
    rooms=[]
    # Chamber footprints include margins so individual rooms retain their identity.
    def add_room(x,y,w,h,shape):
        if any(x<rx+rw+2 and x+w+2>rx and y<ry+rh+2 and y+h+2>ry
               for rx,ry,rw,rh,_ in rooms):
            return False
        rooms.append((x,y,w,h,shape))
        for yy in range(h):
            for xx in range(w):
                cut=min(2,(min(w,h)-1)//3)
                corner=(xx<cut or xx>=w-cut) and (yy<cut or yy>=h-cut)
                if shape=='cross' and corner:continue
                if shape=='octagon' and ((xx in (0,w-1)) and (yy in (0,h-1))):continue
                if shape=='ell' and xx>=w//2 and yy<h//3:continue
                grid[y+yy][x+xx]='.'
        return True
    add_room(1,1,6,5,'rectangle')
    if mythic:add_room(26,17,11,10,'octagon')
    shapes={
        'Crypt of Embers':('rectangle','ell','octagon'),
        'Glacial Catacombs':('ell','rectangle','rectangle'),
        'Scholastic Undercroft':('cross','rectangle','octagon'),
        'Serpent Cistern':('ell','cross','octagon'),
        'Veiled Archive':('cross','octagon','ell'),
        'Silver Ossuary':('rectangle','ell','cross'),
        'Obsidian Halls':('octagon','cross','rectangle'),
    }.get(theme,('rectangle','cross','octagon','ell'))
    # Large halls and compact side cells occupy different positions every seed.
    for attempt in range(250):
        if len(rooms)>=10:break
        if attempt<55:
            w,h=rng.randint(7,11),rng.randint(6,9)
        else:
            w,h=rng.randint(4,8),rng.randint(4,7)
        add_room(rng.randint(1,width-w-1),rng.randint(1,height-h-1),w,h,rng.choice(shapes))
    centers=[(x+w//2,y+h//2) for x,y,w,h,_ in rooms]
    # Minimum spanning tree ensures every chamber is reachable.
    edges=sorted((abs(ax-bx)+abs(ay-by)+rng.random()*4,a,b)
                 for a,(ax,ay) in enumerate(centers)
                 for b,(bx,by) in enumerate(centers) if a<b)
    groups=list(range(len(rooms)));chosen=[];alternate=[]
    for _,a,b in edges:
        if groups[a]!=groups[b]:
            old,new=groups[b],groups[a]
            groups=[new if group==old else group for group in groups]
            chosen.append((a,b))
        else:alternate.append((a,b))
    # A few nearby connections create loops without turning every route into a shortcut.
    extras=alternate[:min(3,len(alternate))]
    wide=theme in ('Scholastic Undercroft','Serpent Cistern','Veiled Archive')
    def carve(x,y):
        if 0<x<width-1 and 0<y<height-1:grid[y][x]='.'
    for a,b in chosen+extras:
        x,y=centers[a];tx,ty=centers[b]
        # Staggered three-leg passages and mixed corridor widths.
        if rng.random()<.5:
            mid=rng.randint(min(x,tx),max(x,tx))
            points=((x,y),(mid,y),(mid,ty),(tx,ty))
        else:
            mid=rng.randint(min(y,ty),max(y,ty))
            points=((x,y),(x,mid),(tx,mid),(tx,ty))
        breadth=2 if wide and rng.random()<.7 else 1
        for (ax,ay),(bx,by) in zip(points,points[1:]):
            for yy in range(min(ay,by),max(ay,by)+1):
                for xx in range(min(ax,bx),max(ax,bx)+1):
                    carve(xx,yy)
                    if breadth==2:carve(xx+(ax==bx),yy+(ay==by and ax!=bx))
    # Dead-end niches and short side passages give treasure places to hide.
    candidates=[(x,y) for y in range(2,height-2) for x in range(2,width-2)
                if grid[y][x]=='#' and sum(grid[y+dy][x+dx]=='.' for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))==1]
    rng.shuffle(candidates)
    for x,y in candidates[:min(18,len(candidates))]:carve(x,y)
    return [''.join(row) for row in grid]

def cave_dungeon(seed,theme,mythic=False):
    """Original 2D noise caves with winding channels, ruins and reachable pockets."""
    rng=random.Random(seed)
    width,height=45,33
    grid=[['#']*width for _ in range(height)]
    directions=((1,0),(-1,0),(0,1),(0,-1))

    def value_noise(scale):
        # Smoothed random lattice sampled continuously across the tile grid.
        cols,rows=width//scale+3,height//scale+3
        lattice=[[rng.uniform(-1,1) for _ in range(cols)] for _ in range(rows)]
        def sample(x,y):
            x=max(0,min(width,x))/scale
            y=max(0,min(height,y))/scale
            ix,iy=int(x),int(y)
            tx,ty=x-ix,y-iy
            tx=tx*tx*(3-2*tx);ty=ty*ty*(3-2*ty)
            top=lattice[iy][ix]*(1-tx)+lattice[iy][ix+1]*tx
            bottom=lattice[iy+1][ix]*(1-tx)+lattice[iy+1][ix+1]*tx
            return top*(1-ty)+bottom*ty
        return sample

    cavern,boulder,detail,warp_x,warp_y,ridge=value_noise(9),value_noise(5),value_noise(3),value_noise(8),value_noise(8),value_noise(7)
    broad=theme in ('Serpent Cistern','Obsidian Halls','Glacial Catacombs')
    field=[]
    for y in range(1,height-1):
        for x in range(1,width-1):
            px,py=x+3*warp_x(x,y),y+3*warp_y(x,y)
            density=.65*cavern(px,py)+.25*boulder(px,py)+.10*detail(x,y)
            channel=abs(ridge(px,py))
            # Noise contours create long sinuous tunnels between larger cavities.
            field.append((density,x,y))
            if channel<(.085 if broad else .07):grid[y][x]='.'
    # Quantile target bounds the area even when a particular seed has unusual noise.
    field.sort(reverse=True)
    fraction=.31 if broad else .27
    for _,x,y in field[:round(len(field)*fraction)]:grid[y][x]='.'

    def carve(x,y):
        if 0<x<width-1 and 0<y<height-1:grid[y][x]='.'
    # The expedition begins inside a built entrance; caves open beyond it.
    for y in range(1,6):
        for x in range(1,7):carve(x,y)
    # Built crypt halls are embedded in the cave system, with regional density.
    ruin_count=3 if theme in ('Scholastic Undercroft','Veiled Archive','Silver Ossuary','Crypt of Embers') else 1
    for index in range(ruin_count):
        w,h=rng.randint(5,9),rng.randint(4,6)
        x,y=rng.randint(8,width-w-2),rng.randint(3,height-h-2)
        for yy in range(y,y+h):
            for xx in range(x,x+w):carve(xx,yy)
    if mythic:
        # Reserve a large cavern with softened corners and a clear central arena.
        for y in range(19,31):
            for x in range(30,43):
                if ((x in (30,42)) and (y in (19,30))):continue
                carve(x,y)

    def components():
        unseen={(x,y) for y in range(1,height-1) for x in range(1,width-1) if grid[y][x]=='.'}
        groups=[]
        while unseen:
            start=min(unseen);unseen.remove(start);group={start};stack=[start]
            while stack:
                x,y=stack.pop()
                for dx,dy in directions:
                    point=x+dx,y+dy
                    if point in unseen:
                        unseen.remove(point);group.add(point);stack.append(point)
            groups.append(group)
        return groups

    groups=components()
    # Tiny isolated specks are solid rock; meaningful pockets become explorable.
    for group in groups:
        if len(group)<9 and (2,2) not in group:
            for x,y in group:grid[y][x]='#'
    groups=components()
    connected=next(group for group in groups if (2,2) in group)
    remaining=[group for group in groups if group is not connected]
    # Closest wall crossings keep travel organic and guarantee every cave is reachable.
    while remaining:
        boundary=lambda group: sorted((x,y) for x,y in group
                                      if any(grid[y+dy][x+dx]=='#' for dx,dy in directions))
        left=boundary(connected)
        best=None
        for index,group in enumerate(remaining):
            right=boundary(group)
            for ax,ay in left:
                for bx,by in right:
                    distance=abs(ax-bx)+abs(ay-by)
                    candidate=(distance,index,ax,ay,bx,by)
                    if best is None or candidate<best:best=candidate
        _,index,x,y,tx,ty=best
        # Alternate axes while approaching the destination, creating stepped bends.
        while (x,y)!=(tx,ty):
            if x!=tx and (y==ty or rng.random()<.5):x+=1 if tx>x else -1
            else:y+=1 if ty>y else -1
            carve(x,y)
            connected.add((x,y))
        connected.update(remaining.pop(index))
    # Wandering tunnel walkers create curved side branches and variable-width
    # passages. Every walker starts on the connected floor and rasterizes each step.
    for index in range(4):
        x,y=rng.choice(sorted(connected));px,py=float(x),float(y)
        heading=rng.uniform(0,math.tau)
        for step in range(rng.randint(12,24)):
            heading+=rng.uniform(-.55,.55)
            nx,ny=px+math.cos(heading),py+math.sin(heading)
            if not (2<=nx<width-2 and 2<=ny<height-2):
                heading+=math.pi*.75
                continue
            tx,ty=round(nx),round(ny)
            carve(tx,y);carve(tx,ty)
            connected.update(((tx,y),(tx,ty)))
            if step%5==0 and rng.random()<.65:
                for dx,dy in directions:carve(tx+dx,ty+dy)
            px,py=nx,ny;x,y=tx,ty
    # Open a small number of rock bridges to create alternative traversal routes.
    # Each bridge connects two existing cave cells across a short wall segment.
    shortcuts=[]
    for y in range(2,height-2):
        for x in range(2,width-2):
            if grid[y][x]!='.':continue
            for dx,dy in ((1,0),(0,1)):
                for length in range(1,8):
                    xx,yy=x+dx*length,y+dy*length
                    if not (1<=xx<width-1 and 1<=yy<height-1):break
                    if grid[yy][xx]=='.':
                        if length>=4:shortcuts.append((x,y,dx,dy,length))
                        break
    rng.shuffle(shortcuts)
    opened=0
    for x,y,dx,dy,length in shortcuts:
        if any(grid[y+dy*n][x+dx*n]!='#' for n in range(1,length)):continue
        for n in range(1,length):carve(x+dx*n,y+dy*n)
        opened+=1
        if opened==3:break
    return [''.join(row) for row in grid]

LAYOUT_NAMES={9:'Dungeon',10:'Dungeon',11:'Cave',12:'Cave',13:'Labyrinth',14:'Labyrinth',15:'Pit',16:'Pit',17:'Stronghold',18:'Stronghold',19:'Catacombs',20:'Catacombs'}

def layout_name(version):
    return LAYOUT_NAMES.get(version,'Cave' if version in (7,8) else 'Dungeon')

def labyrinth_dungeon(seed,mythic=False):
    """A seeded maze with dead ends, crossroads, loops and occasional rooms."""
    rng=random.Random(seed)
    width,height=39,29
    grid=[['#']*width for _ in range(height)]
    stack=[(1,1)];grid[1][1]='.'
    while stack:
        x,y=stack[-1]
        options=[(x+dx,y+dy) for dx,dy in ((2,0),(-2,0),(0,2),(0,-2))
                 if 0<x+dx<width-1 and 0<y+dy<height-1 and grid[y+dy][x+dx]=='#']
        if not options:stack.pop();continue
        nx,ny=rng.choice(options)
        grid[(y+ny)//2][(x+nx)//2]=grid[ny][nx]='.'
        stack.append((nx,ny))
    # Add loops and a few recognizable landmarks without flattening the maze.
    candidates=[(x,y) for y in range(1,height-1) for x in range(1,width-1)
                if grid[y][x]=='#' and (grid[y][x-1]==grid[y][x+1]=='.' or grid[y-1][x]==grid[y+1][x]=='.')]
    rng.shuffle(candidates)
    for x,y in candidates[:18]:grid[y][x]='.'
    for x,y,w,h in [(1,1,6,5),*( (rng.randrange(7,29,2),rng.randrange(3,19,2),3,3) for _ in range(4))]:
        for yy in range(y,y+h):
            for xx in range(x,x+w):grid[yy][xx]='.'
    if mythic:
        for y in range(17,27):
            for x in range(26,37):grid[y][x]='.'
    return [''.join(row) for row in grid]

def pit_dungeon(seed,mythic=False):
    """A chasm complex. O is open void; walkable bridges remain connected."""
    rng=random.Random(seed)
    width,height=39,29
    grid=[['#']*width for _ in range(height)]
    def floor(x1,y1,x2,y2):
        for y in range(y1,y2):
            for x in range(x1,x2):grid[y][x]='.'
    # Entry, winding approach and a perimeter walkway around the open chasm.
    floor(1,1,7,6);floor(5,3,12,5);floor(10,3,12,9)
    floor(10,7,37,27)
    for y in range(9,25):
        for x in range(12,35):grid[y][x]='O'
    # Two crossing bridges with different positions and widths each seed.
    bridge_y=rng.randint(12,16);bridge_x=rng.randint(20,26)
    floor(10,bridge_y,37,bridge_y+2);floor(bridge_x,7,bridge_x+2,27)
    lower_y=rng.randint(20,22);floor(10,lower_y,bridge_x+2,lower_y+1)
    # Platforms, connected to the main bridges, provide combat and loot pockets.
    floor(bridge_x-2,bridge_y-2,bridge_x+4,bridge_y+4)
    floor(12,9,16,13);floor(31,21,37,27)
    # Variable overhangs make the chasm outline and flank routes distinct.
    pier_y=rng.randint(17,19);floor(12,pier_y,12+rng.randint(2,6),pier_y+2)
    pier_x=rng.randint(17,22);floor(pier_x,9,pier_x+2,9+rng.randint(2,4))
    floor(35,7,38,11)
    if mythic:floor(27,17,37,27)
    return [''.join(row) for row in grid]

def stronghold_dungeon(seed,mythic=False):
    """Fortified galleries surrounding a central court; gate positions vary."""
    rng=random.Random(seed);w,h=45,33;grid=[['#']*w for _ in range(h)]
    def floor(x1,y1,x2,y2):
        for y in range(y1,y2):
            for x in range(x1,x2):grid[y][x]='.'
    floor(1,1,7,6);floor(5,3,12,6)
    # Ring galleries and connecting entrance.
    floor(10,4,42,7);floor(10,4,13,30);floor(39,4,42,30);floor(10,27,42,30)
    floor(17,11,35,25)
    # Gates opening into the courtyard through randomized outer wall locations.
    gx=rng.randint(20,29);gy=rng.randint(13,21)
    floor(gx,6,gx+2,12);floor(gx+3,24,gx+5,28)
    floor(12,gy,18,gy+2);floor(34,gy-2,40,gy)
    # Four guard halls remain physically connected to the main watch galleries.
    for x,y in ((13,7),(29,7),(13,23),(29,23)):
        rw=rng.randint(4,7);rh=rng.randint(3,4)
        floor(x,y,x+rw,y+rh)
    # Upper galleries touch the north ring; lower galleries touch the south ring.
    for x in (14,32):floor(x,6,x+1,11);floor(x,24,x+1,28)
    if mythic:floor(22,14,34,24)
    return [''.join(row) for row in grid]

def catacomb_dungeon(seed,mythic=False):
    """Long tomb galleries with alternating alcoves, crosscuts and crypt chambers."""
    rng=random.Random(seed);w,h=45,33;grid=[['#']*w for _ in range(h)]
    def floor(x1,y1,x2,y2):
        for y in range(y1,y2):
            for x in range(x1,x2):grid[y][x]='.'
    floor(1,1,7,6)
    galleries=[6,14+rng.randrange(-1,2),22+rng.randrange(-1,2),30+rng.randrange(-1,2),38]
    for x in galleries:
        floor(x,4,x+2,30)
        for y in range(6,28,4):
            width=rng.randint(2,4);side=rng.choice((-1,1))
            if side<0:floor(x-width,y,x+1,y+2)
            else:floor(x+1,y,x+2+width,y+2)
    for a,b in zip(galleries,galleries[1:]):
        y=rng.choice((7,12,17,22,27));floor(a,y,b+2,y+2)
        y2=rng.choice((5,10,15,20,25));floor(a,y2,b+2,y2+1)
    floor(5,3,8,6)
    if mythic:floor(29,19,43,30)
    return [''.join(row) for row in grid]

def item(cls, material='Iron', kind=None):
    return dict(id=uuid.uuid4().hex,kind=kind or CLASSES[cls][3],material=material,
                ep=0,durability=MATERIALS[material][1],trim='Bronze',palette='Ash',
                heraldry='None',enchant='None',guard='Cross',grip='Leather',finish='Matte')
def value(i): return 5+MATERIALS[i['material']][0]+i['ep']//5
def capacity(p): return 12+p['pack']*6
def spell(runes):
    if not isinstance(runes,list) or not 1<=len(runes)<=4 or any(r not in RUNES for r in runes):
        raise ValueError('Choose one to four known runes')
    return sum(RUNES[r][0] for r in runes),sum(RUNES[r][1] for r in runes)

# Class powers use only bounded server-side effects.
POWERS = {
    'Warrior': ('Shield Bash', 'stamina', 25, 6, 'stun', 24),
    'Berserker': ('Blood Fury', 'stamina', 30, 9, 'rage', 0),
    'Paladin': ('Radiant Oath', 'mana', 30, 10, 'ward', 0),
    'Rogue': ('Shadowstep', 'stamina', 28, 7, 'dash', 36),
    'Ranger': ('Piercing Arrow', 'stamina', 25, 6, 'pierce', 42),
    'Wizard': ('Glacial Sigil', 'mana', 35, 7, 'frost', 40),
    'Sorcerer': ('Wildfire', 'mana', 40, 8, 'burst', 42),
    'Warlock': ('Life Siphon', 'mana', 25, 8, 'drain', 30),
    'Cleric': ('Restoration', 'mana', 35, 12, 'heal', 42),
    'Necromancer': ('Grave Touch', 'mana', 30, 8, 'drain', 35),
    'Summoner': ('Astral Familiar', 'mana', 40, 12, 'summon', 24),
    'Druid': ('Thornbind', 'mana', 30, 8, 'frost', 30),
    'Monk': ('Iron Palm', 'stamina', 25, 5, 'stun', 36),
    'Spellsword': ('Arcane Edge', 'mana', 25, 6, 'pierce', 38),
}
FORMS = {'Bolt':(1,1,7,1), 'Cone':(.65,1.25,3.5,3), 'Nova':(.55,1.5,2.6,5)}
MODIFIERS = {'None':(1,1),'Focus':(1.3,1.3),'Lingering':(.85,1.25),'Efficient':(.85,.72),'Quickening':(.90,1.15)}
WEAPONS = {
    'Sword':(24,1.8,12,.19,.65), 'Short Sword':(20,1.55,9,.14,.48), 'Axe':(32,1.8,19,.34,.9),
    'Mace':(26,1.7,15,.27,.75),'Dagger':(17,1.3,8,.11,.38),
    'Bow':(22,8,15,.32,.9),'Staff':(19,2.2,11,.22,.65),
    'Scepter':(18,1.7,10,.17,.55),'Gauntlets':(20,1.4,9,.12,.42),
}
RUNE_LINKS={
    'Direct':(1,1,0,1),
    'Amplify':(1.16,1.20,0,1.08),
    'Recycle':(.92,.80,0,.96),
    'Fork':(.85,1.12,1,1.06),
    'Resonance':(1.12,.91,0,1),
}

def normalize_links(runes,links=None):
    if links is None or links==[]:return ['Direct']*(len(runes)-1)
    if not isinstance(links,list) or len(links)!=len(runes)-1 or any(link not in RUNE_LINKS for link in links):
        raise ValueError('Connect each adjacent ring with one valid link')
    for i,link in enumerate(links):
        if link=='Resonance' and runes[i]!=runes[i+1]:raise ValueError('Resonance requires matching adjacent runes')
    return list(links)

def compile_spell(runes, form='Bolt', modifier='None', links=None):
    damage,cost=spell(runes)
    if form not in FORMS or modifier not in MODIFIERS:
        raise ValueError('Unknown spell form or modifier')
    scale,energy,reach,targets=FORMS[form]
    strength,extra=MODIFIERS[modifier]
    links=normalize_links(runes,links);timing=1
    for link in links:
        power,energy_factor,extra_targets,cast_factor=RUNE_LINKS[link]
        strength*=power;extra*=energy_factor;targets=min(6,targets+extra_targets);timing*=cast_factor
    signature=':'.join([form,modifier,*runes])
    if any(link!='Direct' for link in links):signature+=':'+','.join(links)
    return dict(damage=round(damage*scale*strength),cost=math.ceil(cost*energy*extra),
                range=reach,targets=targets,angle=math.pi if form=='Nova' else .75 if form=='Cone' else .35,
                cast_time=(.12 if modifier=='Quickening' else .22+.04*(len(runes)-1))*timing,
                recovery=(.54 if modifier=='Quickening' else .75+.07*(len(runes)-1))*timing,
                form=form,modifier=modifier,element=runes[0],signature=signature,links=links)

# Recipes are shared by NPC stations and specialist work orders.
RECIPES = {
    'Steel': ('Smithing', {'ore': 2, 'coal': 1}, 3),
    'Silver': ('Smithing', {'silver': 2, 'coal': 1}, 4),
    'Obsidian': ('Smithing', {'obsidian': 3, 'coal': 1}, 6),
    'Enchant': ('Enchanting', {'essence': 2, 'crystal': 1}, 3),
    'Potion': ('Alchemy', {'herb': 2, 'essence': 1}, 2),
    'Pack': ('Tailoring', {'hide': 3, 'fiber': 2}, 4),
    'Bag': ('Tailoring', {'hide': 3, 'fiber': 2, 'essence': 3}, 8),
    'Repair': ('Smithing', {'ore': 1}, 1),
    'Greater Potion': ('Alchemy', {'herb': 3, 'essence': 2}, 5),
    'Frost Ward': ('Enchanting', {'crystal': 2, 'essence': 2}, 5),
    'Rune Research': ('Runecrafting', {'crystal': 2, 'essence': 1}, 4),
}
RESOURCE_NAMES=('ore','coal','silver','obsidian','essence','crystal','herb','hide','fiber')
DISCOVERABLE_RUNES={'Void':(31,24),'Radiance':(23,16)}
RUNES.update(DISCOVERABLE_RUNES)

def recipe_cost(recipe, profession, skill):
    specialty, ingredients, fallback=RECIPES[recipe]
    cost=dict(ingredients)
    if profession==specialty:
        first=next(iter(cost));cost[first]=max(1,cost[first]-1-skill//15)
        fallback=max(1,fallback-1)
    return cost,fallback

# Original oversized fantasy greatsword, a rare heavy equipment archetype.
WEAPONS['Greatsword']=(45,2.5,28,.48,1.2)
WEAPONS['Warhammer']=(43,2.6,30,.50,1.35)
RECIPES['Greatsword']=('Smithing',{'ore':4,'coal':2,'obsidian':1},10)
RECIPES['Warhammer']=('Smithing',{'ore':4,'coal':2,'silver':1},10)
PALETTES={
    'Ash':('#8a857e','#9e8054'),'Crimson':('#98282d','#ddbd72'),'Azure':('#243d82','#d1a74e'),
    'Verdant':('#365c35','#bc9452'),'Ivory':('#eee3c8','#555b66'),'Silver Ward':('#69252a','#c9ced6'),
    'Golden Court':('#76262c','#d7b05a'),'Black Iron':('#35343b','#777780'),'Forest Watch':('#344c2e','#ab8652'),
}

CIRCLE_THRESHOLDS=(0,4,12,25)
FORM_RANK={'Bolt':1,'Cone':2,'Nova':3}

def starter_grimoire():
    return {str(i+1):dict(runes=[rune],form='Bolt',modifier='None') for i,rune in enumerate(('Flame','Frost','Light'))}

def circle_rank(uses):
    return sum(uses>=threshold for threshold in CIRCLE_THRESHOLDS)

def validate_circle(p,runes,form,modifier,links=None):
    compiled=compile_spell(runes,form,modifier,links)
    if not p['circle_open']: raise ValueError('Complete your first wave to unlock the spell circle')
    if len(runes)>p['circle_rank']: raise ValueError('Unlock another ring through successful casts')
    if FORM_RANK[form]>p['circle_rank']: raise ValueError('This form needs more rings')
    if modifier!='None' and p['circle_rank']<2: raise ValueError('Modifiers require the second ring')
    if any(link in ('Fork','Resonance') for link in compiled['links']) and p['circle_rank']<3:raise ValueError('Advanced links require the third ring')
    if any(rune not in p['known_runes'] for rune in runes): raise ValueError('Discover that rune through research first')
    return compiled

def study_cast(p):
    p['circle_uses']+=1
    if p['circle_open']:
        previous=p['circle_rank'];p['circle_rank']=circle_rank(p['circle_uses'])
        if p['circle_rank']>previous:p['notice']='Spell circle expanded to ring '+str(p['circle_rank'])

# Fantasy game actions are abstract timing and resource profiles.
MARTIAL_MOVES={
    'Quick Strike':(.72,.70,.70,0,1,None),
    'Power Strike':(1.45,1.50,1.35,0,1,None),
    'Guard Break':(.95,1.2,1.0,.1,1,'stun'),
    'Sweep':(.72,1.40,1.10,.2,3,None),
    'Focus Strike':(1.12,.95,1.15,.3,1,None),
    'Counter':(1.35,1.10,.85,.1,1,None),
    'Flow Strike':(.80,.55,.8,.1,1,None),
    'Arcane Palm':(1.08,1.05,.95,.25,1,'frost'),
}
AUGMENTS=('None','Stonehide','Quickstep','Emberheart')
STYLE_CONDITIONS=('Always','After parry','After evade','Low stamina','Target staggered')

def normalize_style_conditions(moves,conditions=None):
    if conditions is None or conditions==[]:return ['Always']*len(moves)
    if not isinstance(conditions,list) or len(conditions)!=len(moves) or any(c not in STYLE_CONDITIONS for c in conditions):
        raise ValueError('Choose one trained condition for each move')
    return list(conditions)

def martial_slots(hits):
    return 2+(hits>=6)+(hits>=15)

def validate_style(player,moves,augment,conditions=None,browser=False):
    if not player['training_open']: raise ValueError('Complete your first wave to unlock style training')
    if not isinstance(moves,list) or not 1<=len(moves)<=martial_slots(player['martial_hits']) or any(move not in MARTIAL_MOVES for move in moves):
        raise ValueError('Choose trained moves within your style slot limit')
    normalize_style_conditions(moves,conditions)
    if augment not in AUGMENTS: raise ValueError('Unknown augmentation')
    if augment!='None' and augment!=player['augmentation'] and augment not in player.get('unlocked_augments',[]):
        if player['level']<3 or player['gold' if browser else 'materials']<(40 if browser else 4):raise ValueError('Augmentation requires level 3 and '+('40 gold' if browser else 'four materials'))

# Game-defined modular equipment choices. Defaults preserve earlier balance.
COMPONENTS={
    'weapon':{
        'profile':{'Balanced':(1,1,1),'Light':(.9,.85,.85),'Heavy':(1.15,1.2,1.15)},
        'balance':{'Neutral':(1,1,1),'Quick':(.95,1,.92),'Guarded':(1,.95,1.05)},
        'pommel':{'Plain':(1,1,1),'Weighted':(1.06,1.06,1.04),'Decorated':(1,1,1)},
    },
    'armor':{
        'chest':{'Balanced':(1,1),'Light':(1.1,1.06),'Reinforced':(.88,.94)},
        'pauldrons':{'Balanced':(1,1),'Light':(1.04,1.02),'Reinforced':(.95,.98)},
        'greaves':{'Balanced':(1,1),'Light':(1.04,1.04),'Reinforced':(.95,.97)},
    }
}

def equipment_components(gear,slot):
    return {name:gear.get('components',{}).get(name,next(iter(choices))) for name,choices in COMPONENTS[slot].items()}

def component_factors(gear,slot):
    result=[1.0]*(3 if slot=='weapon' else 2)
    for name,value in equipment_components(gear,slot).items():
        factors=COMPONENTS[slot][name][value]
        result=[a*b for a,b in zip(result,factors)]
    if slot=='weapon':
        power,_,timing=TEMPER_PROFILES.get(gear.get('temper','Balanced'),TEMPER_PROFILES['Balanced'])
        result[0]*=power;result[2]*=timing
    return result

# Bounded fantasy crafting choices.
TEMPER_PROFILES={'Balanced':(1,1,1),'Keen':(1.12,.97,.95),'Enduring':(.94,1.18,1),'Swift':(.93,.94,.88)}
BREW_PAIRS={
    ('essence','herb'):('potion','Calm'),
    ('crystal','essence'):('mana_tonic','Pulse'),
    ('fiber','herb'):('stamina_tonic','Bright'),
    ('crystal','herb'):('cleansing_tonic','Calm'),
}
BREW_METHODS=('Calm','Pulse','Bright')
WORDS_WEAPON=('Ember','Frost Ward','Storm','Focus')
WORDS_ARMOR=('Ward','Resolve','Flow')
WORD_MODIFIERS=('Balanced','Potent','Efficient','Stable')

def brew_result(ingredients,method):
    if not isinstance(ingredients,list) or len(ingredients)!=2 or any(x not in RESOURCE_NAMES for x in ingredients) or method not in BREW_METHODS:
        raise ValueError('Choose two magical ingredients and a mixing rhythm')
    pair=BREW_PAIRS.get(tuple(sorted(ingredients)))
    if pair is None:raise ValueError('These glyph reagents do not form a stable infusion')
    tonic,ideal=pair
    return ('greater_potion',1) if tonic=='potion' and method==ideal else (tonic,2 if method==ideal and tonic!='potion' else 1)

def word_power(gear):
    return 1.3 if gear.get('word_modifier')=='Potent' else .85 if gear.get('word_modifier')=='Efficient' else 1
