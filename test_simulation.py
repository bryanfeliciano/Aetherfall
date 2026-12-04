"""Deterministic simulation and sanctuary transaction checks."""
import os, tempfile, unittest, time
temp=tempfile.TemporaryDirectory()
os.environ['AETHER_DB']=temp.name+'/simulation.db'
import server as s
class Simulation(unittest.TestCase):
    def test_combat_and_economy(self):
        r=s.new_room();p=s.new_player({'cls':'Warrior'},'a');q=s.new_player({'cls':'Wizard'},'b');r['players']={'a':p,'b':q}
        s.persist('a',p);s.persist('b',q)
        r['safe']=False;r['wave']=3
        e=dict(id=1,x=3.4,y=2.5,a=0,hp=10,maxhp=10,kind='Skeleton',windup=0,next=0,learn={})
        r['enemies']=[e];p['strike']=dict(at=0,aim=0,damage=40,range=2,signature='Slash')
        s.hit(r,'a',p,time.monotonic());self.assertFalse(r['enemies']);self.assertEqual(p['weapon']['ep'],2);self.assertEqual(len(p['items']),1)
        s.update(r,time.monotonic(),.05);self.assertTrue(r['safe'])
        p['materials']=20
        s.sanctuary('craft',{'value':'Steel'},'a',p,r);self.assertEqual(p['weapon']['material'],'Steel')
        s.sanctuary('craft',{'value':'Bag'},'a',p,r);self.assertEqual(s.capacity(p),24)
        s.sanctuary('appearance',{'slot':'armor','palette':'Azure'},'a',p,r);self.assertEqual(p['armor']['palette'],'Azure')
        i=p['items'][0];s.sanctuary('list',{'item':i['id'],'price':5},'a',p,r);self.assertFalse(p['items'])
        s.save('b',10);s.sanctuary('buy',{'item':i['id']},'b',q,r);self.assertEqual(q['items'][0]['id'],i['id'])
        self.assertEqual(s.bank('a'),5);self.assertEqual(s.bank('b'),5)
        with self.assertRaises(ValueError):s.sanctuary('buy',{'item':i['id']},'b',q,r)
        s.death('a',p,r);self.assertEqual(p['generation'],2);self.assertIsNotNone(p['relic'])
        row=s.db.execute("SELECT id FROM archive WHERE kind='Echo'").fetchone()
        s.sanctuary('recover',{'id':row[0]},'b',q,r);self.assertNotEqual(q['items'][-1]['id'],p['relic']['item']['id'])
        with self.assertRaises(ValueError):s.sanctuary('recover',{'id':row[0]},'b',q,r)
        s.db.commit()
    def test_boss_learning_and_parry(self):
        r=s.new_room();p=s.new_player({},'c');r['players']={'c':p};r['wave']=2;s.spawn(r)
        self.assertEqual(r['enemies'][0]['kind'],'Warden')
        e=r['enemies'][0];e.update(x=3.4,y=2.5,hp=100)
        r['enemies']=[e]
        for _ in range(2):
            p['strike']=dict(at=0,aim=0,damage=20,range=2,signature='Slash');s.hit(r,'c',p,time.monotonic())
        self.assertEqual(e['hp'],63)
        now=time.monotonic();p.update(guard=True,guard_at=now,hp=100);e['windup']=now-.1
        s.update(r,now,.05);self.assertEqual(p['hp'],100);self.assertEqual(p['notice'],'Parry!')
        p['hp']=0;s.update(r,now,.05);self.assertTrue(r['wipe']);self.assertTrue(r['safe'])

class AdvancedCombat(unittest.TestCase):
    def make(self,cls='Wizard'):
        r=s.new_room();p=s.new_player({'cls':cls},s.uuid.uuid4().hex);r['players']={'hero':p};r['safe']=False
        return r,p
    def test_spell_forms_and_status(self):
        r,p=self.make()
        p.update(runes=['Frost','Storm'],spell_form='Cone',spell_modifier='Focus',a=0)
        now=time.monotonic()
        enemies=[]
        for i in range(4):
            enemies.append(dict(id=i,x=3.2+i*.15,y=2.5,a=0,hp=100,maxhp=100,kind='Skeleton',windup=0,next=0,learn={}))
        r['enemies']=enemies
        s.combat_action('spell',p,r,now)
        self.assertEqual(p['strike']['targets'],3)
        self.assertLess(p['mana'],p['maxmana'])
        s.hit(r,'hero',p,now+.3)
        self.assertEqual(sum(e['hp']<100 for e in enemies),3)
        self.assertEqual(sum('slow_until' in e for e in enemies),3)
        self.assertEqual(p['mastery']['Cone:Focus:Frost:Storm'],3)
        self.assertEqual(p['circle_uses'],1)
        with self.assertRaises(ValueError):s.compile_spell(['Flame'],'Unbounded','None')
    def test_powers_and_cooldown(self):
        r,p=self.make('Cleric');ally=s.new_player({'cls':'Warrior'},'ally')
        r['players']['ally']=ally;ally['hp']=10;p['hp']=30
        now=time.monotonic()
        s.combat_action('power',p,r,now)
        self.assertEqual(ally['hp'],52);self.assertEqual(p['hp'],72)
        mana=p['mana'];s.combat_action('power',p,r,now+1);self.assertEqual(p['mana'],mana)
        p['secondary']='Paladin';s.combat_action('secondary_power',p,r,now+1)
        self.assertGreater(ally['ward_until'],now+1)
        for cls in s.CLASSES:
            room,hero=self.make(cls);s.combat_action('power',hero,room,now)
            self.assertGreater(hero['power_at'],now,cls)
    def test_weapon_and_dodge(self):
        r,p=self.make('Rogue');now=time.monotonic();p['a']=0
        s.combat_action('attack',p,r,now);self.assertEqual(p['strike']['range'],1.3)
        self.assertEqual(p['weapon']['durability'],29)
        s.hit(r,'hero',p,now+1)
        before=p['x'];s.combat_action('dodge',p,r,now+2)
        self.assertLess(p['x'],before);self.assertTrue(s.clear(r,p['x'],p['y']))
    def test_legacy_profile_defaults(self):
        r,p=self.make()
        s.persist('legacy',p)
        old=s.profile('legacy')
        for key in ['spell_form','spell_modifier','mastery','potions']:old.pop(key)
        s.db.execute('UPDATE profiles SET data=? WHERE token=?',(s.json.dumps(old),'legacy'))
        restored=s.new_player({},'legacy')
        self.assertEqual(restored['spell_form'],'Bolt');self.assertEqual(restored['potions'],0)
    def test_enemy_roster(self):
        r,p=self.make();r['wave']=3;s.spawn(r)
        self.assertIn('Archer',[e['kind'] for e in r['enemies']])
        self.assertIn('Sentinel',[e['kind'] for e in r['enemies']])



