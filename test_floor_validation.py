import math
import time
import unittest
from unittest.mock import patch
from test_simulation import s

class ValidatedFloors(unittest.TestCase):
    def test_dud_recovers_and_all_targets_reachable(self):
        for floor in range(1,25):
            r=s.new_room();r.update(floor=floor,browser_edition=True,theme=s.theme_for_floor(floor),generator_version=s.generator_for_floor(floor))
            r['map']=['#####','#####','##.##','#####','#####']
            p=s.new_player({},'scout-fixture');r['players']={'scout-fixture':p}
            s.spawn(r)
            reachable=s.distance_map(r,2.5,2.5)
            for e in r['enemies']:self.assertIn((int(e['x']),int(e['y'])),reachable)
            out=s.floor_exit(r);self.assertIn((int(out['x']),int(out['y'])),reachable)
            if s.boss_for(floor):
                self.assertTrue(any(e.get('boss') for e in r['enemies']))
                if s.boss_for(floor)=='Lich':self.assertTrue(any(e['kind']=='Phylactery' for e in r['enemies']))
                if s.boss_for(floor)=='Hydra':self.assertEqual(sum(e['kind']=='Hydra Head' for e in r['enemies']),5)
            else:
                lead=r['enemies'][0];self.assertTrue(lead['alert']);self.assertEqual(reachable[int(lead['x']),int(lead['y'])],5)
    def test_bounded_fallback(self):
        real=s.dungeon
        def candidate(seed,version,theme):
            return real(seed,version,theme) if version==18 else ['#####']*5
        r=s.new_room();r.update(map=['#####']*5,floor=3,generator_version=10)
        with patch.object(s,'dungeon',side_effect=candidate):
            s.validate_floor(r)
        self.assertEqual(r['generator_version'],18)
        self.assertTrue(s.floor_is_playable(r))
    def test_gate_to_final_extraction(self):
        r=s.new_room();r['browser_edition']=True
        t='validated-gate';p=s.new_player({},t);r['players'][t]=p
        gate=s.gateways(r)[0];p.update(x=gate['x']-.5,y=gate['y'],a=0)
        s.enter_gate(r,p,1)
        for depth in (1,2,3):
            self.assertEqual(r['floor'],depth);self.assertTrue(r['enemies'])
            if depth==3:self.assertTrue(any(e['kind']=='Manticore' for e in r['enemies']))
            for _ in range(3):
                for e in list(r['enemies']):s.defeat(r,t,p,e)
            s.update(r,time.monotonic(),.05);out=s.floor_exit(r);self.assertTrue(out['available'])
            p.update(x=out['x']-.15,y=out['y'],a=0);s.descend_floor(r,p)
        self.assertTrue(s.in_hub(r));self.assertEqual(r['cleared'],3)
