"""Authoritative NPC commission tests using actual HTTP and persistent profiles."""
import json
import threading
import unittest
import urllib.request
import urllib.error
from test_simulation import s


class Blacksmith(unittest.TestCase):
    def test_commission_http(self):
        code='SMITHTEST'
        token='smith-test'
        room=s.new_room()
        room['browser_edition']=True
        p=s.new_player({'cls':'Wizard','ancestry':'Human'},token)
        p.update(gold=100,x=2.5,y=7.5,a=0)
        p['resources'].update(ore=3,coal=2)
        room['players'][token]=p
        s.rooms[code]=room
        server=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def call(action,**extra):
            req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api',json.dumps(dict(action=action,room=code,token=token,**extra)).encode())
            try:
                with urllib.request.urlopen(req,timeout=3) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as error:return error.code,json.load(error)
        try:
            self.assertNotIn('smith',call('state')[1])
            self.assertEqual(call('commission_weapon',recipe='Steel|Staff')[0],400)
            status,view=call('enter_station',station='blacksmith')
            self.assertEqual(status,200)
            recipe=next(r for r in view['smith']['recipes'] if r['id']=='Steel|Staff')
            self.assertTrue(recipe['craftable'])
            self.assertGreater(recipe['stats']['damage'],view['smith']['current']['weapon']['damage'])
            self.assertNotIn('smith',call('state',known_smith=view['smith_key'])[1])
            self.assertEqual(call('commission_weapon',recipe='fake')[0],400)
            self.assertEqual(call('craft',value='Steel')[0],400)
            old_id=p['weapon']['id']
            status,result=call('commission_weapon',recipe=recipe['id'],gold=0)
            self.assertEqual(status,200)
            self.assertEqual(p['gold'],75)
            self.assertEqual(p['resources']['ore'],0)
            self.assertEqual(p['resources']['coal'],0)
            self.assertEqual(p['weapon']['id'],old_id)
            self.assertEqual(p['items'][-1]['material'],'Steel')
            self.assertEqual(s.smith_stats(p,p['items'][-1]),recipe['stats'])
            self.assertEqual(s.profile(token)['items'][-1]['id'],p['items'][-1]['id'])
            self.assertNotEqual(view['smith_key'],result['smith_key'])
            self.assertEqual(call('commission_weapon',recipe=recipe['id'])[0],400)
            self.assertEqual(p['gold'],75)
            self.assertEqual(call('exit_station')[0],200)
            self.assertNotIn('smith',call('state')[1])
        finally:
            server.shutdown()
            server.server_close()
            s.rooms.pop(code,None)

    def test_material_rewards_and_capacity(self):
        p=s.new_player({'cls':'Wizard'},'smith-drop')
        r=s.new_room();r['browser_edition']=True;r['wave']=3
        s.smith_drops(p,r,4)
        self.assertEqual(sum(p['resources'].values()),4)
        s.award_mythic(p,{'kind':'Dragon','element':'Flame'},False)
        self.assertEqual(p['mythic_materials']['DragonScale:Flame'],1)
        p['gold']=500;p['resources']['ore']=4
        recipe=next(x for x in s.smith_catalog(p)['recipes'] if x['id']=='DragonScale:Flame|Staff')
        self.assertTrue(recipe['craftable'])
        self.assertEqual(recipe['stats']['mana'],80)
        self.assertEqual(recipe['stats']['cast'],85)
        p['items']=[s.item(p['cls']) for _ in range(s.capacity(p))]
        with self.assertRaises(ValueError):s.commission_weapon(p,recipe['id'])
        self.assertEqual(p['gold'],500)
        self.assertEqual(p['mythic_materials']['DragonScale:Flame'],1)
        p['items'].pop()
        s.commission_weapon(p,recipe['id'])
        self.assertEqual(p['items'][-1]['affinity'],'Flame')
        self.assertEqual(p['mythic_materials']['DragonScale:Flame'],0)
