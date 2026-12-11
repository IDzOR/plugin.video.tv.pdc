import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MainTreeTest(unittest.TestCase):
    """The published `main` branch = release ZIP content + READMEs (no dev files)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, 'main')
        res = subprocess.run([sys.executable, os.path.join(ROOT, 'runs', 'build_main_tree.py'), cls.out],
                             check=True, capture_output=True, text=True)
        cls.zip = res.stdout.strip().splitlines()[-1]
        cls.files = sorted(os.path.relpath(os.path.join(d, f), cls.out).replace(os.sep, '/')
                           for d, _, fs in os.walk(cls.out) for f in fs)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_addon_at_root_and_equal_to_zip(self):
        self.assertIn('addon.xml', self.files)
        with zipfile.ZipFile(self.zip) as z:
            zipped = {n.split('/', 1)[1]: z.read(n) for n in z.namelist() if not n.endswith('/')}
        extras = {f for f in self.files if f not in zipped}
        self.assertEqual(extras, {'README.md', '.github/FUNDING.yml'} | {
            'docs/' + f for f in os.listdir(os.path.join(ROOT, 'docs')) if f.endswith('.md')})
        for name, data in zipped.items():
            with open(os.path.join(self.out, name), 'rb') as fh:
                self.assertEqual(fh.read(), data, name)

    def test_no_dev_files(self):
        for prefix in ('core/', 'kodi/', 'tests/', 'runs/', 'dist/', '.gitignore'):
            self.assertFalse([f for f in self.files if f.startswith(prefix)], prefix)

    def test_readme_relative_links_resolve(self):
        for md in [f for f in self.files if f.endswith('.md')]:
            text = open(os.path.join(self.out, md), encoding='utf-8').read()
            self.assertNotIn('kodi/plugin.video.tv.pdc/', text, md)
            links = re.findall(r'\]\(([^)#\s]+)', text) + re.findall(r'src="([^"]+)"', text)
            for link in links:
                if re.match(r'[a-z]+:', link):
                    continue
                target = os.path.normpath(os.path.join(os.path.dirname(os.path.join(self.out, md)), link))
                if not target.startswith(self.out):
                    continue  # GitHub routes like ../../releases or ../../tree/dev
                self.assertTrue(os.path.exists(target), '%s -> %s' % (md, link))


if __name__ == '__main__':
    unittest.main()
