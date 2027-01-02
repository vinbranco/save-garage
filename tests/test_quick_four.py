"""Lucia and Jason, Max everything: four more quick actions for both of them (ui/app.js quickMore). Each is the pick its own
section makes, and a button with nothing left to do is off."""
import json
from pathlib import Path
import shutil
import unittest

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CODE = JS[JS.index('  function quickMore('):JS.index('  function quickMoreRow(')]
WORLD = {'clock': {'hour': 22, 'minute': 30},
         'levels': {'characters': [{'key': 'lucia', 'freeze': {'on': False}}, {'key': 'jason', 'freeze': {'on': True}}]},
         'player': {'profileMax': 10, 'strongVests': [500, 1000], 'characters': [
             {'key': 'lucia', 'profile': 3, 'profileLevel': 0, 'vest': {'state': 'can_add'}},
             {'key': 'jason', 'profile': 10, 'profileLevel': 2, 'vest': {'state': 'stored', 'canWear': True, 'max': 150, 'armour': 150}}]}}
RUN = '''const S = {world: {f: %s}}, D = {world: %s}, draftOf = () => D, quickRun = (file, go) => go();
%s
const ids = %s, out = {};
for (const id of ids) quickMoreRun('f', id);
for (const id of ['freeze', 'profile', 'vest', 'seven']) out[id] = quickMore(S.world.f, D.world, id).length;
console.log(JSON.stringify({d: D.world, left: out}));'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Four(unittest.TestCase):
    def press(self, *ids, draft=None, world=WORLD):
        r = nodescript.run(['node', '-e', RUN % (json.dumps(world), json.dumps(draft or {}), CODE, json.dumps(ids))], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_each_one_does_its_own(self):
        self.assertEqual(self.press('freeze')['d'], {'levels': {'lucia': {'freeze': 1}}})                     # Jason's is on already
        self.assertEqual(self.press('profile')['d'], {'lucia': {'profile': 10}, 'jason': {'profileLevel': 0}})
        self.assertEqual(self.press('vest')['d'], {'lucia': {'vest': True, 'strongVest': 1000}, 'jason': {'wearVest': True, 'strongVest': 1000}})
        self.assertEqual(self.press('seven')['d'], {'time': {'hour': 7, 'minute': 0}})

    def test_nothing_left_after(self):
        self.assertEqual(self.press('freeze', 'profile', 'vest', 'seven')['left'], {'freeze': 0, 'profile': 0, 'vest': 0, 'seven': 0})

    def test_a_pick_that_says_otherwise_gives_way(self):
        got = self.press('profile', 'vest', draft={'lucia': {'profileForce': True, 'removeVest': True, 'armour': 5}})['d']['lucia']
        self.assertEqual(got, {'profile': 10, 'vest': True, 'strongVest': 1000, 'armour': 5})

    def test_a_clock_moved_by_hand_is_put_back_on_the_same_day(self):
        world = dict(WORLD, clock={'hour': 7, 'minute': 0})
        self.assertEqual(self.press('seven', draft={'time': {'hour': 7, 'minute': 0, 'days': 2}}, world=world)['d'], {})


if __name__ == '__main__':
    unittest.main()