class CraftAndAttack(unittest.TestCase):
    def test_attack_after_bash_and_buffer(self):
        r=s.new_room();p=s.new_player({'cls':'Warrior'},'buffer-test');r['players']={'hero':p};r['safe']=False
        r['enemies']=[dict(id=0,x=3.4,y=2.5,a=0,hp=150,maxhp=150,kind='Skeleton',windup=0,next=0,learn={})]
        now=time.monotonic()
        s.combat_action('power',p,r,now)
        s.combat_action('attack',p,r,now+.05)
        self.assertTrue(p['queued_attack'])
        s.update(r,now+.3,.05)
        self.assertEqual(r['enemies'][0]['hp'],126)
        s.update(r,now+.6,.05)
        self.assertFalse(p['queued_attack']);self.assertEqual(p['animation'],'attack')
        s.update(r,now+.9,.05)
        self.assertEqual(r['enemies'][0]['hp'],102)
        self.assertEqual(p['weapon']['durability'],29)
        self.assertIn('damage',p['attack_feedback'])
    def test_specialist_order_and_recovery(self):
        r=s.new_room();buyer=s.new_player({'cls':'Warrior'},'buyer');smith=s.new_player({'cls':'Wizard'},'smith')
        r['players']={'buyer':buyer,'smith':smith}
        buyer['resources'].update(ore=4,coal=2)
        s.sanctuary('order',{'value':'Steel','slot':'armor'},'buyer',buyer,r)
        self.assertEqual(buyer['resources']['ore'],3)
        order=r['orders'][0]['id']
        self.assertEqual(buyer['order_escrow'],{'ore':1,'coal':1})
        with self.assertRaises(ValueError): s.sanctuary('fulfill_order',{'id':order},'buyer',buyer,r)
        smith['profession']='Alchemy'
        with self.assertRaises(ValueError): s.sanctuary('fulfill_order',{'id':order},'smith',smith,r)
        smith['profession']='Smithing'
        s.sanctuary('fulfill_order',{'id':order},'smith',smith,r)
        self.assertEqual(buyer['armor']['material'],'Steel')
        self.assertEqual(smith['profession_levels']['Smithing'],1)
        self.assertEqual(buyer['order_escrow'],{})
        with self.assertRaises(ValueError): s.sanctuary('fulfill_order',{'id':order},'smith',smith,r)
        s.sanctuary('order',{'value':'Steel'},'buyer',buyer,r)
        s.db.commit()
        restored=s.new_player({},'buyer')
        self.assertEqual(restored['resources']['ore'],3);self.assertEqual(restored['order_escrow'],{})
        s.refund_orders(r,buyer);self.assertEqual(buyer['resources']['ore'],3)
    def test_crafting_and_rune_research(self):
        r=s.new_room();p=s.new_player({},'crafter');p['materials']=30;p['circle_open']=True
        with self.assertRaises(ValueError):s.sanctuary('spellbook',{'runes':['Void']},'crafter',p,r)
        p['profession']='Runecrafting'
        s.sanctuary('craft',{'value':'Rune Research'},'crafter',p,r)
        self.assertIn('Void',p['known_runes'])
        s.sanctuary('spellbook',{'runes':['Void'],'form':'Bolt'},'crafter',p,r)
        s.sanctuary('craft',{'value':'Potion'},'crafter',p,r)
        s.sanctuary('craft',{'value':'Greater Potion'},'crafter',p,r)
        self.assertEqual((p['potions'],p['greater_potions']),(1,1))
        p['profession']='Smithing';p['resources'].update(ore=2,coal=1)
        total=p['materials'];s.sanctuary('craft',{'value':'Steel'},'crafter',p,r)
        self.assertEqual(p['resources']['ore'],1);self.assertEqual(p['materials'],total)
        self.assertEqual(p['profession_levels']['Smithing'],1)



class ExpeditionAndLegacy(unittest.TestCase):
    def test_checkpoint_and_floor(self):
        r=s.new_room();p=s.new_player({},'checkpoint-hero');r['players']={'checkpoint-hero':p}
        r['cleared']=3;r['wave']=3;old=r['seed']
        s.spawn(r)
        self.assertEqual(r['floor'],2);self.assertEqual(r['wave'],4);self.assertNotEqual(r['seed'],old)
        self.assertEqual(r['theme'],'Glacial Catacombs')
        p['hp']=45;p['stamina']=52;p['x']=3.5;p['y']=2.5
        r['enemies'][0]['hp']=12
        s.persist('checkpoint-hero',p);s.checkpoint('CHECKPOINT',r);s.db.commit()
        restored=s.new_room('CHECKPOINT')
        self.assertFalse(restored['safe']);self.assertEqual(restored['seed'],r['seed'])
        self.assertEqual(restored['map'],r['map']);self.assertEqual(restored['enemies'][0]['hp'],12)
        s.update(restored,time.monotonic(),.05)
        self.assertFalse(restored['safe']);self.assertIn('paused',restored['status'])
        q=s.restore_player(restored,'checkpoint-hero',s.new_player({},'checkpoint-hero'))
        self.assertEqual((q['hp'],q['stamina'],q['x']),(45,52,3.5))
        self.assertNotIn('checkpoint-hero',restored['resume_slots'])
    def test_relic_identity_and_lineage(self):
        r=s.new_room();p=s.new_player({},'legacy-relic');r['players']={'legacy-relic':p}
        p['weapon']['ep']=24;ancestral=p['weapon']['id'];p['hp']=0
        s.death('legacy-relic',p,r)
        self.assertEqual(p['generation'],2);self.assertEqual(p['lineage'][0]['generation'],1)
        self.assertIn(p['talent'],['Vitality','Attunement','Resolve'])
        self.assertEqual(p['relic']['item']['id'],ancestral)
        p['relic']['awakened']=True;p['materials']=5
        s.sanctuary('reforge',{'form':'Axe'},'legacy-relic',p,r)
        self.assertEqual(p['relic']['item']['kind'],'Axe')
        s.sanctuary('equip_relic',{},'legacy-relic',p,r)
        self.assertEqual(p['weapon']['id'],ancestral);self.assertEqual(p['weapon']['ep'],24)
        self.assertNotIn(ancestral,[i['id'] for i in p['items']])
        previous=p['items'][0]
        p['weapon']['ep']+=2
        s.sanctuary('equip',{'item':previous['id']},'legacy-relic',p,r)
        self.assertFalse(p['relic']['equipped']);self.assertEqual(p['relic']['item']['ep'],26)
        self.assertEqual(p['relic']['item']['id'],ancestral)



class ChestAndEquipment(unittest.TestCase):
    def test_chests_and_mimics(self):
        r=s.new_room();p=s.new_player({},'chest-test');r['players']={'chest-test':p}
        r.update(safe=False,wave=2,chests=[dict(id=0,x=3.4,y=2.5,state='closed',mimic=False),dict(id=1,x=4.4,y=2.5,state='closed',mimic=True)])
        p['a']=0;gold=p['gold']
        s.interact_chest(r,'chest-test',p)
        self.assertGreater(p['gold'],gold);self.assertEqual(r['chests'][0]['state'],'opened')
        self.assertNotIn('mimic',s.snapshot(r,'chest-test',p)['chests'][1])
        p['x']=3.3;s.interact_chest(r,'chest-test',p)
        self.assertEqual(r['chests'][1]['state'],'revealed');self.assertEqual(r['enemies'][0]['kind'],'Mimic')
        with self.assertRaises(ValueError):s.interact_chest(r,'chest-test',p)
        s.defeat(r,'chest-test',p,r['enemies'][0])
        self.assertEqual(r['chests'][1]['state'],'defeated')
        s.checkpoint('CHESTTEST',r);s.db.commit()
        restored=s.new_room('CHESTTEST')
        self.assertEqual(restored['chests'][1]['state'],'defeated')
    def test_greatsword_and_custom_color(self):
        r=s.new_room();p=s.new_player({},'gear-test');p['materials']=20
        s.sanctuary('craft',{'value':'Greatsword'},'gear-test',p,r)
        weapon=p['items'][0];self.assertEqual(weapon['kind'],'Greatsword')
        s.sanctuary('equip',{'item':weapon['id']},'gear-test',p,r)
        s.sanctuary('appearance',{'slot':'armor','palette':'Verdant','cloth_color':'#345678','metal_color':'#99aaaa'},'gear-test',p,r)
        self.assertEqual(p['armor']['cloth_color'],'#345678')
        s.sanctuary('appearance',{'slot':'armor','style':'Royal Plate'},'gear-test',p,r)
        self.assertEqual(p['armor']['style'],'Royal Plate')
        s.sanctuary('appearance',{'slot':'armor','palette':'Azure','reset_colors':True},'gear-test',p,r)
        self.assertNotIn('cloth_color',p['armor'])
        r['safe']=False;s.combat_action('attack',p,r,time.monotonic())
        self.assertEqual(p['strike']['range'],2.5);self.assertEqual(p['stamina'],72)
class AncestryTests(unittest.TestCase):
    def test_paloma_selection_and_persistence(self):
        p=s.new_player({'ancestry':'Paloma','cls':'Warrior'},'pigeon')
        self.assertEqual(p['ancestry'],'Paloma')
        s.persist('pigeon',p)
        self.assertEqual(s.new_player({'ancestry':'Human'},'pigeon')['ancestry'],'Paloma')
        with self.assertRaises(ValueError):s.new_player({'ancestry':'Duck'},'invalid')
    def test_paloma_challenge_disadvantages(self):
        human=s.new_player({'ancestry':'Human','cls':'Warrior'},'regular')
        bird=s.new_player({'ancestry':'Paloma','cls':'Warrior'},'meme')
        self.assertEqual(bird['maxhp'],round(human['maxhp']*.65))
        self.assertEqual(bird['maxmana'],round(human['maxmana']*.65))
        room=s.new_room()
        now=time.monotonic()
        s.combat_action('attack',human,room,now)
        s.combat_action('attack',bird,room,now)
        self.assertAlmostEqual(bird['strike']['damage'],human['strike']['damage']*.65)
        human['stamina']=bird['stamina']=50
        room['players']={'regular':human,'meme':bird}
        s.update(room,now,.05)
        self.assertAlmostEqual(bird['stamina']-50,(human['stamina']-50)*.65)
        s.level_up(bird)
        self.assertEqual(bird['maxhp'],round(135*.65))
        self.assertNotIn('Paloma',s.STANDARD_ANCESTRIES)



