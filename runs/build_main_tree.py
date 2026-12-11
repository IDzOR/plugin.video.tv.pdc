#!/usr/bin/env python3
"""Build the content of the published `main` branch from this `dev` tree.

`main` is the installable add-on 1:1 (the XBMC-Kodi CZ/SK repository packages
that branch as-is): exactly the files of the release ZIP, plus the READMEs,
docs/*.md and .github/FUNDING.yml so the GitHub page stays readable.

Usage: python3 runs/build_main_tree.py OUTDIR
OUTDIR must be empty or missing. Builds dist/<id>-<version>.zip first.
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON_ID = 'plugin.video.tv.pdc'
ADDON_DIR = 'kodi/%s/' % ADDON_ID


def version():
    xml = open(os.path.join(ROOT, ADDON_DIR, 'addon.xml'), encoding='utf-8').read()
    return re.search(r'<addon[^>]*\sversion="([^"]+)"', xml).group(1)


def rewrite(text, depth):
    """Image/asset paths point into kodi/<id>/ on dev; on main the add-on is the root."""
    up = '../' * depth
    return text.replace(up + ADDON_DIR, up)


def main(out):
    if os.path.exists(out) and os.listdir(out):
        sys.exit('%s is not empty' % out)
    subprocess.run([sys.executable, os.path.join(ROOT, 'runs', 'build_kodi_zip.py')], check=True,
                   stdout=subprocess.DEVNULL)
    zpath = os.path.join(ROOT, 'dist', '%s-%s.zip' % (ADDON_ID, version()))
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            name = info.filename.split('/', 1)[1]
            if not name or name.endswith('/'):
                continue
            dest = os.path.join(out, name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as fh:
                fh.write(z.read(info))
    extras = [('README.md', 0)] + [
        (os.path.join('docs', f), 1) for f in sorted(os.listdir(os.path.join(ROOT, 'docs'))) if f.endswith('.md')]
    for rel, depth in extras:
        dest = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dest) or out, exist_ok=True)
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        open(dest, 'w', encoding='utf-8').write(rewrite(text, depth))
    os.makedirs(os.path.join(out, '.github'), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, '.github', 'FUNDING.yml'), os.path.join(out, '.github', 'FUNDING.yml'))
    print(zpath)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
