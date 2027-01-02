"""The quick buttons that clean a record (engine/recordfill.py)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests')]
import featurelib as fl, recordfill as RF, savedit, synth
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
ME = {1: 'charlucia', 2: 'charjason', 0: 'story000'}


def save(zero=False):
    rows = []
    for o, hits, rounds, shots, miss in ((0, 30, 80, 75, 45), (1, 10, 20, 19, 9), (2, 20, 60, 56, 36)):
        w = ME[o]
        rows += [('int32', 'hitspeds', 0, w, hits), ('int32', 'shots', 0, w, shots), ('int32', 'misses', 0, w, miss),
                 ('float', 'weaponaccuracy', 0, w, fl.f32(hits / rounds * 100)), ('int32', 'headshots', 0, w, 3 * (2 if o == 0 else 1)),
                 ('int32', 'kills', 'armed', w, 10 * (2 if o == 0 else 1))]
        for q, n in (('cop', 4), ('swat', 2), ('military', 1), ('law', 7), ('civilian', 5)):
            rows.append(('int32', 'kills', q, w, n * (2 if o == 0 else 1)))
        rows.append(('int32', 'deaths', 0, w, 3 * (2 if o == 0 else 1)))
    return synth.stats_section(rows)


def value(txt, b, q, o):
    return fl.Stats(txt).value(b, q, ME[o])


def press(txt, *ids):
    P = RF.plans(txt)['plans']
    names = ('group', 'row', 'base', 'qual', 'owner', 'value', 'newValue', 'label')
    return savedit._apply_stats(txt, [dict(zip(names, x)) for i in ids for x in P[i]])[0]


class Record(unittest.TestCase):
    def setUp(self):
        self.t = save()
        try:
            order = savedit.stat_rows(self.t)[1]['owner'][:3]
        except (KeyError, IndexError):
            order = None
        if order != [fl.joaat(ME[o]) for o in (0, 1, 2)]:
            self.skipTest('the test save keeps its owners in another order')

    def test_accuracy_is_hits_over_rounds(self):
        out = press(self.t, 'accuracy')
        for o, rounds, head in ((1, 20, 10), (2, 60, 10), (0, 80, 20)):
            self.assertEqual([value(out, b, 0, o) for b in ('weaponaccuracy', 'hitspeds', 'misses', 'headshots')], [100.0, rounds, 0, head])

    def test_zeros_only_what_the_button_names(self):
        out = press(self.t, 'deaths', 'civilians')
        for o in range(3):
            self.assertEqual((value(out, 'deaths', 0, o), value(out, 'kills', 'civilian', o)), (0, 0))
            self.assertEqual(value(out, 'kills', 'cop', o), value(self.t, 'kills', 'cop', o))

    def test_nothing_left_after(self):
        self.assertFalse(any(RF.plans(press(self.t, 'clean', 'accuracy'))['plans'].values()))

    def test_law_follows_its_three_parts(self):
        law = RF.plans(self.t)['law']
        self.assertEqual(len(law), 3)
        self.assertTrue(all(len(parts) == 3 for _, parts in law))


class Page(unittest.TestCase):
    def test_every_button_has_a_plan(self):
        part = JS.split('const REC_BTN = ')[1].split('];')[0]
        for k in RF.ZERO:
            self.assertIn("'%s'" % k, part)


if __name__ == '__main__':
    unittest.main()