class ExplorationTests(unittest.TestCase):
    def test_versioned_dungeons_and_old_checkpoint(self):
        for seed in range(30):
            one=s.dungeon(seed,1);two=s.dungeon(seed,2)
            self.assertEqual((len(one[0]),len(one)),(21,15))
            self.assertEqual((len(two[0]),len(two)),(31,23))
            self.assertEqual(two,s.dungeon(seed,2))
            r={'map':two}
            reachable=s.distance_map(r,2.5,2.5)
            self.assertEqual(len(reachable),sum(row.count('.') for row in two))
            self.assertGreater(sum(row.count('.') for row in two),180)
        r=s.new_room();r['map']=s.dungeon(r['seed'],1)
        s.checkpoint('OLDGEN',r)
        payload=s.json.loads(s.db.execute('SELECT data FROM expeditions WHERE code=?',('OLDGEN',)).fetchone()[0])
        payload.pop('generator_version')
        s.db.execute('UPDATE expeditions SET data=? WHERE code=?',(s.json.dumps(payload),'OLDGEN'));s.db.commit()
        old=s.new_room('OLDGEN')
        self.assertEqual(old['map'],r['map']);self.assertEqual(old['generator_version'],1)
        s.advance_floor(old);self.assertEqual(old['generator_version'],11)
    def test_organic_dungeon_seed_variation_and_connectivity(self):
        for version in (5,6):
            for theme in s.THEMES:
                layouts=set()
                for seed in range(25):
                    grid=s.dungeon(seed,version,theme)
                    self.assertEqual((len(grid[0]),len(grid)),(39,29))
                    self.assertEqual(grid,s.dungeon(seed,version,theme))
                    self.assertTrue(all(c=='#' for c in grid[0]+grid[-1]))
                    self.assertTrue(all(row[0]==row[-1]=='#' for row in grid))
                    self.assertEqual(len(s.distance_map({'map':grid},2.5,2.5)),sum(row.count('.') for row in grid))
                    self.assertTrue(all(grid[y][x]=='.' for y in range(1,6) for x in range(1,7)))
                    if version==6:self.assertTrue(all(grid[y][x]=='.' for y in range(19,26) for x in range(28,35)))
                    layouts.add(tuple(grid))
                self.assertEqual(len(layouts),25)

    def test_organic_boss_spawns(self):
        for floor,kind in ((3,'Manticore'),(5,'Hydra'),(7,'Lich'),(9,'Dragon')):
            for seed in range(5):
                r=s.new_room();p=s.new_player({},'organic-boss')
                r.update(floor=floor,wave=floor-1,cleared=floor-2,theme=s.theme_for_floor(floor),generator_version=6)
                r['map']=s.dungeon(seed,6,r['theme']);r['players']={'organic-boss':p}
                s.spawn(r)
                boss=next(e for e in r['enemies'] if e.get('boss'))
                self.assertEqual(boss['kind'],kind)
                self.assertTrue(all(s.walk(r,boss['x']+dx,boss['y']+dy) for dx in range(-3,4) for dy in range(-3,4)))
                if kind=='Hydra':self.assertEqual(sum(e['kind']=='Hydra Head' for e in r['enemies']),5)
                if kind=='Lich':self.assertEqual(sum(e['kind']=='Phylactery' for e in r['enemies']),1)

    def test_noise_caves_connectivity_and_seed_variation(self):
        for version in (7,8):
            for theme in s.THEMES:
                layouts=set()
                for seed in range(20):
                    grid=s.dungeon(seed,version,theme)
                    self.assertEqual((len(grid[0]),len(grid)),(45,33))
                    self.assertEqual(grid,s.dungeon(seed,version,theme))
                    self.assertTrue(all(c=='#' for c in grid[0]+grid[-1]))
                    self.assertTrue(all(row[0]==row[-1]=='#' for row in grid))
                    walkable=sum(row.count('.') for row in grid)
                    self.assertGreater(walkable,300)
                    self.assertLess(walkable,1000)
                    self.assertEqual(len(s.distance_map({'map':grid},2.5,2.5)),walkable)
                    self.assertTrue(all(grid[y][x]=='.' for y in range(1,6) for x in range(1,7)))
                    if version==8:self.assertTrue(all(grid[y][x]=='.' for y in range(21,29) for x in range(32,41)))
                    layouts.add(tuple(grid))
                self.assertEqual(len(layouts),20)

    def test_noise_cave_boss_spawns(self):
        for floor,kind in ((3,'Manticore'),(5,'Hydra'),(7,'Lich'),(9,'Dragon')):
            for seed in range(5):
                r=s.new_room();p=s.new_player({},'cave-boss')
                r.update(floor=floor,wave=floor-1,cleared=floor-2,theme=s.theme_for_floor(floor),generator_version=8)
                r['map']=s.dungeon(seed,8,r['theme']);r['players']={'cave-boss':p}
                s.spawn(r)
                boss=next(e for e in r['enemies'] if e.get('boss'))
                self.assertEqual(boss['kind'],kind)
                self.assertTrue(all(s.walk(r,boss['x']+dx,boss['y']+dy) for dx in range(-3,4) for dy in range(-3,4)))
                if kind=='Hydra':self.assertEqual(sum(e['kind']=='Hydra Head' for e in r['enemies']),5)
                if kind=='Lich':self.assertEqual(sum(e['kind']=='Phylactery' for e in r['enemies']),1)

    def test_four_dungeon_layout_families(self):
        self.assertEqual([s.layout_name(s.generator_for_floor(floor)) for floor in range(1,5)],['Dungeon','Cave','Labyrinth','Pit'])
        for version in range(9,17):
            for seed in range(20):
                grid=s.dungeon(seed,version,'Crypt of Embers')
                self.assertEqual(grid,s.dungeon(seed,version,'Crypt of Embers'))
                self.assertTrue(all(c=='#' for c in grid[0]+grid[-1]))
                self.assertTrue(all(row[0]==row[-1]=='#' for row in grid))
                self.assertEqual(len(s.distance_map({'map':grid},2.5,2.5)),sum(row.count('.') for row in grid))
                if version in (15,16):self.assertGreater(sum(row.count('O') for row in grid),100)
                if version%2==0:
                    self.assertTrue(any(all(grid[y+dy][x+dx]=='.' for dx in range(-3,4) for dy in range(-3,4))
                                        for y in range(10,len(grid)-3) for x in range(10,len(grid[0])-3)))
        for floor in (3,5,7,9,11,13,15,17):
            r=s.new_room();p=s.new_player({},'layout-boss')
            version=s.generator_for_floor(floor)
            r.update(floor=floor,wave=floor-1,cleared=floor-2,theme=s.theme_for_floor(floor),generator_version=version)
            r['map']=s.dungeon(42,version,r['theme']);r['players']={'layout-boss':p}
            s.spawn(r)
            boss=next(e for e in r['enemies'] if e.get('boss'))
            self.assertEqual(boss['kind'],s.boss_for(floor))
            self.assertTrue(all(s.walk(r,boss['x']+dx,boss['y']+dy) for dx in range(-3,4) for dy in range(-3,4)))

    def test_pit_walk_and_sprint_hazard(self):
        r=s.new_room();p=s.new_player({'ancestry':'Human'},'pit-hero')
        r.update(map=s.dungeon(15,15),generator_version=15,hub=False,safe=False)
        r['players']={'pit-hero':p}
        p.update(x=11.5,y=17.5,stamina=100)
        # Find an exposed edge on the west walkway, away from a bridge.
        y=next(y+.5 for y in range(9,25) if r['map'][y][12]=='O')
        p['y']=y;hp=p['hp'];now=time.monotonic()
        self.assertFalse(s.walk(r,12.5,y))
        self.assertTrue(s.sight(r,11.5,y,35.5,y))
        self.assertFalse(s.sight(r,11.5,y,35.5,y,solid_floor=True))
        p['move']=now-.15
        s.move_player(r,p,{'a':0,'dx':1,'dy':0},now)
        self.assertEqual(p['hp'],hp);self.assertLess(p['x'],12)
        p.update(x=11.5,y=y,move=now-.15)
        s.move_player(r,p,{'a':0,'dx':1,'dy':0,'sprint':True},now)
        self.assertEqual((p['x'],p['y']),(2.5,2.5))
        self.assertLess(p['hp'],hp);self.assertEqual(p['stamina'],0)

    def test_chests_after_wave_and_sanctuary_return(self):
        r=s.new_room();p=s.new_player({},'exploration');r['players']={'exploration':p}
        r.update(wave=2,cleared=2,safe=True,hub=False,chests=[dict(id=0,x=3.4,y=2.5,state='closed',mimic=True)])
        p['hp']=30;p['mana']=7
        s.interact_chest(r,'exploration',p)
        self.assertFalse(r['safe']);self.assertEqual(r['wave'],2);self.assertEqual(r['enemies'][0]['kind'],'Mimic')
        s.defeat(r,'exploration',p,r['enemies'][0]);s.update(r,time.monotonic(),.05)
        self.assertTrue(r['safe'])
        hp,mana=p['hp'],p['mana']
        p['x']=4.5;s.sanctuary('return_sanctuary',{},'exploration',p,r)
        self.assertEqual((p['x'],p['y']),s.HUB_SPAWN);self.assertEqual((p['hp'],p['mana']),(hp,mana))


