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
if __name__=='__main__':unittest.main()
