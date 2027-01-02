"""The job log as a terminal (ui/app.js logRow, termFoot, termUp)."""
import json
from pathlib import Path
import shutil
import unittest

import nodescript

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'ui' / 'app.js').read_text('utf-8')
CODE = JS[JS.index('  const logRow = text => {'):JS.index('  const logBlock = job => ')]
HEAD = "const esc = s => String(s).replace(/</g, '&lt;'), ic = n => '[' + n + ']', STAGE = {downloading: 'Downloading'};"


@unittest.skipUnless(shutil.which('node'), 'Node.js is not installed')
class Terminal(unittest.TestCase):
    def js(self, what):
        r = nodescript.run(['node', '-e', HEAD + CODE + ';console.log(JSON.stringify(%s))' % what], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_row_keeps_its_text(self):
        line = '2027-01-02 04:33:53.2    +0.7s  stage: <ready>'
        plain = self.js("logRow(%s).replace(/<[^>]+>/g, '')" % json.dumps(line))
        self.assertEqual(plain, line.replace('<', '&lt;'))

    def test_the_kinds(self):
        for text, kind in (('stage: transferring', 'step'), ('Key service: answered in 1.8 s', 'good'), ('Key service: failed once', 'bad'), ('[tcp] x', 'wire')):
            self.assertIn('class="tl is-%s"' % kind, self.js('logRow(%s)' % json.dumps(text)))
        self.assertIn('class="tl"', self.js('logRow("words")'))

    def test_the_last_row(self):
        live = self.js("termFoot({status: 'running', stage: 'downloading', progress: {files: 9, total: 18}})")
        for x in ('term-spin', 'Downloading', 'width: 50%', '9/18'):
            self.assertIn(x, live)
        self.assertNotIn('term-bar', self.js("termFoot({status: 'running', stage: 'x'})"))
        self.assertIn('is-good', self.js("termFoot({status: 'done'})"))
        self.assertNotIn('term-spin', self.js("termFoot({status: 'done'})"))
        self.assertEqual(self.js("termFoot({status: 'idle'})"), '')


if __name__ == '__main__':
    unittest.main()