class CircleTrapAndStyleTests(unittest.TestCase):
    def test_circle_unlock_and_efficiency(self):
        r=s.new_room();p=s.new_player({'cls':'Wizard'},'circle');r['players']={'circle':p}
        self.assertEqual(p['circle_rank'],1);self.assertFalse(p['circle_open'])
        with self.assertRaises(ValueError):s.validate_circle(p,['Flame'],'Bolt','None')
        r.update(safe=False,wave=1,enemies=[])
        s.update(r,time.monotonic(),.05);self.assertTrue(p['circle_open'])
        for _ in range(4):s.study_cast(p)
        self.assertEqual(p['circle_rank'],2)
        with self.assertRaises(ValueError):s.validate_circle(p,['Flame','Frost','Storm'],'Bolt','None')
        neutral=s.validate_circle(p,['Flame','Frost'],'Bolt','None')
        efficient=s.validate_circle(p,['Flame','Frost'],'Bolt','Efficient')
        fast=s.validate_circle(p,['Flame','Frost'],'Bolt','Quickening')
        self.assertLess(efficient['cost'],neutral['cost'])
        self.assertLess(fast['cast_time'],neutral['cast_time'])
        s.sanctuary('spellbook',{'runes':['Flame','Frost'],'form':'Cone','modifier':'Efficient','slot':'1'},'circle',p,r)
        self.assertEqual(p['grimoire']['1']['modifier'],'Efficient')
        for _ in range(21):s.study_cast(p)
        self.assertEqual(p['circle_rank'],4)
        self.assertEqual(len(['Flame','Frost','Storm','Light']),p['circle_rank'])
    def test_magic_trap_counterplay(self):
        r=s.new_room();r.update(safe=False,wave=2,traps=[dict(id=0,x=4.5,y=2.5,rune='Flame',state='armed')])
        wizard=s.new_player({'cls':'Wizard'},'mage');wizard.update(x=3.2,y=2.5,a=0)
        r['players']={'mage':wizard}
        mana=wizard['mana'];s.interact_trap(r,'mage',wizard)
        self.assertEqual(wizard['mana'],mana-15);self.assertEqual(r['traps'][0]['state'],'dispelled')
        r['traps'][0]['state']='armed'
        rogue=s.new_player({'cls':'Rogue'},'rogue');rogue.update(x=3.2,y=2.5,a=0)
        r['players']={'rogue':rogue}
        s.interact_trap(r,'rogue',rogue);self.assertEqual(r['traps'][0]['state'],'disarmed')
        r['traps'][0]['state']='armed'
        warrior=s.new_player({'cls':'Warrior'},'warrior');warrior.update(x=2.5,y=2.5,a=0)
        r['players']={'warrior':warrior}
        hp=warrior['hp'];s.interact_trap(r,'warrior',warrior,throw=True)
        self.assertEqual(warrior['hp'],hp);self.assertEqual(warrior['stones'],2)
        self.assertEqual(r['traps'][0]['state'],'spent')
        r['traps'][0]['state']='armed';warrior['x']=4.45
        r['enemies']=[dict(id=1,x=6.5,y=5.5,a=0,hp=100,maxhp=100,kind='Skeleton',windup=0,next=0,learn={})]
        s.update(r,time.monotonic(),.05)
        self.assertLess(warrior['hp'],hp)
        s.checkpoint('TRAPTEST',r);s.db.commit()
        self.assertEqual(s.new_room('TRAPTEST')['traps'][0]['state'],'spent')
    def test_style_sequences_and_augmentation(self):
        r=s.new_room();p=s.new_player({'cls':'Monk'},'style');r['players']={'style':p}
        with self.assertRaises(ValueError):s.validate_style(p,['Quick Strike'],'None')
        p['training_open']=True;p['level']=3;p['materials']=4
        s.sanctuary('train_style',{'moves':['Quick Strike','Power Strike'],'augmentation':'Emberheart'},'style',p,r)
        self.assertEqual(p['materials'],0);self.assertEqual(p['augmentation'],'Emberheart')
        now=time.monotonic();s.combat_action('attack',p,r,now)
        self.assertEqual(p['strike']['signature'],'Quick Strike');self.assertEqual(p['strike']['effect'],'burn')
        first=p['strike']['damage'];s.hit(r,'style',p,now+1)
        s.combat_action('attack',p,r,now+1)
        self.assertEqual(p['strike']['signature'],'Power Strike');self.assertGreater(p['strike']['damage'],first)
        with self.assertRaises(ValueError):s.validate_style(p,['Quick Strike']*3,'None')
        p['martial_hits']=6;s.validate_style(p,['Quick Strike']*3,'None')
        s.sanctuary('clear_style',{},'style',p,r);self.assertEqual(p['style_moves'],[]);self.assertEqual(p['augmentation'],'None')



