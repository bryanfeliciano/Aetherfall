"""Cooperative workshop ownership, authorization and persistence regressions."""
import json
import threading
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
import time
import unittest

# Reuse isolated simulation server and database.
from test_simulation import s


class Workshop(unittest.TestCase):
    def setUp(self):
        for token in ('workshop-owner','workshop-smith','workshop-stranger'):
            s.db.execute('DELETE FROM profiles WHERE token=?',(token,))
        self.room=s.new_room()
        self.owner=s.new_player({'name':'Owner'},'workshop-owner')
        self.smith=s.new_player({'name':'Smith'},'workshop-smith')
        self.stranger=s.new_player({'name':'Stranger'},'workshop-stranger')
        self.room['players']={'workshop-owner':self.owner,'workshop-smith':self.smith,'workshop-stranger':self.stranger}
        self.owner['resources']={key:10 for key in s.RESOURCE_NAMES}
        self.owner['items']=[s.item('Warrior',kind='Axe')]
        self.gear=self.owner['items'][0]
        self.smith['profession']='Smithing'
        self.at_station('forge')

    def at_station(self,key):
        info=s.STATIONS[key]
        self.smith.update(station=key,x=info['x'],y=info['y'])

    def request(self,operation='recipe',value='Steel',**extra):
        s.sanctuary('request_equipment',dict(recipient=self.smith['public_id'],item=self.gear['id'],operation=operation,value=value,**extra),'workshop-owner',self.owner,self.room)
        return self.room['equipment_orders'][0]

    def respond(self,action,order,who='smith'):
        hero=getattr(self,who)
        s.sanctuary(action,{'id':order['id']},'workshop-'+who,hero,self.room)

    def test_targeted_fulfillment_and_ownership(self):
        order=self.request()
        self.assertEqual(len(self.owner['items']),1)
        self.assertFalse(self.smith['items'])
        self.assertEqual(self.owner['resources']['ore'],10-order['cost']['ore'])
        self.assertEqual(s.snapshot(self.room,'workshop-stranger',self.stranger)['equipment_orders'],[])
        for action in ('sell','list','salvage'):
            with self.assertRaises(ValueError):
                s.sanctuary(action,{'item':self.gear['id'],'price':1},'workshop-owner',self.owner,self.room)
        with self.assertRaises(ValueError):self.respond('accept_equipment',order,'stranger')
        with self.assertRaises(ValueError):self.respond('cancel_equipment',order,'smith')
        self.smith['station']=None
        with self.assertRaises(ValueError):self.respond('accept_equipment',order)
        self.at_station('forge')
        # Equipment may move between the owner's slots, but its ID cannot change.
        s.equip_item(self.owner,self.gear)
        with self.assertRaises(ValueError):
            s.sanctuary('craft',{'slot':'weapon','value':'Silver'},'workshop-owner',self.owner,self.room)
        self.respond('accept_equipment',order)
        self.assertEqual(self.owner['weapon']['id'],order['target'])
        self.assertEqual(self.owner['weapon']['material'],'Steel')
        self.assertEqual(self.smith['profession_levels']['Smithing'],1)
        self.assertFalse(self.smith['items'])
        self.assertFalse(self.owner['equipment_escrow'])
        with self.assertRaises(ValueError):self.respond('accept_equipment',order)

    def test_enchant_decline_and_cancel(self):
        self.smith['profession']='Enchanting';self.at_station('enchant')
        initial=dict(self.owner['resources'])
        order=self.request('word','Storm',modifier='Potent')
        self.assertEqual(self.owner['resources']['essence'],7)
        self.respond('reject_equipment',order)
        self.assertEqual(self.owner['resources'],initial)
        order=self.request('word','Storm',modifier='Potent')
        self.respond('cancel_equipment',order,'owner')
        self.assertEqual(self.owner['resources'],initial)
        order=self.request('word','Storm',modifier='Potent')
        self.respond('accept_equipment',order)
        self.assertEqual(self.gear['enchant'],'Storm')
        self.assertEqual(self.gear['word_modifier'],'Potent')
        self.assertEqual(self.owner['resources']['essence'],7)

    def test_timeout_departure_and_restart(self):
        initial=dict(self.owner['resources'])
        order=self.request();order['expires']=time.monotonic()-1
        s.expire_equipment_orders(self.room,time.monotonic())
        self.assertEqual(self.owner['resources'],initial)
        order=self.request()
        self.smith['seen']=time.monotonic()-26
        s.expire_equipment_orders(self.room,time.monotonic())
        self.assertEqual(self.owner['resources'],initial)
        self.smith['seen']=time.monotonic()
        order=self.request()
        s.refund_orders(self.room,self.smith)
        self.assertEqual(self.owner['resources'],initial)
        order=self.request()
        # A persisted escrow is refunded when joining a new server process.
        restored=s.new_player({},'workshop-owner')
        self.assertEqual(restored['resources'],initial)
        self.assertFalse(restored['equipment_escrow'])
        self.assertEqual(restored['items'][0]['id'],self.gear['id'])
        s.spawn(self.room)
        self.assertEqual(self.owner['resources'],initial)
        self.assertFalse(self.room['equipment_orders'])

    def test_http_accept_once(self):
        code='WORKSHOPHTTP'
        s.rooms[code]=self.room
        server=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def call(action,who,**args):
            payload=dict(action=action,room=code,token='workshop-'+who,**args)
            request=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api',json.dumps(payload).encode())
            try:
                with urllib.request.urlopen(request,timeout=3) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as error:return error.code,json.load(error)
        try:
            status,state=call('request_equipment','owner',recipient=self.smith['public_id'],item=self.gear['id'],operation='recipe',value='Steel')
            self.assertEqual(status,200)
            order=state['equipment_orders'][0]
            self.assertEqual(call('accept_equipment','stranger',id=order['id'])[0],400)
            self.assertEqual(call('state','smith')[1]['equipment_orders'][0]['id'],order['id'])
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda _:call('accept_equipment','smith',id=order['id'])[0],range(2)))
            self.assertEqual(sorted(results),[200,400])
            self.assertEqual(call('state','owner')[1]['me']['items'][0]['material'],'Steel')
            self.assertEqual(call('state','smith')[1]['me']['profession_levels']['Smithing'],1)
        finally:
            server.shutdown();server.server_close();thread.join()
            s.rooms.pop(code,None)

    def test_validation(self):
        self.smith['station']=None
        with self.assertRaises(ValueError):self.request()
        self.at_station('forge')
        with self.assertRaises(ValueError):self.request('word','Storm',modifier='Potent')
        self.owner['resources']['ore']=0
        with self.assertRaises(ValueError):self.request()
        self.assertFalse(self.owner['equipment_escrow'])

if __name__=='__main__':unittest.main()
