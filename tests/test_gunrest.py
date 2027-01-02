"""The Guns tab holds every weapon and version of the game: to add, or already there (engine/gunrest.py). A version picked for a
character without its gun brings the gun along (app.js gunBring): what the page sends, written by the engine."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import gungear
import gunrest as GR
import guns
import items
from test_guns_copy_recipes import make_save
from test_guns_keep_rewards import reward_save

JS = (pathlib.Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text(encoding='utf-8')


class Whole(unittest.TestCase):
    def saves(self):
        return {'new': make_save(), 'rewards': reward_save()}

    def test_nothing_is_just_missing(self):
        for name, b in self.saves().items():
            G = guns.read(b)
            seen = {x['id'] for k in ('weapons', 'left') for x in G['standoutList'][k]} | {x['id'] for x in G['standoutMissing']}
            for c in G['characters']:
                for k in ('offered', 'experimental', 'rest', 'held', 'variants', 'left', 'experimentalLeft'):
                    seen |= {x['id'] for x in c[k]}
            self.assertEqual([e['t'] for t in (GR.WEAPONS, GR.KITS) for e in t.values() if e['id'] not in seen], [], name)

    def test_the_ones_no_list_names_are_written_with_their_gun(self):
        b = make_save()
        left = guns.read(b)['standoutMissing']
        self.assertIn("Gil's Kalinga .50", [x['label'] for x in left])
        for x in left:
            after = Brought().put(b, guns.read(b), 'jason', x['gun'], x['id'], fit=True)
            jason = next(c for c in guns.read(after)['characters'] if c['key'] == 'jason')
            self.assertIsNone(jason['problem'], x['label'])
            self.assertIn(x['id'], {y['id'] for y in jason['held']}, x['label'])

    def test_what_is_held_is_never_offered(self):
        lucia = next(c for c in guns.read(reward_save())['characters'] if c['key'] == 'lucia')
        held = {x['label'] for x in lucia['held']}
        self.assertLessEqual({"Tyrone's W-10", 'Little Friend W-10', 'Cursed Knife'}, held)
        self.assertFalse({x['id'] for x in lucia['held']} & {x['id'] for k in ('rest', 'offered', 'experimental', 'variants') for x in lucia[k]})

    def test_weapons_of_one_name_are_told_apart(self):
        rest = next(c for c in guns.read(make_save())['characters'] if c['key'] == 'jason')['rest']
        clubs = [x['nth'] for x in rest if x['label'] == 'Golf Club']
        self.assertGreater(len(clubs), 1)
        self.assertEqual(len(set(clubs)), len(clubs))
        self.assertEqual([x['nth'] for x in rest if x['label'] == 'Crowbar'], [None])

    def test_the_plain_ones_are_written(self):
        b = make_save()
        add = [{'owner': c['key'], 'item': x['id']} for c in guns.read(b)['characters'] for x in c['rest']]
        self.assertGreater(len(add), 20)
        for c in guns.read(items.apply(b, {'add': add})[0])['characters']:
            self.assertIsNone(c['problem'])
            self.assertEqual({x['item'] for x in add if x['owner'] == c['key']} - {x['id'] for x in c['held']}, set())


class Brought(unittest.TestCase):
    def put(self, b, view, who, gun, kit, fit=False):
        """As the page does: the gun in its own list when that list has it, else as an item; then the version."""
        c = next(c for c in view['characters'] if c['key'] == who)
        mode = next((m for m, k in (('verified', 'offered'), ('experimental', 'experimental')) if any(g['id'] == gun for g in c[k])), None)
        add = [] if mode else [{'owner': who, 'item': gun}]
        if mode:
            b = guns.apply(b, {who: [gun]} if mode == 'verified' else {'experimental': {who: [gun]}})[0]
        b = items.apply(b, {'add': add + [{'owner': who, 'item': kit, 'gun': gun}]})[0]
        return gungear.apply(b, {'use': [{'owner': who, 'gun': gun, 'item': kit}]})[0] if fit else b

    def test_every_version_with_its_gun(self):
        b = make_save()
        view, n = guns.read(b), 0
        for v in next(c for c in view['characters'] if c['key'] == 'jason')['variants']:
            if not v['hasGun']:
                after = next(c for c in guns.read(self.put(b, view, 'jason', v['gun'], v['id']))['characters'] if c['key'] == 'jason')
                self.assertIsNone(after['problem'], v['label'])
                self.assertLessEqual({v['id'], v['gun']}, {x['id'] for x in after['held']}, v['label'])
                n += 1
        self.assertGreater(n, 40)


class Page(unittest.TestCase):
    def test_both_unless_told_otherwise(self):
        self.assertIn("const gunWho = () => ['lucia', 'jason'].includes(S.keep.gunWho) ? S.keep.gunWho : 'both';", JS)
        self.assertIn('const gunAuto = () => S.keep.gunAuto !== false;', JS)

    def test_the_word_is_beside_the_card(self):
        why = JS[JS.index('function cardWhy('):][:1600]
        self.assertIn('cardSay(li, why', why)
        self.assertNotIn('toast(', why)

    def test_the_picture_opens_and_the_card_picks(self):
        press = JS[JS.index("const photo = e.target.closest('.pic')"):][:500]
        self.assertIn('photo.click(); return;', press)
        self.assertIn('box.click();', press)


if __name__ == '__main__':
    unittest.main()