class ComponentAndMigrationTests(unittest.TestCase):
    def test_components_are_functional_and_conserve_materials(self):
        r=s.new_room();p=s.new_player({'ancestry':'Human'},'assembler');p['materials']=3
        self.assertEqual(s.component_factors(p['weapon'],'weapon'),[1,1,1])
        s.sanctuary('assemble_equipment',{'slot':'weapon','components':{'profile':'Heavy','balance':'Neutral','pommel':'Weighted'}},'assembler',p,r)
        self.assertEqual(p['materials'],1)
        self.assertGreater(s.component_factors(p['weapon'],'weapon')[0],1)
        with self.assertRaises(ValueError):s.sanctuary('assemble_equipment',{'slot':'armor','components':{'chest':'Reinforced','pauldrons':'Reinforced','greaves':'Reinforced'}},'assembler',p,r)
        self.assertEqual(p['materials'],1)
        s.sanctuary('assemble_equipment',{'slot':'armor','components':{'chest':'Reinforced','pauldrons':'Balanced','greaves':'Balanced'}},'assembler',p,r)
        self.assertEqual(p['materials'],0);self.assertLess(s.component_factors(p['armor'],'armor')[0],1)
    def test_cosmetic_components_leave_combat_statistics_unchanged(self):
        r=s.new_room();p=s.new_player({'ancestry':'Human'},'cosmetic-stat-test');r['players']={'cosmetic-stat-test':p}
        p['materials']=8
        s.sanctuary('assemble_equipment',{'slot':'weapon','components':{'profile':'Heavy','balance':'Quick','pommel':'Weighted'}},'cosmetic-stat-test',p,r)
        s.sanctuary('assemble_equipment',{'slot':'armor','components':{'chest':'Reinforced','pauldrons':'Light','greaves':'Balanced'}},'cosmetic-stat-test',p,r)
        before_weapon=s.component_factors(p['weapon'],'weapon');before_armor=s.component_factors(p['armor'],'armor')
        materials=p['materials'];weapon_id=p['weapon']['id'];durability=p['weapon']['durability'];base_value=s.value(p['weapon'])
        s.combat_action('attack',p,r,time.monotonic());before_strike={key:p['strike'][key] for key in ('damage','range','signature')}
        p.update(strike=None,last=0,stamina=100)
        s.sanctuary('appearance',{'slot':'weapon','blade_style':'Curved','pommel_style':'Wheel','guard':'None','palette':'Azure','trim':'Gold','metal_color':'#99aabb','components':{'profile':'Light'}},'cosmetic-stat-test',p,r)
        s.sanctuary('appearance',{'slot':'armor','head':'Great Helm','breastplate':'Fluted','faceplate':'Grille','shoulders':'Winged','heraldry':'Wolf','palette':'Crimson'},'cosmetic-stat-test',p,r)
        self.assertEqual(p['weapon']['blade_style'],'Curved');self.assertEqual(p['weapon']['pommel_style'],'Wheel')
        self.assertEqual(p['weapon']['guard'],'None');self.assertEqual(p['armor']['visual_parts']['faceplate'],'Grille')
        self.assertEqual(p['armor']['visual_parts']['breastplate'],'Fluted')
        self.assertEqual(s.component_factors(p['weapon'],'weapon'),before_weapon)
        self.assertEqual(s.component_factors(p['armor'],'armor'),before_armor)
        self.assertEqual(p['materials'],materials);self.assertEqual(p['weapon']['id'],weapon_id)
        self.assertEqual(p['weapon']['durability'],durability-1)
        self.assertEqual(s.value(p['weapon']),base_value)
        s.combat_action('attack',p,r,time.monotonic()+1)
        self.assertEqual({key:p['strike'][key] for key in before_strike},before_strike)
        restored=s.new_player({},'cosmetic-stat-test')
        self.assertEqual(restored['weapon']['blade_style'],'Curved')
        self.assertEqual(restored['armor']['visual_parts']['shoulders'],'Winged')

    def test_legacy_grimoire_survives_migration(self):
        p=s.new_player({'cls':'Wizard'},'old-circle')
        p.update(runes=['Flame','Frost','Storm'],spell_form='Nova',spell_modifier='Focus')
        s.persist('old-circle',p)
        stored=s.profile('old-circle')
        for field in ('circle_rank','circle_open','circle_uses','training_open','style_moves','augmentation','martial_hits'):stored.pop(field)
        s.db.execute('UPDATE profiles SET data=? WHERE token=?',(s.json.dumps(stored),'old-circle'))
        restored=s.new_player({'cls':'Wizard'},'old-circle')
        self.assertEqual(restored['circle_rank'],3);self.assertTrue(restored['circle_open']);self.assertTrue(restored['training_open'])
        self.assertEqual(restored['runes'],['Flame','Frost','Storm'])
        s.validate_circle(restored,restored['runes'],restored['spell_form'],restored['spell_modifier'])

class WarhammerTests(unittest.TestCase):
    def test_craft_and_attack(self):
        r=s.new_room();p=s.new_player({'ancestry':'Human'},'hammer');p['materials']=20
        s.sanctuary('craft',{'value':'Warhammer'},'hammer',p,r)
        gear=p['items'][0];self.assertEqual(gear['kind'],'Warhammer')
        s.sanctuary('equip',{'item':gear['id']},'hammer',p,r)
        s.combat_action('attack',p,r,time.monotonic())
        self.assertEqual(p['strike']['effect'],'stun')
        self.assertEqual(p['strike']['range'],2.6)
        self.assertEqual(p['stamina'],70)
class FavoritesTests(unittest.TestCase):
    def test_favorites_persistence_and_combat_swap(self):
        p=s.new_player({},'fav-test')
        sword=p['weapon']
        axe=s.item('Warrior',kind='Axe')
        p['items'].append(axe)
        s.toggle_favorite(p,axe['id'])
        s.toggle_favorite(p,sword['id'])
        s.persist('fav-test',p)
        restored=s.new_player({},'fav-test')
        self.assertEqual(restored['favorites'],p['favorites'])
        self.assertRaises(ValueError,s.activate_favorite,restored,'not-owned',1,False)
        restored['strike']={'at':2}
        self.assertRaises(ValueError,s.activate_favorite,restored,axe['id'],1,False)
        restored['strike']=None
        s.activate_favorite(restored,axe['id'],1,False)
        self.assertEqual(restored['weapon']['id'],axe['id'])
        self.assertEqual(restored['items'][0]['id'],sword['id'])
        self.assertRaises(ValueError,s.activate_favorite,restored,sword['id'],1.1,False)
        s.activate_favorite(restored,sword['id'],1.5,False)
        self.assertEqual(restored['weapon']['id'],sword['id'])
        restored['hp']=10;restored['potions']=1
        s.activate_favorite(restored,'potion',1.6,False)
        self.assertEqual(restored['hp'],55)
        self.assertEqual(restored['potions'],0)
        self.assertRaises(ValueError,s.activate_favorite,restored,'potion',1.6,False)
        self.assertIn('potion',restored['favorites'])
        restored['items'].clear()
        s.persist('fav-test',restored)
        self.assertNotIn(axe['id'],restored['favorites'])

    def test_favorite_limit_and_ancestral_swap(self):
        p=s.new_player({},'fav-relic')
        p['relic']=dict(item=s.copy.deepcopy(p['weapon']),awakened=True,equipped=True)
        weapons=[s.item('Warrior',kind='Axe') for _ in range(8)]
        p['items']=weapons[:]
        for w in weapons[:6]:s.toggle_favorite(p,w['id'])
        self.assertRaises(ValueError,s.toggle_favorite,p,weapons[6]['id'])
        relic_id=p['weapon']['id']
        s.toggle_favorite(p,'potion');s.toggle_favorite(p,relic_id)
        s.activate_favorite(p,weapons[0]['id'],1,False)
        self.assertFalse(p['relic']['equipped'])
        self.assertEqual(p['relic']['item']['id'],relic_id)
        self.assertNotIn(relic_id,[i['id'] for i in p['items']])
        s.activate_favorite(p,relic_id,1.5,False)
        self.assertTrue(p['relic']['equipped'])
        self.assertEqual(p['weapon']['id'],relic_id)
