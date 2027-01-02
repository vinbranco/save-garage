"""Names and lines that the page writes from the engine's data are said in the page's language: map categories, cheats, trophy
requirements, kinds of gun, hideout places and shop types. Each has its text in every language."""
import json
from pathlib import Path
import shutil
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import synth  # noqa: F401  (puts engine/ on the path)
import discovery
import gangs
import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
MAP = (ROOT / 'ui' / 'map3d' / 'map3d.js').read_text('utf-8')
LANGS = {f.stem: json.loads(f.read_text('utf-8')) for f in (ROOT / 'ui' / 'i18n').glob('*.json')}


def part(start, end):
    i = JS.index(start)
    return JS[i:JS.index(end, i)]


class Texts(unittest.TestCase):
    def missing(self, texts):
        return {lang: m for lang, d in LANGS.items() if (m := sorted(t for t in texts if t not in d))}

    def test_every_language_has_them(self):
        self.assertEqual(len(LANGS), 17)
        places = {x[4] for x in gangs.LOCATIONS if x[4]}
        self.assertGreater(len(places), 20)
        self.assertEqual(self.missing(places), {})
        shops = {x[2] for v in vars(discovery).values() if isinstance(v, dict) for x in v.values() if isinstance(x, tuple) and len(x) == 4 and x[3] == 'place'}
        self.assertGreater(len(shops), 20)
        self.assertEqual(self.missing(shops - {"Pay 'n' Spray"}), {})             # a name

    def test_a_line_in_english_stays_as_it_is(self):
        for d in LANGS.values():
            self.assertFalse([k for k in ('Steal a Rhino tank and use it in combat.', 'Find a strange event in Leonida.') if d.get(k) in (None, '', k)])

    def test_the_page_asks_for_them(self):
        self.assertIn('${esc(T(x.hint))}', JS)
        self.assertIn('${esc(T(x.label))} ${x.found}/${x.locations}', JS)
        self.assertIn('iconSvg(c, 20)}<span class="lm3-cname" data-no-i18n>${esc(cn(c))}</span>', MAP)


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Parts(unittest.TestCase):
    def say(self, code, what):
        words = {'Revolver ammo': 'R-ammo', 'Cash': 'Money', 'Scans': 'Scanned', 'Military pistol': 'Army pistol', '(burst)': '(3 shots)'}
        r = nodescript.run(['node', '-e', 'const W = %s, T = x => W[x] ?? x;%s;console.log(JSON.stringify(%s))' % (json.dumps(words), code, what)], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_label_by_its_parts(self):
        code = part('  function sayLabel(l) {', '\n  }\n') + '\n}'
        self.assertEqual(self.say(code, "['Revolver ammo, Lucia', 'Cash (Jason)', 'Scans: Peewees', 'Tyrone\\'s W-10', null].map(sayLabel)"),
                         ['R-ammo, Lucia', 'Money (Jason)', 'Scanned: Peewees', "Tyrone's W-10", ''])

    def test_the_kind_of_gun(self):
        self.assertEqual(self.say(part('  const kindSay = ', '\n'), "['Military pistol (burst)', 'Military pistol', ''].map(kindSay)"), ['Army pistol (3 shots)', 'Army pistol', ''])


if __name__ == '__main__':
    unittest.main()
