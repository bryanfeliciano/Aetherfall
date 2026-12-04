"""Character ownership, shared account vault and private party integration."""
import json
import threading
import urllib.request
import urllib.error
import unittest
from test_simulation import s


class PartyTests(unittest.TestCase):
    def test_character_slots_and_party(self):
        server=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        rooms=('PARTYNEW','PARTYSOLO','PARTYOTHER','PARTYTHIRD','PARTYFOURTH')
        def call(action,room='PARTYNEW',token='',**extra):
            req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api',json.dumps(dict(action=action,room=room,token=token,**extra)).encode())
            try:
                with urllib.request.urlopen(req,timeout=3) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as error:return error.code,json.load(error)
        try:
            status,first=call('join',mode='host',create_new=True,name='Ada',cls='Warrior',ancestry='Human',profession='Smithing',talent='Vitality',palette='Crimson',heraldry='Wolf',armor_style='Royal Plate',trim='Gold',guard_style='Ring',grip_style='Cloth',finish='Polished')
            self.assertEqual(status,200);a=first['token'];account=first['account'];self.assertEqual(a,account)
            _,state=call('state',token=a)
            self.assertEqual(state['me']['armor']['heraldry'],'Wolf')
            self.assertEqual(state['me']['maxhp'],140)
            self.assertEqual(state['me']['weapon']['guard'],'Ring')
            self.assertEqual(state['party']['members'][0]['name'],'Ada')
            self.assertEqual(call('join',mode='host',create_new=True)[0],400)
            self.assertEqual(call('join',room='PARTYOTHER',mode='host',create_new=True,hero='Bad',palette='invalid')[0],400)
            self.assertNotIn('PARTYOTHER',s.rooms)
            _,other=call('join',mode='join',create_new=True,name='Bryn',cls='Wizard',ancestry='Elf');b=other['token']
            self.assertEqual(call('state',token=a)[1]['party']['limit'],4)
            self.assertEqual(len(call('state',token=a)[1]['party']['members']),2)
            self.assertEqual(call('party_message',token=b,message='Need healing',ping=True)[0],200)
            self.assertEqual(call('state',token=a)[1]['party']['chat'][-1]['message'],'Need healing')
            self.assertEqual(call('state',token=a)[1]['party']['pings'][0]['message'],'Need healing')
            self.assertEqual(call('party_message',token=b,message='Spam')[0],400)
            self.assertEqual(call('join',room='PARTYOTHER',account=account,create_new=True,mode='host')[0],400)
            self.assertEqual(call('enter_station',token=a,station='bank')[0],200)
            self.assertEqual(call('deposit',token=a)[1]['bank'],8)
            self.assertEqual(call('leave',token=a)[0],200)
            status,second=call('join',room='PARTYSOLO',mode='solo',account=account,create_new=True,name='Ada II',cls='Cleric',ancestry='Human')
            self.assertEqual(status,200);c=second['token']
            self.assertEqual(call('state',room='PARTYSOLO',token=c)[1]['bank'],8)
            self.assertEqual(call('join',room='PARTYSOLO',mode='join',create_new=True)[0],400)
            self.assertEqual(call('leave',room='PARTYSOLO',token=c)[0],200)
            self.assertEqual(call('join',room='PARTYSOLO',mode='join',create_new=True)[0],400)
            chars=call('characters',account=account)[1]['characters']
            self.assertEqual({ch['name'] for ch in chars},{'Ada','Ada II'})
            self.assertEqual(call('characters',account=c)[1]['characters'],[])
            for room in ('PARTYTHIRD','PARTYFOURTH'):
                status,new=call('join',room=room,mode='solo',account=account,create_new=True,name=room)
                self.assertEqual(status,200)
                self.assertEqual(call('leave',room=room,token=new['token'])[0],200)
            self.assertEqual(len(call('characters',account=account)[1]['characters']),4)
            self.assertEqual(call('join',room='PARTYOTHER',mode='host',account=account,create_new=True)[0],400)
            self.assertEqual(call('join',token=b,account=account,mode='join')[0],400)
            self.assertEqual(call('join',token=a,account=account,mode='resume',name='Changed')[0],200)
            self.assertEqual(call('state',token=a)[1]['me']['name'],'Ada')
            self.assertEqual(call('start',token=a)[1]['safe'],True)
            self.assertEqual(call('start',token=b)[1]['safe'],False)
        finally:
            server.shutdown();server.server_close();thread.join()
            for room in rooms:s.rooms.pop(room,None)


if __name__=='__main__':unittest.main()