class SidearmTests(unittest.TestCase):
    def test_caster_empty_mana_backup_and_persistence(self):
        p=s.new_player({'cls':'Wizard','ancestry':'Human'},'caster-sidearm')
        r=s.new_room();r['safe']=False;p['mana']=0
        primary=p['weapon'];sidearm=p['backup_weapon']
        self.assertEqual(primary['kind'],'Staff')
        self.assertEqual(sidearm['kind'],'Dagger')
        s.swap_weapon(p,1,False)
        self.assertEqual(p['active_weapon_slot'],'backup')
        self.assertEqual(p['weapon']['id'],sidearm['id'])
        self.assertRaises(ValueError,s.swap_weapon,p,1.1,False)
        s.combat_action('attack',p,r,1.5)
        self.assertEqual(p['mana'],0)
        self.assertEqual(p['stamina'],92)
        self.assertEqual(p['strike']['range'],1.3)
        self.assertEqual(p['weapon']['durability'],29)
        self.assertEqual(p['backup_weapon']['durability'],30)
        s.persist('caster-sidearm',p)
        # A different join-class selection must not replace the saved loadout.
        saved=s.new_player({'cls':'Warrior'},'caster-sidearm')
        self.assertEqual(saved['cls'],'Wizard')
        self.assertEqual(saved['active_weapon_slot'],'backup')
        self.assertEqual(saved['weapon']['id'],sidearm['id'])
        s.swap_weapon(saved,2,False)
        self.assertEqual(saved['weapon']['id'],primary['id'])
        self.assertEqual(saved['backup_weapon']['id'],sidearm['id'])
        self.assertEqual(saved['items'],[])

    def test_warrior_backup_assignment_and_favorite_swap(self):
        p=s.new_player({'cls':'Warrior','ancestry':'Human'},'warrior-sidearm')
        r=s.new_room()
        self.assertEqual(p['backup_weapon']['kind'],'Short Sword')
        heavy=s.item('Warrior',kind='Warhammer')
        knife=s.item('Warrior',kind='Dagger')
        old_backup=p['backup_weapon']
        p['items']=[heavy,knife]
        s.equip_item(p,heavy)
        s.assign_backup(p,knife['id'])
        self.assertEqual(p['backup_weapon']['id'],knife['id'])
        s.combat_action('attack',p,r,0)
        self.assertEqual(p['stamina'],70)
        self.assertRaises(ValueError,s.swap_weapon,p,.2,False)
        p['strike']=None;p['last']=0
        self.assertIn(old_backup,p['items'])
        before=len(p['items'])
        s.toggle_favorite(p,knife['id'])
        s.activate_favorite(p,knife['id'],1,False)
        self.assertEqual(p['active_weapon_slot'],'backup')
        self.assertEqual(p['weapon']['id'],knife['id'])
        self.assertEqual(len(p['items']),before)
        s.assign_backup(p,old_backup['id'])
        self.assertEqual(p['weapon']['id'],old_backup['id'])
        self.assertEqual(p['backup_weapon']['id'],heavy['id'])
        self.assertRaises(ValueError,s.assign_backup,p,'someone-elses-weapon')

    def test_legacy_profile_relic_death_and_order_target(self):
        p=s.new_player({'cls':'Wizard'},'legacy-sidearm')
        s.persist('legacy-sidearm',p)
        data=s.profile('legacy-sidearm')
        data.pop('backup_weapon');data.pop('active_weapon_slot')
        s.db.execute('UPDATE profiles SET data=? WHERE token=?',(s.json.dumps(data),'legacy-sidearm'))
        p=s.new_player({'cls':'Warrior'},'legacy-sidearm')
        self.assertEqual(p['backup_weapon']['kind'],'Dagger')
        self.assertEqual(p['active_weapon_slot'],'primary')
        p['relic']=dict(item=s.copy.deepcopy(p['weapon']),awakened=True,equipped=True)
        relic=p['weapon']['id']
        s.swap_weapon(p,1,True)
        self.assertFalse(p['relic']['equipped'])
        s.equip_ancestral_relic(p)
        self.assertTrue(p['relic']['equipped'])
        self.assertEqual(p['weapon']['id'],relic)
        self.assertEqual(p['items'],[])
        r=s.new_room();q=s.new_player({},'sidearm-smith')
        r['players']={'legacy-sidearm':p,'sidearm-smith':q}
        p['resources'].update(ore=10,coal=10)
        s.sanctuary('order',{'value':'Steel','slot':'weapon'},'legacy-sidearm',p,r)
        order=r['orders'][0]
        s.swap_weapon(p,1,True)
        s.sanctuary('fulfill_order',{'id':order['id']},'sidearm-smith',q,r)
        self.assertEqual(p['backup_weapon']['id'],relic)
        self.assertEqual(p['backup_weapon']['material'],'Steel')
        self.assertEqual(p['weapon']['material'],'Iron')
        old_dagger=p['weapon']['id']
        s.death('legacy-sidearm',p,r)
        self.assertEqual(p['active_weapon_slot'],'primary')
        self.assertNotEqual(p['backup_weapon']['id'],old_dagger)
        self.assertEqual(p['relic']['item']['id'],relic)
        self.assertEqual(p['relic']['item']['material'],'Steel')
class SprintWardTests(unittest.TestCase):
    def test_sprint_speed_cost_recovery_and_guard_priority(self):
        now=time.monotonic()
        r=s.new_room();p=s.new_player({'cls':'Warrior','ancestry':'Human'},'sprint-test')
        r['players']={'sprint-test':p}
        p.update(x=2.5,y=2.5,move=now,seen=now)
        s.move_player(r,p,dict(a=0,dx=1,dy=0,sprint=True),now+.1)
        self.assertAlmostEqual(p['x'],2.98,places=6)
        self.assertAlmostEqual(p['stamina'],98.2,places=5)
        self.assertTrue(p['sprinting'])
        s.update(r,now+.15,.05)
        self.assertAlmostEqual(p['stamina'],98.2,places=5)
        s.move_player(r,p,dict(a=0,dx=1,dy=0,sprint=True,guard=True),now+.2)
        self.assertFalse(p['sprinting'])
        self.assertAlmostEqual(p['x'],3.15,places=6)
        s.update(r,now+.25,.05)
        self.assertGreater(p['stamina'],98.2)
        p.update(stamina=2,move=now+.3,x=2.5,y=2.5)
        s.move_player(r,p,dict(a=0,dx=1,dy=0,sprint=True),now+.4)
        self.assertTrue(p['sprint_exhausted'])
        s.move_player(r,p,dict(a=0,dx=0,dy=0,sprint=False),now+.5)
        self.assertFalse(p['sprint_exhausted'])

    def test_staff_ward_consumes_mana_and_blocks_damage(self):
        now=time.monotonic()
        r=s.new_room();r['safe']=False;r['wave']=1
        p=s.new_player({'cls':'Wizard','ancestry':'Human'},'ward-test')
        r['players']={'ward-test':p}
        p.update(x=2.5,y=2.5,move=now,seen=now,mana=30)
        r['enemies']=[dict(id=1,x=3.2,y=2.5,a=0,hp=100,maxhp=100,kind='Skeleton',windup=now+.15,next=0,learn={})]
        s.move_player(r,p,dict(a=0,dx=0,dy=0,guard=True),now+.1)
        self.assertTrue(p['warding'])
        hp=p['hp']
        s.update(r,now+.15,.05)
        self.assertEqual(p['hp'],hp)
        self.assertAlmostEqual(p['mana'],21.5)
        self.assertEqual(p['stamina'],100)
        p.update(mana=7,move=now+.15)
        s.move_player(r,p,dict(a=0,dx=0,dy=0,guard=True),now+.2)
        self.assertFalse(p['warding'])
        self.assertTrue(p['ward_exhausted'])
        s.swap_weapon(p,now+.2,True)
        s.move_player(r,p,dict(a=0,dx=0,dy=0,guard=True),now+.3)
        self.assertTrue(p['guard'])
        self.assertFalse(p['warding'])
class CathedralProgressionTests(unittest.TestCase):
    def test_gate_unlock_and_persistence(self):
        r=s.new_room();p=s.restore_player(r,'gate-test',s.new_player({},'gate-test'))
        r['players']={'gate-test':p}
        self.assertTrue(s.in_hub(r))
        self.assertEqual((p['x'],p['y']),s.HUB_SPAWN)
        self.assertEqual(len(s.gateways(r)),1)
        self.assertRaises(ValueError,s.enter_gate,r,p,2)
        self.assertRaises(ValueError,s.enter_gate,r,p,1)
        gate=s.gateways(r)[0];p.update(x=gate['x']-1,y=gate['y'],a=0)
        s.enter_gate(r,p,1)
        self.assertFalse(r['safe'])
        self.assertFalse(s.in_hub(r))
        self.assertEqual(r['theme'],'Crypt of Embers')
        first_map=r['map']
        self.assertTrue(any(e['kind']=='Cinder Husk' for e in r['enemies']))
        r['enemies']=[]
        s.update(r,time.monotonic(),.05)
        self.assertTrue(r['safe'])
        self.assertFalse(s.in_hub(r))
        s.sanctuary('return_sanctuary',{},'gate-test',p,r)
        self.assertTrue(s.in_hub(r))
        gates=s.gateways(r)
        self.assertEqual([g['available'] for g in gates],[False,True])
        s.checkpoint('GATE-TEST',r);s.db.commit()
        restored=s.new_room('GATE-TEST')
        self.assertEqual(s.gateways(restored),gates)
        p.update(x=gates[1]['x']-1,y=gates[1]['y'],a=0)
        s.enter_gate(r,p,2)
        self.assertEqual(r['floor'],2)
        self.assertEqual(r['theme'],'Glacial Catacombs')
        self.assertNotEqual(first_map,r['map'])
        self.assertTrue(any(e['kind']=='Rimebound Guardian' for e in r['enemies']))

    def test_regions_connected_and_enemy_phases(self):
        maps=[]
        for theme in s.THEMES:
            grid=s.dungeon(123,3,theme);maps.append(tuple(grid))
            self.assertEqual(len(s.distance_map({'map':grid},2.5,2.5)),sum(row.count('.') for row in grid))
        self.assertEqual(len(set(maps)),len(s.THEMES))
        now=time.monotonic();r=s.new_room();r.update(safe=False,hub=False,wave=1)
        p=s.new_player({'ancestry':'Human'},'motion');r['players']={'motion':p}
        e=dict(id=1,x=3.4,y=2.5,a=0,hp=100,maxhp=100,kind='Skeleton',windup=0,next=0,learn={})
        r['enemies']=[e]
        s.update(r,now,.05)
        self.assertEqual(e['animation'],'windup')
        s.update(r,now+.7,.05)
        self.assertEqual(e['animation'],'strike')
        s.update(r,now+1,.05)
        self.assertEqual(e['animation'],'recovery')

