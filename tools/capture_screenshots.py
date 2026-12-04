"""Reproducible game-renderer captures with an in-memory save and seeded scenes."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['AETHER_DB'] = ':memory:'
import server as s

s.rng.seed(1842)
output = ROOT / 'docs' / 'screenshots'
output.mkdir(parents=True, exist_ok=True)

def capture(room, player, name):
    state = s.snapshot(room, 'preview', player)
    state['stations'] = [entry for entry in state['stations'] if entry['id'] in s.BROWSER_STATIONS]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'state.json'
        path.write_text(json.dumps(state))
        subprocess.run(['node', str(ROOT / 'tools' / 'capture_frame.js'), str(path), str(output / (name + '.png'))], check=True)

def view_target(room, p, x, y, distance):
    options = []
    for (tx, ty) in s.distance_map(room, 2.5, 2.5):
        vx, vy = tx + .5, ty + .5
        d = math.hypot(x-vx, y-vy)
        if 1.8 < d < 6 and s.sight(room, vx, vy, x, y):
            options.append((abs(d-distance), vx, vy))
    if options:
        _, p['x'], p['y'] = min(options)
    p['a'] = math.atan2(y-p['y'], x-p['x'])

room = s.new_room()
p = s.new_player({'name':'Preview','ancestry':'Human','cls':'Warrior'}, 'preview')
room['players']['preview'] = p
room['browser_edition'] = True
p.update(x=4.5,y=9.5,a=0)
capture(room,p,'cathedral')
smith=s.STATIONS['blacksmith']
p.update(x=smith['x']+.25,y=smith['y']+2.0,a=math.atan2(-2.0,-.25))
capture(room,p,'blacksmith')
s.spawn(room)
target=room['enemies'][0]
view_target(room,p,target['x'],target['y'],3)
target.update(a=math.atan2(p['y']-target['y'],p['x']-target['x']),animation='windup',animation_at=p['seen']-.44,animation_until=p['seen']+.18,windup=p['seen']+.18)
capture(room,p,'crypt-combat')
room['floor']=3
room['theme']=s.theme_for_floor(3)
room['generator_version']=s.generator_for_floor(3)
room['map']=s.dungeon(room['seed'],room['generator_version'],room['theme'])
s.spawn(room,advance=False)
boss=next(e for e in room['enemies'] if e.get('boss'))
view_target(room,p,boss['x'],boss['y'],4.5)
boss.update(a=math.atan2(p['y']-boss['y'],p['x']-boss['x']),animation='windup',animation_at=p['seen']-.45,animation_until=p['seen']+.5,windup=p['seen']+.5)
capture(room,p,'manticore')
