#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build standalone installable Kodi ZIP: dist/plugin.video.tv.pdc-<version>.zip."""

import os
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON_ID = 'plugin.video.tv.pdc'
KODI_SRC = os.path.join(ROOT, 'kodi', ADDON_ID)
CORE_SRC = os.path.join(ROOT, 'core', 'pdc_core')
DIST_DIR = os.path.join(ROOT, 'dist')


def read_addon_version():
    tree = ET.parse(os.path.join(KODI_SRC, 'addon.xml'))
    root = tree.getroot()
    addon_id = root.attrib.get('id')
    if addon_id != ADDON_ID:
        raise ValueError('Expected addon id %s, got %s' % (ADDON_ID, addon_id))
    version = root.attrib.get('version')
    if not version:
        raise ValueError('Missing version attribute in addon.xml')
    return version


def should_skip(path):
    parts = path.replace('\\', '/').split('/')
    for p in parts:
        if p in ('__pycache__', '.DS_Store', '.pytest_cache'):
            return True
    if path.endswith(('.pyc', '.pyo')):
        return True
    return False


def package_files(source, prefix):
    for dirpath, dirnames, filenames in os.walk(source):
        dirnames[:] = [name for name in dirnames if not should_skip(name)]
        for filename in filenames:
            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, source)
            if not should_skip(rel):
                yield '%s/%s' % (prefix, rel.replace(os.sep, '/')), full


def build_zip(output_dir=DIST_DIR):
    version = read_addon_version()
    license_path = os.path.join(ROOT, 'LICENSE')
    with open(license_path, 'rb') as license_file:
        license_text = license_file.read()
    if not license_text:
        raise ValueError('LICENSE is empty')

    files = list(package_files(KODI_SRC, ADDON_ID))
    files.extend(package_files(CORE_SRC, ADDON_ID + '/resources/lib/pdc_core'))
    license_name = ADDON_ID + '/LICENSE'
    files.append((license_name, license_path))
    files.sort()
    names = [name for name, _ in files]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate path in Kodi package')

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, '%s-%s.zip' % (ADDON_ID, version))
    with zipfile.ZipFile(out_path, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for name, path in files:
            # Keep archive metadata independent of checkout time and file mode.
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            if name == license_name:
                data = license_text
            else:
                with open(path, 'rb') as source_file:
                    data = source_file.read()
            zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)

    return out_path, names


if __name__ == '__main__':
    zip_path, files = build_zip()
    print('Built Kodi package:', zip_path)
    print('Files (%d):' % len(files))
    for f in files:
        print('  -', f)
    sys.exit(0)