class MythicEncounterTests(unittest.TestCase):
    def fixture(self,floor):
        r=s.new_room();p=s.new_player({'cls':'Wizard','ancestry':'Human'},'mythic-test')
        r['players']={'mythic-test':p};r['floor']=floor;r['wave']=floor-1;r['cleared']=floor-2
        r['theme']=s.theme_for_floor(floor)
        r['map']=s.dungeon(1234,4,r['theme'])
        s.spawn(r)
        boss=next(e for e in r['enemies'] if e.get('boss'))
        return r,p,boss

    def test_four_bosses_and_hydra_objectives(self):
        for floor,kind in ((3,'Manticore'),(5,'Hydra'),(7,'Lich'),(9,'Dragon')):
            r,p,e=self.fixture(floor);self.assertEqual(e['kind'],kind)
            self.assertTrue(s.walk(r,e['x'],e['y']))
            if kind=='Hydra':
                heads=[h for h in r['enemies'] if h['kind']=='Hydra Head']
                self.assertEqual(len(heads),5)
                self.assertTrue(s.enemy_protected(r,e))
                before=dict(p['mythic_materials'])
                for head in heads:
                    s.defeat(r,'mythic-test',p,head)
                self.assertFalse(s.enemy_protected(r,e))
                self.assertEqual(p['mythic_materials'],before)
                self.assertEqual(len(r['boss_markers']),5)
            if kind=='Lich':
                gem=next(h for h in r['enemies'] if h['kind']=='Phylactery')
                self.assertTrue(s.enemy_protected(r,e))
                s.defeat(r,'mythic-test',p,gem)
                self.assertFalse(s.enemy_protected(r,e))
                self.assertEqual(r['boss_markers'][0]['kind'],'DestroyedGem')

    def test_phylactery_blocks_direct_and_periodic_damage(self):
        r,p,e=self.fixture(7)
        p.update(x=2.5,y=2.5,a=0)
        e.update(x=3.3,y=2.5)
        gem=next(h for h in r['enemies'] if h['kind']=='Phylactery')
        gem.update(x=5.5,y=5.5)
        r['enemies']=[e,gem]
        now=time.monotonic();hp=e['hp']
        p['strike']=dict(at=now,aim=0,damage=999,range=2,signature='test',is_melee=True)
        s.hit(r,'mythic-test',p,now)
        self.assertEqual(e['hp'],hp);self.assertIn('phylactery',p['attack_feedback'])
        e.update(burn_until=now+2,burn_next=0,burn_owner='mythic-test')
        s.update(r,now,.05);self.assertEqual(e['hp'],hp)
        s.defeat(r,'mythic-test',p,gem)
        p['strike']=dict(at=now,aim=0,damage=10,range=2,signature='test',is_melee=True)
        s.hit(r,'mythic-test',p,now)
        self.assertLess(e['hp'],hp)

    def test_dragon_stock_forge_and_checkpoint(self):
        r,p,e=self.fixture(9)
        self.assertEqual(e['element'],'Flame')
        s.defeat(r,'mythic-test',p,e)
        self.assertEqual(p['mythic_materials']['DragonScale:Flame'],1)
        s.defeat(r,'mythic-test',p,e)
        self.assertEqual(p['mythic_materials']['DragonScale:Flame'],1)
        p['materials']=10
        s.forge_mythic(p,'DragonScale:Flame','weapon')
        self.assertEqual(p['weapon']['affinity'],'Flame')
        self.assertEqual(p['weapon']['material'],'Dragon Scale')
        self.assertGreater(p['weapon']['durability'],s.MATERIALS['Hydra Scale'][1])
        self.assertRaises(ValueError,s.forge_mythic,p,'DragonScale:Flame','armor')
        s.persist('mythic-test',p);s.db.commit()
        restored=s.new_player({},'mythic-test')
        self.assertEqual(restored['weapon']['mythic_source'],'DragonScale:Flame')
        self.assertEqual(restored['mythic_materials']['DragonFang:Flame'],1)

    def test_boss_casts_and_head_timers(self):
        now=time.monotonic()
        r,p,e=self.fixture(7);p.update(x=2.5,y=2.5,seen=now);e.update(x=4.5,y=2.5,attack_index=2)
        gem=next(h for h in r['enemies'] if h['kind']=='Phylactery');gem.update(x=5.5,y=4.5)
        r['enemies']=[e,gem]
        s.update(r,now,.05)
        self.assertEqual(e['attack_name'],'Summon')
        s.update(r,now+1.2,.05)
        self.assertTrue(any(h.get('summoned') for h in r['enemies']))
        self.assertEqual(e['attack_index'],3)
        r,p,e=self.fixture(5);heads=[h for h in r['enemies'] if h['kind']=='Hydra Head']
        self.assertEqual(len({s.attack_profile(head)[2] for head in heads}),5)
        s.defeat(r,'mythic-test',p,heads[0])
        remaining=[h for h in r['enemies'] if h['kind']=='Hydra Head']
        s.checkpoint('HYDRA-SAVE',r);s.db.commit()
        loaded=s.new_room('HYDRA-SAVE')
        self.assertEqual(len([h for h in loaded['enemies'] if h['kind']=='Hydra Head']),len(remaining))
        self.assertTrue(s.enemy_protected(loaded,next(h for h in loaded['enemies'] if h['kind']=='Hydra')))

    def test_manticore_cycle_and_regional_counterplay(self):
        r,p,e=self.fixture(3)
        self.assertEqual([s.attack_profile(dict(e,attack_index=i))[0] for i in range(4)],['Flyby','Stinger','BiteGrab','ClawStrike'])
        p.update(x=2.5,y=2.5)
        now=time.monotonic()
        s.enemy_hit(r,p,now,10,'grab');self.assertGreater(p['grab_until'],now)
        s.combat_action('dodge',p,r,now);self.assertEqual(p['grab_until'],0)
        p['dodge_until']=0;s.enemy_hit(r,p,now,10,'silence')
        p['last']=0;s.combat_action('spell',p,r,now)
        self.assertEqual(p['attack_feedback'],'Spell circle disrupted')
        p['silence_until']=0;s.enemy_hit(r,p,now,10,'flame')
        self.assertTrue(r['hazards'])
        self.assertLess(s.damage_factor(dict(kind='Silent Archivist',learn={'Flame':3}),dict(signature='Flame',is_spell=True)),1)
        fragment=s.enemy_record('Failed Conjuration',999,3.5,2.5,30)
        r['enemies']=[fragment];s.defeat(r,'mythic-test',p,fragment)
        self.assertTrue(r['enemies'])
        self.assertTrue(all(e.get('echo_fragment') for e in r['enemies']))

