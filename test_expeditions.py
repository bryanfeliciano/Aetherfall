"""Browser-edition expedition, class loot and performance regressions."""
import json
import math
import threading
import time
import unittest
import urllib.request
import urllib.error
from test_simulation import s


class Expeditions(unittest.TestCase):
    def test_three_floor_party_run_and_map_reuse(self):
        code='RUNTEST'
        room=s.new_room();room['browser_edition']=True
        a=s.new_player({'name':'A','ancestry':'Human'},'run-a')
        b=s.new_player({'name':'B','ancestry':'Human','cls':'Wizard'},'run-b')
        room['players']={'run-a':a,'run-b':b};s.rooms[code]=room
        server=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def call(action,token='run-a',**extra):
            req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api',json.dumps(dict(action=action,room=code,token=token,**extra)).encode())
            try:
                with urllib.request.urlopen(req,timeout=3) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as error:return error.code,json.load(error)
        try:
            status,view=call('state')
            self.assertEqual(status,200);self.assertIn('map',view)
            self.assertNotIn('map',call('state',known_map=view['map_key'])[1])
            self.assertEqual(call('start')[0],200)
            _,view=call('start','run-b')
            self.assertEqual(view['expedition']['depth'],1);self.assertFalse(view['safe'])
            self.assertEqual(call('descend')[0],400)
            first_seed=view['seed']
            for depth in range(1,4):
                room['enemies']=[]
                for hero in (a,b):hero['hp']=max(1,hero['maxhp']-25)
                s.update(room,time.monotonic(),.05)
                self.assertTrue(room['safe'])
                self.assertEqual(a['hp'],a['maxhp'])
                view=call('state')[1]
                self.assertEqual(view['expedition']['depth'],depth)
                out=view['descent'];self.assertTrue(out['available'])
                self.assertEqual(out['final'],depth==3)
                self.assertEqual(call('start')[0],400)
                self.assertEqual(call('descend')[0],400)
                if depth<3:self.assertEqual(call('return_sanctuary')[0],400)
                # Arrive at the actual exit from a walkable adjoining tile.
                for hero in (a,b):
                    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
                        x,y=out['x']+dx,out['y']+dy
                        if s.walk(room,x,y):hero.update(x=x,y=y,a=math.atan2(-dy,-dx));break
                self.assertTrue(call('descend')[1]['safe'])
                status,next_view=call('descend','run-b')
                self.assertEqual(status,200)
                if depth<3:
                    self.assertFalse(next_view['hub']);self.assertFalse(next_view['safe'])
                    self.assertEqual(next_view['expedition']['depth'],depth+1)
                else:self.assertTrue(next_view['hub']);self.assertTrue(next_view['safe'])
            self.assertNotEqual(room['seed'],first_seed)
            restored=s.new_room(code)
            self.assertTrue(restored['hub']);self.assertEqual(restored['floor'],3)
            self.assertEqual(call('state')[1]['gateways'][-1]['floor'],4)
        finally:
            server.shutdown();server.server_close();thread.join();s.rooms.pop(code,None)

    def test_class_loot_and_casting_effects(self):
        for cls in s.CLASSES:
            p=s.new_player({'cls':cls},'loot-'+cls)
            for index in range(35):
                gear=s.roll_loot(p,5,boss={'kind':'Dragon','element':'Frost'})
                self.assertIn(gear['kind'],{s.CLASSES[cls][3],s.SIDEARMS[cls],'Armor',*({'Greatsword','Warhammer'} if cls in ('Warrior','Berserker','Paladin') else set())})
                self.assertNotEqual(gear['enchant'],'None')
                if gear['kind'] in ('Staff','Scepter'):self.assertIn(gear['enchant'],s.CASTER_LOOT)
                elif gear['kind']=='Armor':self.assertIn(gear['enchant'],(*s.ARMOR_LOOT,'Attunement'))
                elif cls!='Spellsword':self.assertIn(gear['enchant'],s.MARTIAL_LOOT)
                self.assertEqual(gear['affinity'],'Frost')
        r=s.new_room();p=s.new_player({'cls':'Wizard','ancestry':'Human'},'cast-enchant')
        r['players']={'cast-enchant':p}
        now=time.monotonic();s.combat_action('spell',p,r,now)
        damage=p['strike']['damage'];delay=p['strike']['at']-now;cost=p['maxmana']-p['mana']
        p.update(strike=None,last=0,mana=p['maxmana']);p['weapon']['enchant']='Channeling';s.combat_action('spell',p,r,now)
        self.assertGreater(p['strike']['damage'],damage)
        p.update(strike=None,last=0,mana=p['maxmana']);p['weapon']['enchant']='Quickcast';s.combat_action('spell',p,r,now)
        self.assertLess(p['strike']['at']-now,delay)
        p.update(strike=None,last=0,mana=p['maxmana']);p['weapon']['enchant']='Focus';s.combat_action('spell',p,r,now)
        self.assertLess(p['maxmana']-p['mana'],cost)

    def test_new_layouts_and_merchant(self):
        for version in range(17,21):
            for seed in range(50):
                m=s.dungeon(seed,version)
                self.assertEqual(m,s.dungeon(seed,version))
                self.assertEqual(len(s.distance_map({'map':m},2.5,2.5)),sum(row.count('.') for row in m))
                if version%2==0:self.assertTrue(any(all(m[y+dy][x+dx]=='.' for dx in range(-3,4) for dy in range(-3,4)) for x in range(10,42) for y in range(10,30)))
        r=s.new_room();p=s.new_player({},'shop-test');p['gold']=200
        s.sanctuary('purchase_supply',{'value':'bag'},'shop-test',p,r)
        self.assertEqual(s.capacity(p),24);self.assertEqual(p['gold'],50)
        s.sanctuary('purchase_supply',{'value':'potion'},'shop-test',p,r)
        self.assertEqual(p['potions'],1)
        p['weapon']['durability']=21
        s.sanctuary('repair_gear',{'slot':'weapon'},'shop-test',p,r)
        self.assertEqual(p['weapon']['durability'],30);self.assertEqual(p['gold'],39)

    def test_enemy_awareness(self):
        r=s.new_room();r.update(browser_edition=True,hub=False,safe=False,wave=1)
        p=s.new_player({'ancestry':'Human'},'aware-test');r['players']={'aware-test':p}
        origin=s.distance_map(r,2.5,2.5);x,y=max(origin,key=origin.get)
        e=s.enemy_record('Skeleton',1,x+.5,y+.5,40);r['enemies']=[e]
        now=time.monotonic();s.update(r,now,.05)
        self.assertEqual((e['x'],e['y']),(x+.5,y+.5));self.assertFalse(e.get('alert',False))
        p.update(x=e['x'],y=e['y']);s.update(r,now+.1,.05)
        self.assertTrue(e.get('alert'))


if __name__=='__main__':unittest.main()
