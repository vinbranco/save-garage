"""Refill everything also brings back a thrown weapon that was used up (ui/app.js rfPlan). The game takes the weapon out of the
save with the last one, so there is no ammo row left to fill: it is added as the weapon it is, a pick guns.py already takes."""
import json
from pathlib import Path
import shutil
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import guns
import nodescript
from test_guns_copy_recipes import make_save

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')


def part(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


CODE = '''const S = {detail: {f: INPUT.detail}, world: {}, keep: {}}, D = INPUT.draft, draftOf = () => D, T = x => x, whoName = x => x;
const consWho = x => x || {}, missingAmmoRows = () => 0, consRows = () => 0, consDrops = () => 0, consTo = () => 0, consSet = () => {};
''' + part('  const gunModeList = (', '\n') + '\n' + part('  function setGunPick(', '  function onGun(') + part('  const rfExp = ', '  const rfSnap = ') + '''
const plan = rfPlan('f', ['lucia', 'jason'], INPUT.all);
for (const x of plan) x.go();
console.log(JSON.stringify({plan: plan.map(x => [x.who, x.label, x.to, x.exp]), guns: D.guns || null, again: rfPlan('f', ['lucia', 'jason'], INPUT.all).length}));'''


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Thrown(unittest.TestCase):
    def plan(self, free, every=False, draft=None):
        g = guns.read(make_save())
        detail = {'guns': g, 'consumables': {'characters': [{'key': w, 'itemsFree': free, 'consumables': []} for w in ('lucia', 'jason')]}}
        data = {'detail': detail, 'draft': draft or {}, 'all': every}
        r = nodescript.run(['node', '-e', 'const INPUT = %s;\n%s' % (json.dumps(data), CODE)], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_used_up_ones_come_back_and_are_written(self):
        got = self.plan(50)
        self.assertEqual({(w, l) for w, l, _, _ in got['plan']}, {('lucia', 'Frag Grenade'), ('lucia', 'Sticky Bomb')})
        self.assertEqual(got['again'], 0)                          # picked already: not counted a second time
        after = guns.read(guns.apply(make_save(), got['guns'])[0])
        lucia = next(c for c in after['characters'] if c['key'] == 'lucia')
        self.assertIsNone(lucia['problem'])
        self.assertEqual([x['label'] for x in lucia['offered'] if x['thrown']], [])

    def test_the_experimental_ones_only_when_asked_for(self):
        got = self.plan(50, every=True)
        more = {(w, l) for w, l, _, x in got['plan'] if x}
        self.assertEqual(more, {(w, l) for w in ('lucia', 'jason') for l in ('Molotov', 'Flash Grenade')} | {('jason', 'Frag Grenade'), ('jason', 'Sticky Bomb')})
        for c in guns.read(guns.apply(make_save(), got['guns'])[0])['characters']:
            self.assertIsNone(c['problem'])
            self.assertEqual([x['label'] for k in ('offered', 'experimental') for x in c[k] if x['thrown']], [])

    def test_never_past_the_free_slots(self):
        self.assertEqual(len(self.plan(2, every=True)['plan']), 2)             # a weapon and its ammo take two: one for each character
        self.assertEqual(self.plan(1, every=True)['plan'], [])

    def test_a_copy_picked_from_the_other_is_left_alone(self):
        ids = [x['id'] for c in guns.read(make_save())['characters'] if c['key'] == 'lucia' for x in c['offered'] if x['thrown']]
        got = self.plan(50, every=True, draft={'guns': {'copy': {'lucia': ids}}})
        self.assertEqual({l for w, l, *_ in got['plan'] if w == 'lucia'}, {'Molotov', 'Flash Grenade'})


if __name__ == '__main__':
    unittest.main()