class AdvancedWorkshopTests(unittest.TestCase):
    def test_linked_spell_compilation_and_persistence(self):
        r=s.new_room();p=s.new_player({'cls':'Wizard','ancestry':'Human'},'linked-spell')
        r['players']={'linked-spell':p}
        p.update(circle_open=True,circle_rank=3,circle_uses=12)
        original=s.compile_spell(['Flame','Frost'],'Bolt','None')
        linked=s.compile_spell(['Flame','Frost'],'Bolt','None',['Recycle'])
        self.assertLess(linked['cost'],original['cost'])
        self.assertNotEqual(linked['signature'],original['signature'])
        fork=s.compile_spell(['Flame','Frost','Storm'],'Bolt','None',['Fork','Fork'])
        self.assertEqual(fork['targets'],3)
        self.assertRaises(ValueError,s.compile_spell,['Flame','Frost'],'Bolt','None',['Resonance'])
        self.assertRaises(ValueError,s.compile_spell,['Flame','Frost'],'Bolt','None',['Recycle','Fork'])
        p['circle_rank']=2
        self.assertRaises(ValueError,s.validate_circle,p,['Flame','Frost'],'Bolt','None',['Fork'])
        p['circle_rank']=3
        s.sanctuary('spellbook',{'name':'Winter Coil','slot':'2','runes':['Flame','Frost'],'links':['Recycle'],'form':'Bolt','modifier':'None'},'linked-spell',p,r)
        self.assertEqual(p['spell_name'],'Winter Coil')
        self.assertEqual(p['grimoire']['2']['links'],['Recycle'])
        restored=s.new_player({},'linked-spell')
        self.assertEqual(restored['spell_links'],['Recycle'])
        s.combat_action('spell',restored,r,time.monotonic())
        self.assertEqual(restored['strike']['signature'],linked['signature'])
        self.assertEqual(restored['strike']['targets'],linked['targets'])

    def test_conditional_styles_and_saved_profiles(self):
        r=s.new_room();p=s.new_player({'cls':'Warrior','ancestry':'Human'},'style-profile')
        p.update(training_open=True,level=3,materials=9)
        r['players']={'style-profile':p}
        args={'name':'Riposte','slot':'1','moves':['Counter','Flow Strike'],'conditions':['After parry','Always'],'augmentation':'Stonehide'}
        s.sanctuary('train_style',args,'style-profile',p,r)
        self.assertEqual(p['materials'],5)
        now=time.monotonic()
        s.combat_action('attack',p,r,now)
        self.assertEqual(p['strike']['signature'],'Flow Strike')
        p.update(strike=None,last=0,style_index=0,parry_until=now+5)
        s.combat_action('attack',p,r,now+1)
        self.assertEqual(p['strike']['signature'],'Counter')
        p.update(strike=None,last=0)
        s.sanctuary('train_style',dict(args,slot='2',name='Flow',moves=['Flow Strike'],conditions=['Always']),'style-profile',p,r)
        self.assertEqual(p['materials'],5)
        s.select_style(p,'1',now+2,False)
        self.assertEqual(p['style_name'],'Riposte')
        s.persist('style-profile',p)
        restored=s.new_player({},'style-profile')
        self.assertEqual(restored['styles']['1']['conditions'],['After parry','Always'])

    def test_alchemy_tonics_and_no_double_spend(self):
        p=s.new_player({'cls':'Wizard','ancestry':'Human'},'brew-test')
        p['resources'].update(crystal=1,essence=1)
        s.experiment_brew(p,['crystal','essence'],'Pulse')
        self.assertEqual(p['tonics']['mana_tonic'],2)
        self.assertEqual(p['resources']['crystal'],0)
        self.assertRaises(ValueError,s.experiment_brew,p,['crystal','essence'],'Pulse')
        p['mana']=0
        s.toggle_favorite(p,'mana_tonic');s.activate_favorite(p,'mana_tonic',1,False)
        self.assertEqual(p['mana'],55);self.assertEqual(p['tonics']['mana_tonic'],1)
        p['tonics']['cleansing_tonic']=1;p['venom_until']=10;p['grab_until']=10
        s.consume_potion(p,'cleansing_tonic');self.assertEqual(p['venom_until'],0);self.assertEqual(p['grab_until'],0)

    def test_temper_words_and_backup_visuals(self):
        r=s.new_room();p=s.new_player({'cls':'Wizard','ancestry':'Human'},'workshop-test')
        p['resources'].update(ore=4,coal=2,essence=5,crystal=2)
        p['weapon']['durability']=20
        s.temper_item(p,'weapon','Enduring')
        self.assertEqual(p['weapon']['durability'],20)
        self.assertGreater(s.max_durability(p['weapon']),30)
        s.craft_recipe(p,'Repair','weapon')
        self.assertEqual(p['weapon']['durability'],s.max_durability(p['weapon']))
        s.inscribe_words(p,'weapon','Focus','Efficient')
        now=time.monotonic();mana=p['mana']
        s.combat_action('spell',p,r,now)
        self.assertLess(mana-p['mana'],12)
        p['materials']=3
        s.sanctuary('assemble_equipment',{'slot':'backup_weapon','components':{'profile':'Light','balance':'Neutral','pommel':'Plain'}},'workshop-test',p,r)
        self.assertEqual(p['backup_weapon']['components']['profile'],'Light')
        s.sanctuary('appearance',{'slot':'armor','head':'Sallet','cape':'Cape','shoulders':'Pauldrons'},'workshop-test',p,r)
        self.assertEqual(p['armor']['visual_parts']['head'],'Sallet')
        self.assertRaises(ValueError,s.inscribe_words,p,'armor','Focus','Balanced')

    def test_inventory_salvage_prunes_favorites(self):
        p=s.new_player({'cls':'Warrior'},'salvage-test');r=s.new_room()
        weapon=s.item('Warrior','Silver',kind='Dagger');weapon['ep']=20
        p['items'].append(weapon);s.toggle_favorite(p,weapon['id'])
        s.sanctuary('salvage',{'item':weapon['id']},'salvage-test',p,r)
        self.assertEqual(p['items'],[])
        self.assertNotIn(weapon['id'],p['favorites'])
        self.assertEqual(p['resources']['silver'],1)
        self.assertEqual(p['materials'],3)
        self.assertRaises(ValueError,s.sanctuary,'salvage',{'item':weapon['id']},'salvage-test',p,r)

class SanctuaryStationTests(unittest.TestCase):
    def test_station_reach_permissions_and_independent_panels(self):
        r=s.new_room();p=s.new_player({'cls':'Warrior','ancestry':'Human'},'station-a');q=s.new_player({},'station-b')
        r['players']={'station-a':p,'station-b':q}
        for key,info in s.STATIONS.items():self.assertTrue(s.walk(r,info['x'],info['y']),key)
        p.update(x=2.5,y=9.5,a=0)
        self.assertRaises(ValueError,s.require_station,r,p,'deposit',{})
        self.assertRaises(ValueError,s.enter_station,r,p,'forge')
        s.enter_station(r,p,'bank')
        s.require_station(r,p,'deposit',{})
        self.assertRaises(ValueError,s.require_station,r,p,'craft',{'value':'Steel'})
        self.assertIsNone(q['station'])
        p.update(x=2.5,y=4.5,a=0)
        s.enter_station(r,p,'forge')
        self.assertIn('Steel',s.snapshot(r,'station-a',p)['recipes'])
        self.assertNotIn('Potion',s.snapshot(r,'station-a',p)['recipes'])
        s.require_station(r,p,'craft',{'value':'Steel'})
        self.assertRaises(ValueError,s.require_station,r,p,'craft',{'value':'Potion'})
        p.update(x=8.5,y=9.5)
        self.assertRaises(ValueError,s.require_station,r,p,'temper',{})
        r['hub']=False
        self.assertRaises(ValueError,s.enter_station,r,p,'forge')

    def test_defeated_player_can_access_altar(self):
        r=s.new_room();p=s.new_player({},'altar-test');p['hp']=0
        r['resume_slots']['altar-test']={'name':p['name'],'x':2.5,'y':9.5,'a':0,'hp':0,'mana':0,'stamina':0,'stones':3}
        p=s.restore_player(r,'altar-test',p)
        self.assertEqual((p['x'],p['y']),s.ALTAR_SPAWN)
        s.enter_station(r,p,'altar');s.require_station(r,p,'heal',{})
        s.sanctuary('heal',{},'altar-test',p,r)
        self.assertEqual(p['hp'],p['maxhp'])

class DungeonClearRestorationTests(unittest.TestCase):
    def test_full_clear_restores_survivors_once(self):
        r=s.new_room();r.update(safe=False,hub=False,wave=1,cleared=0,enemies=[])
        a=s.new_player({'cls':'Warrior','ancestry':'Human'},'clear-warrior')
        b=s.new_player({'cls':'Wizard','ancestry':'Human'},'clear-wizard')
        fallen=s.new_player({},'clear-fallen')
        a.update(hp=10,mana=1,stamina=2,venom_until=time.monotonic()+10)
        b.update(hp=20,mana=3,stamina=4)
        fallen['hp']=0
        r['players']={'clear-warrior':a,'clear-wizard':b,'clear-fallen':fallen}
        s.update(r,time.monotonic(),.05)
        for hero in (a,b):
            self.assertEqual((hero['hp'],hero['mana'],hero['stamina']),(hero['maxhp'],hero['maxmana'],100))
        self.assertNotIn('venom_until',a)
        self.assertEqual(fallen['hp'],0)
        self.assertTrue(r['safe'])
        a.update(hp=10,mana=1,stamina=2)
        r['safe']=False
        s.update(r,time.monotonic(),.05)
        self.assertLess(a['hp'],a['maxhp'])
        self.assertLess(a['mana'],a['maxmana'])

if __name__=='__main__':unittest.main()
