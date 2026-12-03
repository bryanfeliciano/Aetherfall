"""Integration tests with isolated SQLite and actual HTTP server."""
import tempfile, subprocess, os, sys, time, json, urllib.request, unittest
from pathlib import Path
from rules import dungeon,spell
class Game(unittest.TestCase):
    def test_connected(self):
        from collections import deque
        for seed in range(20):
            m=dungeon(seed); visited={(1,1)}; q=deque(visited)
            while q:
                x,y=q.popleft()
                for a,b in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
                    if m[b][a]=='.' and (a,b) not in visited: visited.add((a,b));q.append((a,b))
            self.assertEqual(len(visited),sum(row.count('.') for row in m))
        with self.assertRaises(ValueError): spell(['Flame']*5)
    def test_http(self):
        with tempfile.TemporaryDirectory() as d:
            env=dict(os.environ,AETHER_DB=str(Path(d)/'test.db'))
            def start():
                proc=subprocess.Popen([sys.executable,'server.py','--port','18081'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                for _ in range(50):
                    try:
                        urllib.request.urlopen('http://127.0.0.1:18081',timeout=.2).close();return proc
                    except OSError:time.sleep(.05)
                proc.kill();raise RuntimeError('Server failed')
            def call(action,token='',**kwargs):
                req=urllib.request.Request('http://127.0.0.1:18081/api',json.dumps(dict(action=action,token=token,room='TEST',**kwargs)).encode())
                return json.load(urllib.request.urlopen(req))
            proc=start()
            try:
                a=call('join',cls='Warrior')['token'];b=call('join',cls='Wizard',ancestry='Paloma')['token']
                self.assertEqual(len(call('state',a)['others']),1)
                self.assertEqual(call('state',a)['others'][0]['ancestry'],'Paloma')
                with self.assertRaises(urllib.error.HTTPError):call('deposit',a)
                with self.assertRaises(urllib.error.HTTPError):call('enter_station',a,station='forge')
                call('enter_station',a,station='bank')
                with self.assertRaises(urllib.error.HTTPError):call('craft',a,value='Steel',slot='weapon')
                self.assertEqual(call('deposit',a)['bank'],8)
                self.assertEqual(call('withdraw',a)['bank'],3)
                call('exit_station',a)
                self.assertEqual(call('state',a)['me']['grimoire']['1']['runes'],['Flame'])
                loadout=call('state',a)['me']
                sword=loadout['weapon']['id']
                sidearm=loadout['backup_weapon']['id']
                self.assertEqual(loadout['backup_weapon']['kind'],'Short Sword')
                self.assertEqual(call('swap_weapon',a)['me']['weapon']['id'],sidearm)
                self.assertEqual(call('swap_weapon',a)['me']['weapon']['id'],sword)
                self.assertIn(sword,call('toggle_favorite',a,item=sword)['me']['favorites'])
                self.assertEqual(call('activate_favorite',a,item=sword)['me']['weapon']['id'],sword)
                with self.assertRaises(urllib.error.HTTPError):call('activate_favorite',a,item='potion')
                self.assertFalse(call('state',a)['me']['circle_open'])
                self.assertEqual(call('attack',a)['me']['attack_feedback'],'Practice swing')
                self.assertTrue(call('start',a)['safe'])
                self.assertEqual(call('start',b)['wave'],1)
                self.assertEqual(call('state',a)['wave'],1)
                self.assertFalse(call('state',a)['safe'])
                time.sleep(.55)
                self.assertEqual(call('spell',a)['me']['strike']['targets'],1)
                self.assertEqual(call('power',b)['me']['strike']['signature'],'Glacial Sigil')
                self.assertTrue(call('attack',b)['me']['queued_attack'])
                time.sleep(.8)
                self.assertEqual(call('state',b)['me']['animation'],'attack')
                self.assertEqual(call('state',b)['me']['weapon']['durability'],29)
                time.sleep(.1)
                self.assertGreater(call('move',a,a=0,dx=1,dy=0)['me']['x'],2.5)
                original=call('state',a)
            finally: proc.terminate();proc.wait()
            proc=start()
            try:
                self.assertEqual(call('join',a)['token'],a)
                resumed=call('state',a)
                self.assertFalse(resumed['safe']);self.assertEqual(resumed['wave'],original['wave']);self.assertEqual(resumed['seed'],original['seed'])
                self.assertIn(sword,resumed['me']['favorites'])
                self.assertEqual(resumed['me']['backup_weapon']['id'],sidearm)
                self.assertEqual(call('join',b)['token'],b)
                self.assertEqual(len(call('state',a)['others']),1)
                self.assertEqual(call('state',a)['others'][0]['ancestry'],'Paloma')
                self.assertEqual(call('state',a)['bank'],3)
                self.assertEqual(call('state',a)['me']['runes'],['Flame'])
                self.assertEqual(call('state',a)['me']['spell_form'],'Bolt')
                self.assertEqual(call('state',a)['me']['spell_modifier'],'None')
            finally:proc.terminate();proc.wait()
if __name__=='__main__':unittest.main()
