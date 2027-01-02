"""New BuckMe deposits split as picked, and the Money tab's amounts on buttons."""
from pathlib import Path
import unittest

import synth  # noqa: F401  (adds engine/ to sys.path)
import copyedits
import money as M
import test_money_pending as T

JS = (Path(__file__).resolve().parents[1] / 'ui' / 'app.js').read_text('utf-8')


def change(b, *lots, **more):
    x = T.item_of(b, 'pending')
    return dict({'inv': x['inv'], 'idx': x['idx'], 'value': x['value'], 'newValue': x['value'] + sum(t for t, _ in lots),
                 'deposits': [{'total': t, 'each': e} for t, e in lots]}, **more)


class Deposits(unittest.TestCase):
    def test_split_as_picked(self):
        b = T.make_save()
        out, _ = M.patch(b, [change(b, (500000, 10000), (12345, 5000))])
        x = T.item_of(out, 'pending')
        self.assertEqual((x['value'], x['entries']), (512345, 53))
        self.assertEqual(sorted(d['amount'] for d in x['deposits']), [2345, 5000, 5000] + [10000] * 50)
        self.assertTrue(all(d['own'] for d in x['deposits']))

    def test_what_is_waiting_stays(self):
        b = T.make_save()
        one, _ = M.patch(b, [change(b, (30000, 30000))])
        two, _ = M.patch(one, [change(one, (9000, 3000))])
        self.assertEqual([d['amount'] for d in T.item_of(two, 'pending')['deposits']], [3000, 3000, 3000, 30000])

    def test_refused(self):
        b = T.make_save()
        x = T.item_of(b, 'pending')
        bad = [change(b, (100, x['chunkSize'] + 1)), change(b, (101, 1)), change(b, (100, 10), newValue=5), change(b, (0, 10)),
               dict(change(b, (100, 10)), deposits=[]), dict(change(b, (100, 10)), deposits=[{'total': 100}])]
        for c in bad:
            with self.assertRaises(M.SaveError):
                M.patch(b, [c])
        full, _ = M.patch(b, [change(b, (100, 1))])
        with self.assertRaises(M.SaveError):
            M.patch(full, [change(full, (1, 1))])                      # the queue has its 100 already
        bank = T.item_of(b, 'bank')
        with self.assertRaises(M.SaveError):
            M.patch(b, [dict(change(b, (100, 10)), idx=bank['idx'], value=bank['value'], newValue=bank['value'] + 100)])

    def test_copied_on_top_of_what_the_other_save_waits_for(self):
        a = T.make_save()
        b, _ = M.patch(a, [change(a, (700, 700))])
        got = copyedits._money(a, b, [change(a, (1000, 100))], [])
        self.assertEqual((got[0]['newValue'], got[0]['deposits']), (1700, [{'total': 1000, 'each': 100}]))
        self.assertEqual(T.item_of(M.patch(b, got)[0], 'pending')['entries'], 11)

    def test_the_buttons_are_the_games_limits(self):
        caps, total = [], 0
        for _, _, cap in M.CHECKING_BOXES:
            total += cap
            caps.append(total)
        self.assertIn(str(caps) + '.map(', JS)
        caps, total = [], 0
        for _, _, cap in M.ACCOUNTS['savings'][1]:
            total += cap
            caps.append(total)
        self.assertIn(str(caps) + '.map(', JS)


if __name__ == '__main__':
    unittest.main()
