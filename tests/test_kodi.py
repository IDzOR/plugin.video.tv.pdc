#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline unit tests for Kodi 19+ add-on (kodi/plugin.video.tv.pdc) and ZIP packaging."""

import importlib.util
import json
import os
import py_compile
import re
import shutil
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON_ID = 'plugin.video.tv.pdc'
KODI_DIR = os.path.join(ROOT, 'kodi', ADDON_ID)
CORE_PARENT = os.path.join(ROOT, 'core')
if CORE_PARENT not in sys.path:
    sys.path.insert(0, CORE_PARENT)

from pdc_core import PdcClient, PdcPlaybackError  # noqa: E402


def parse_po_file(path):
    entries = {}
    with open(path, 'r', encoding='utf-8') as fh:
        content = fh.read()
    pattern = re.compile(
        r'msgctxt\s+"#(\d+)"\s+msgid\s+"((?:[^"\\]|\\.)*)"\s+msgstr\s+"((?:[^"\\]|\\.)*)"',
        re.M,
    )
    for m in pattern.finditer(content):
        entries[int(m.group(1))] = (m.group(2), m.group(3))
    return entries


class KodiRuntimeStub:
    """Minimal deterministic stub for Kodi xbmc* modules."""

    def __init__(self, profile_dir, settings=None, kodi_version='21.1', has_isa=True, use_info_tag=True):
        self.profile_dir = profile_dir
        self.settings = dict(settings or {})
        self.kodi_version = kodi_version
        self.has_isa = has_isa
        self.use_info_tag = use_info_tag
        self.directory_items = []
        self.ended = []
        self.resolved = []
        self.builtins = []
        self.notifications = []
        self.ok_dialogs = []
        self.yesno_dialogs = []
        self.yesno_return = False
        self.select_return = 0
        self.input_return = ''
        self.input_queue = []
        self.input_calls = []
        self.settings_opened = 0
        self.logs = []
        self.po_strings = parse_po_file(
            os.path.join(KODI_DIR, 'resources', 'language', 'resource.language.en_gb', 'strings.po')
        )

    def install(self):
        stub = self
        xbmc_mod = types.ModuleType('xbmc')
        xbmc_mod.LOGINFO = 1
        xbmc_mod.log = lambda msg, level=1: stub.logs.append((level, msg))
        xbmc_mod.getCondVisibility = lambda cond: stub.has_isa if 'inputstream.adaptive' in cond else False
        xbmc_mod.getInfoLabel = lambda lbl: (
            stub.kodi_version if lbl == 'System.BuildVersion'
            else ('plugin://%s/' % ADDON_ID if lbl == 'Container.FolderPath' else '')
        )
        xbmc_mod.executebuiltin = lambda cmd: stub.builtins.append(cmd)
        xbmc_mod.sleep = lambda ms: None

        class FakeMonitor:
            def abortRequested(self): return False
            def waitForAbort(self, t): return True

        xbmc_mod.Monitor = FakeMonitor

        xbmcvfs_mod = types.ModuleType('xbmcvfs')
        xbmcvfs_mod.translatePath = lambda p: p
        xbmcvfs_mod.mkdirs = lambda p: os.makedirs(p, exist_ok=True)

        class FakeAddon:
            def __init__(self, addon_id=ADDON_ID):
                self.addon_id = addon_id

            def getAddonInfo(self, key):
                if key == 'profile':
                    return stub.profile_dir
                if key == 'name':
                    return 'PDC.tv'
                if key == 'version':
                    return ET.parse(os.path.join(KODI_DIR, 'addon.xml')).getroot().attrib['version']
                return ''

            def getSetting(self, key):
                return str(stub.settings.get(key, ''))

            def setSetting(self, key, value):
                stub.settings[key] = str(value)

            def getLocalizedString(self, sid):
                entry = stub.po_strings.get(int(sid))
                return entry[0] if entry else ('MISSING_%s' % sid)

            def openSettings(self):
                stub.settings_opened += 1

        xbmcaddon_mod = types.ModuleType('xbmcaddon')
        xbmcaddon_mod.Addon = FakeAddon

        class FakeVideoInfoTag:
            def __init__(self):
                self.fields = {}
            def setTitle(self, v): self.fields['title'] = v
            def setPlot(self, v): self.fields['plot'] = v
            def setDuration(self, v): self.fields['duration'] = v
            def setYear(self, v): self.fields['year'] = v
            def setFirstAired(self, v): self.fields['aired'] = v
            def setGenres(self, v): self.fields['genres'] = v
            def setMediaType(self, v): self.fields['mediatype'] = v

        class FakeListItem:
            def __init__(self, label='', path=''):
                self.label = label
                self.path = path
                self.art = {}
                self.properties = {}
                self.info = {}
                self.context_menu = []
                self.mime_type = None
                self.content_lookup = True
                self.subtitles = []
                self._tag = FakeVideoInfoTag()

            def setArt(self, art): self.art.update(art)
            def setProperty(self, k, v): self.properties[k] = v
            def setInfo(self, kind, info): self.info[kind] = dict(info)
            def addContextMenuItems(self, items): self.context_menu.extend(items)
            def setMimeType(self, mt): self.mime_type = mt
            def setContentLookup(self, val): self.content_lookup = val
            def setSubtitles(self, subs): self.subtitles = list(subs)
            def setPath(self, p): self.path = p

        if stub.use_info_tag:
            FakeListItem.getVideoInfoTag = lambda self: self._tag

        class FakeDialog:
            def notification(self, heading, message, icon=None, time=0):
                stub.notifications.append((heading, message, icon))
            def ok(self, heading, message):
                stub.ok_dialogs.append((heading, message))
            def yesno(self, heading, message):
                stub.yesno_dialogs.append((heading, message))
                return stub.yesno_return
            def select(self, heading, choices):
                return stub.select_return
            def input(self, heading, defaultt='', type=0, option=0):
                stub.input_calls.append((heading, defaultt, type, option))
                if stub.input_queue:
                    return stub.input_queue.pop(0)
                return stub.input_return

        xbmcgui_mod = types.ModuleType('xbmcgui')
        xbmcgui_mod.ListItem = FakeListItem
        xbmcgui_mod.Dialog = FakeDialog
        xbmcgui_mod.NOTIFICATION_ERROR = 'error'
        xbmcgui_mod.NOTIFICATION_INFO = 'info'
        xbmcgui_mod.INPUT_ALPHANUM = 0
        xbmcgui_mod.ALPHANUM_HIDE_INPUT = 1

        xbmcplugin_mod = types.ModuleType('xbmcplugin')
        xbmcplugin_mod.setContent = lambda h, c: None
        xbmcplugin_mod.addDirectoryItem = lambda h, url, li, isFolder=False: stub.directory_items.append((url, li, isFolder))
        xbmcplugin_mod.endOfDirectory = lambda h, succeeded=True, cacheToDisc=True: stub.ended.append(succeeded)
        xbmcplugin_mod.setResolvedUrl = lambda h, succeeded, li: stub.resolved.append((succeeded, li))

        self._saved_modules = {}
        for name, mod in [
            ('xbmc', xbmc_mod),
            ('xbmcaddon', xbmcaddon_mod),
            ('xbmcgui', xbmcgui_mod),
            ('xbmcplugin', xbmcplugin_mod),
            ('xbmcvfs', xbmcvfs_mod),
        ]:
            self._saved_modules[name] = sys.modules.get(name)
            sys.modules[name] = mod

    def uninstall(self):
        for name, orig in self._saved_modules.items():
            if orig is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = orig

    def load_default_module(self):
        spec = importlib.util.spec_from_file_location('pdc_kodi_default', os.path.join(KODI_DIR, 'default.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod


class TestKodiMetadataAndLocalization(unittest.TestCase):
    def test_py_compile_and_xml_and_assets(self):
        py_compile.compile(os.path.join(KODI_DIR, 'default.py'), doraise=True)
        py_compile.compile(os.path.join(KODI_DIR, 'service.py'), doraise=True)
        addon_root = ET.parse(os.path.join(KODI_DIR, 'addon.xml')).getroot()
        self.assertEqual(addon_root.attrib['id'], ADDON_ID)
        self.assertEqual(addon_root.attrib['name'], 'PDC.tv')
        from pdc_core import compat as _compat
        self.assertIn('/%s ' % addon_root.attrib['version'], _compat.DEFAULT_UA)  # honest UA tracks the release
        self.assertTrue(os.path.isfile(os.path.join(KODI_DIR, 'icon.png')))
        self.assertTrue(os.path.isfile(os.path.join(KODI_DIR, 'fanart.jpg')))

        settings_root = ET.parse(os.path.join(KODI_DIR, 'resources', 'settings.xml')).getroot()
        self.assertEqual(settings_root.attrib.get('version'), '1')
        section = settings_root.find('section')
        self.assertIsNotNone(section)
        self.assertEqual(section.attrib.get('id'), ADDON_ID)

        # Guard against Kodi settings.xml v1 pitfall: every label/heading must be an addon string ID 30000-30999
        for elem in settings_root.iter():
            lbl = elem.attrib.get('label')
            if lbl is not None:
                self.assertRegex(lbl, r'^30\d{3}$', 'settings.xml label must be 30xxx string ID, got %r' % lbl)
            if elem.tag == 'heading' and elem.text:
                self.assertRegex(elem.text.strip(), r'^30\d{3}$', 'settings.xml heading must be 30xxx string ID, got %r' % elem.text)

    def test_100_percent_po_coverage(self):
        en = parse_po_file(os.path.join(KODI_DIR, 'resources', 'language', 'resource.language.en_gb', 'strings.po'))
        translations = {}
        for lang in ('cs_cz', 'sk_sk', 'de_de', 'nl_nl'):
            translations[lang] = parse_po_file(
                os.path.join(KODI_DIR, 'resources', 'language', 'resource.language.%s' % lang, 'strings.po')
            )
            self.assertEqual(set(en.keys()), set(translations[lang].keys()), 'Key mismatch in %s' % lang)

        # Check every translation in cs/sk/de/nl is non-empty and preserves format placeholders
        fmt_re = re.compile(r'%[sd]')
        for sid, (en_msg, _) in en.items():
            en_ph = fmt_re.findall(en_msg)
            for lang, table in translations.items():
                _, tr = table[sid]
                self.assertTrue(tr.strip(), 'Empty %s translation for #%d' % (lang, sid))
                self.assertEqual(fmt_re.findall(tr), en_ph, 'Placeholder mismatch #%d in %s' % (sid, lang))

        # Check all IDs referenced in default.py, service.py and settings.xml exist in en_gb
        referenced = set()
        for rel in ('default.py', 'service.py', os.path.join('resources', 'settings.xml')):
            with open(os.path.join(KODI_DIR, rel), 'r', encoding='utf-8') as fh:
                referenced.update(int(m) for m in re.findall(r'\b(30\d{3})\b', fh.read()))
        missing = referenced - set(en.keys())
        self.assertEqual(missing, set(), 'Missing strings.po IDs: %s' % sorted(missing))


class TestKodiRoutesAndPlayback(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix='pdc_kodi_test_')

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _make_fake_client(self, http_counter=None):
        def fake_http(method, url, headers=None, body=None, timeout=20):
            if http_counter is not None:
                http_counter.append((method, url))
            if '/categories' in url:
                return 200, json.dumps({'data': [
                    {'id': 'c1', 'attributes': {'name': 'Highlights', 'orderPosition': 1, 'link': '/videos/browse?category=highlights', 'images': {}}},
                ]})
            if 'participants.darts' in url:
                return 200, json.dumps({'data': [
                    {'id': '40676', 'attributes': {'firstName': 'Luke', 'lastName': 'Littler', 'nickname': 'The Nuke', 'ranking': 1}},
                ]})
            if '/streams?' in url:
                return 200, json.dumps({'data': [
                    {'id': 's1', 'attributes': {'title': 'Stage 1', 'mediaType': 'live-stream', 'assetData': {'status': 'active', 'activeAssetPlaybackId': 'pb-live'}, 'accessData': {'entitlements': ['free']}}},
                    {'id': 's2', 'attributes': {'title': 'World Champ Stage', 'mediaType': 'live-stream', 'assetData': {'status': 'idle', 'playbackIds': [{'id': 'pb-wc'}]}, 'accessData': {'entitlements': ['pdctv']}}},
                ]})
            if '/scheduler?' in url:
                return 200, json.dumps({'data': [
                    {'id': 'e1', 'attributes': {'title': 'Free Exhibition', 'startAt': '2026-12-10T19:00:00Z', 'finishAt': '2026-12-10T22:00:00Z', 'accessData': {}, 'streamlineData': {'assetData': [{'assetID': 's1'}]}}},
                    {'id': 'e2', 'attributes': {'title': 'World Champ Day 1', 'startAt': '2026-12-20T19:00:00Z', 'finishAt': '2026-12-20T23:00:00Z', 'accessData': {}, 'streamlineData': {'assetData': [{'assetID': 's2'}]}}},
                ]})
            if '/search?' in url:
                return 200, json.dumps({
                    'meta': {'totalCount': 120, 'totalPages': 3},
                    'data': [
                        {'id': 'v1', 'attributes': {'_source': {'title': 'Littler 9-darter', 'assetData': {'duration': 310, 'playbackIds': [{'id': 'pb1'}]}, 'publicationData': {'startAt': '2026-05-01T12:00:00Z'}, 'accessData': {'entitlements': ['free']}}}},
                        {'id': 'v2', 'attributes': {'_source': {'title': 'Full Replay', 'assetData': {'duration': 5400, 'playbackIds': [{'id': 'pb2'}]}, 'publicationData': {'startAt': '2026-05-02T12:00:00Z'}, 'accessData': {'entitlements': ['pdctv']}}}},
                    ],
                })
            if url.endswith('/session/check'):
                req = json.loads(body)
                vid = req['data']['attributes']['videoID']
                if vid == 'need-login':
                    return 403, json.dumps({'errors': [{'code': 'ERR_3684853_1', 'detail': 'Login required'}]})
                if vid == 'need-sub':
                    return 403, json.dumps({'errors': [{'code': 'ERR_3684853_3', 'detail': 'No sub'}]})
                return 200, json.dumps({'data': {'attributes': {'token': 'mux.jwt.token'}}})
            if 'stream.mux.com' in url:
                return 200, (
                    '#EXTM3U\n'
                    '#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="s",NAME="English",LANGUAGE="en",URI="en.m3u8"\n'
                    '#EXT-X-STREAM-INF:BANDWIDTH=7500000,RESOLUTION=1920x1080\n1080.m3u8\n'
                    '#EXT-X-STREAM-INF:BANDWIDTH=2500000,RESOLUTION=1280x720\n720.m3u8\n'
                )
            return 404, '{}'
        return PdcClient(http_fn=fake_http)

    def test_navigation_routes_and_caching(self):
        http_log = []
        client = self._make_fake_client(http_log)
        stub = KodiRuntimeStub(self.tmpdir, settings={'access_filter': 'all', 'access_badge_style': 'text', 'page_size': '50'})
        stub.install()
        try:
            mod = stub.load_default_module()
            # Root (shows live account status on 8th item)
            mod.run(['plugin://plugin.video.tv.pdc/', '1', ''], client=client)
            self.assertEqual(len(stub.directory_items), 8)
            self.assertIn('Account Status:', stub.directory_items[7][1].label)

            # Categories twice -> second call served from cache
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=categories'], client=client)
            self.assertEqual(len(stub.directory_items), 1)
            cat_calls = len([u for _, u in http_log if '/categories' in u])
            self.assertEqual(cat_calls, 1)
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=categories'], client=client)
            self.assertEqual(len([u for _, u in http_log if '/categories' in u]), 1)

            # Videos listing: sort switcher + access switcher + 2 colored items + Next Page
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=videos&mode=latest'], client=client)
            labels = [li.label for _, li, _ in stub.directory_items]
            self.assertTrue(labels[0].startswith('[Sort:'))
            self.assertTrue(labels[1].startswith('[Access:'))
            self.assertIn('[COLOR lime][FREE][/COLOR]', labels[2])
            self.assertIn('[COLOR gold][PREMIUM][/COLOR]', labels[3])
            self.assertIn('Next Page (2/3)', labels[4])
            self.assertEqual(stub.directory_items[2][1]._tag.fields['duration'], 310)

            # Live + Schedule + Players + Years (live and schedule items carry real tier badges)
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=live'], client=client)
            self.assertIn('[COLOR lime][FREE][/COLOR]', stub.directory_items[0][1].label)
            self.assertIn('No account (Free)', stub.directory_items[0][1]._tag.fields['plot'])

            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=live_all_channels'], client=client)
            all_ch_labels = [li.label for _, li, _ in stub.directory_items]
            self.assertTrue(any('[COLOR lime][FREE][/COLOR]' in lbl for lbl in all_ch_labels))
            self.assertTrue(any('[COLOR gold][PREMIUM][/COLOR]' in lbl for lbl in all_ch_labels))

            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=schedule'], client=client)
            sched_labels = [li.label for _, li, _ in stub.directory_items]
            self.assertTrue(any('[COLOR lime][FREE][/COLOR]' in lbl and 'Free Exhibition' in lbl for lbl in sched_labels))
            self.assertTrue(any('[COLOR gold][PREMIUM][/COLOR]' in lbl and 'World Champ Day 1' in lbl for lbl in sched_labels))

            for q in ('?action=players', '?action=years'):
                stub.directory_items.clear()
                mod.run(['plugin://plugin.video.tv.pdc/', '1', q], client=client)
                self.assertGreater(len(stub.directory_items), 0, q)

            # Change sort & access both trigger Container.Refresh
            stub.builtins.clear()
            stub.select_return = 2  # longest
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=change_sort'], client=client)
            self.assertIn('Container.Refresh', stub.builtins)

            stub.builtins.clear()
            stub.select_return = 3  # all
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=change_access'], client=client)
            self.assertIn('Container.Refresh', stub.builtins)

            # Clear session wipes email, password, session.json and triggers Container.Refresh
            stub.settings['email'] = 'u@example.com'
            stub.settings['password'] = 'secret'
            sess_file = os.path.join(self.tmpdir, 'session.json')
            with open(sess_file, 'w', encoding='utf-8') as fh:
                json.dump({'email_hash': 'h', 'sub': 'u1'}, fh)
            stub.builtins.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=clear_session'], client=client)
            self.assertEqual(stub.settings['email'], '')
            self.assertEqual(stub.settings['password'], '')
            self.assertFalse(os.path.isfile(sess_file))
            self.assertIn('Container.Refresh', stub.builtins)

            # Service monitor authenticates on OK with toast notifier & avoids duplicates when Sign-in button lock exists
            from pdc_core import PdcAuthError
            login_calls = []
            def _fake_login(email, password, force_login=False):
                login_calls.append((email, password, force_login))
                if password != 'goodpass':
                    raise PdcAuthError('Incorrect username or password')
                client._session = {'email_hash': 'h', 'id_token': 'tok', 'sub': 'u1', 'entitlements': []}
            client.ensure_logged_in = _fake_login
            client.check_entitlements = lambda force=False: []

            sess_file = os.path.join(self.tmpdir, 'session.json')
            with open(sess_file, 'w', encoding='utf-8') as fh:
                json.dump({'email_hash': 'oldhash', 'sub': 'u1'}, fh)
            svc_spec = importlib.util.spec_from_file_location('pdc_kodi_service', os.path.join(KODI_DIR, 'service.py'))
            svc_mod = importlib.util.module_from_spec(svc_spec)
            svc_spec.loader.exec_module(svc_mod)
            mon = svc_mod.PdcSettingsMonitor(client_factory=lambda: client, sleep_ms=0)
            stub.settings['email'] = 'okuser@example.com'
            stub.settings['password'] = 'goodpass'
            stub.notifications.clear()
            stub.builtins.clear()
            mon.onSettingsChanged()
            self.assertTrue(os.path.isfile(sess_file))
            self.assertTrue(any('okuser@example.com' in msg and 'Freemium' in msg for _, msg, _ in stub.notifications))
            self.assertIn('Container.Refresh', stub.builtins)
            self.assertEqual(stub.settings['password'], '')

            # Active signin.lock prevents duplicate auth/notification in service.py
            lock_file = os.path.join(self.tmpdir, 'signin.lock')
            with open(lock_file, 'w', encoding='utf-8') as fh:
                json.dump({'ts': 9999999999}, fh)
            stub.settings['email'] = 'locked@example.com'
            stub.settings['password'] = 'goodpass'
            stub.notifications.clear()
            prev_calls = len(login_calls)
            mon.onSettingsChanged()
            self.assertEqual(len(login_calls), prev_calls)
            self.assertEqual(stub.notifications, [])
            os.remove(lock_file)

            # Compact [*] badge style & guest account status formatting
            stub.settings['access_badge_style'] = 'compact'
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=videos&mode=latest'], client=client)
            c_labels = [li.label for _, li, _ in stub.directory_items]
            self.assertIn('[COLOR lime][*][/COLOR]', c_labels[2])
            self.assertIn('[COLOR gold][*][/COLOR]', c_labels[3])

            stub.settings['email'] = ''
            stub.settings['password'] = ''
            stub.yesno_dialogs.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=account_status'], client=client)
            # Guest status fits two short lines (no auto-scrolling dialog)
            self.assertEqual(stub.yesno_dialogs[-1][1], 'Not signed in: only Free videos can be played.[CR]Open settings and sign in?')

            # Sign-in action reads credentials saved by Kodi SaveAndClose(), notifies on error & success
            stub.notifications.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=sign_in'], client=client)
            self.assertTrue(any('Enter your email' in msg for _, msg, _ in stub.notifications))

            stub.settings['email'] = 'darts@example.com'
            stub.settings['password'] = 'wrongpass'
            stub.notifications.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=sign_in'], client=client)
            self.assertFalse(os.path.isfile(sess_file))
            self.assertTrue(any('Incorrect username or password' in msg for _, msg, _ in stub.notifications))
            self.assertEqual(stub.settings['password'], '')

            stub.settings['password'] = 'goodpass'
            stub.notifications.clear()
            stub.builtins.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=sign_in'], client=client)
            self.assertTrue(os.path.isfile(sess_file))
            self.assertFalse(os.path.isfile(lock_file))
            self.assertTrue(any('darts@example.com' in msg and 'Freemium' in msg for _, msg, _ in stub.notifications))
            self.assertIn('Container.Refresh', stub.builtins)
            # Password is never kept after sign-in (PDC.tv terms 2.8.5); the token session stays
            self.assertEqual(stub.settings['password'], '')

            # Emoji/pictograph sanitization (prevents Kodi UTF-16 [COLOR] bleed and box glyphs)
            self.assertEqual(
                mod._sanitize_kodi_text('MVG NINE-DARTER! \U0001f92f\U0001f60d | 2026 Grand Slam'),
                'MVG NINE-DARTER! | 2026 Grand Slam',
            )
            self.assertEqual(
                mod._sanitize_kodi_text('PERFECTION! \U0001f525| Tom Sykes 9\ufe0f\u20e3 \u0160\u0165astn\u00fd'),
                'PERFECTION! | Tom Sykes 9 \u0160\u0165astn\u00fd',
            )

            # Search flow
            stub.input_return = 'Littler'
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=search_new'], client=client)
            self.assertTrue(any('query=Littler' in b for b in stub.builtins))
        finally:
            stub.uninstall()

    def test_password_not_stored_and_token_session_lifecycle(self):
        from pdc_core import PdcAuthError
        client = self._make_fake_client()
        logins = []

        def fake_login(email, password, force_login=False):
            logins.append(password)
            if password != 'goodpass':
                raise PdcAuthError('Incorrect username or password')
            client._session = {
                'email_hash': mod_hash(email), 'id_token': 'tok', 'id_token_exp': 9999999999,
                'refresh_token': 'ref', 'sub': 'u1', 'entitlements': [], 'entitlements_checked_at': 9999999999,
            }
            return dict(client._session)
        from pdc_core import hash_email as mod_hash
        client.ensure_logged_in = fake_login
        stub = KodiRuntimeStub(self.tmpdir, settings={'email': 'fan@example.com', 'password': 'goodpass'})
        stub.install()
        try:
            mod = stub.load_default_module()
            sess_file = os.path.join(self.tmpdir, 'session.json')

            # Migration from <=0.2.2: stored password is consumed on first start and removed
            mod.run(['plugin://plugin.video.tv.pdc/', '1', ''], client=client)
            self.assertEqual(stub.settings['password'], '')
            self.assertTrue(os.path.isfile(sess_file))
            self.assertIn('Unpaid account', stub.directory_items[7][1].label)
            with open(sess_file, encoding='utf-8') as fh:
                self.assertNotIn('goodpass', fh.read())

            # Later starts: no password in settings, session restored from token (no SRP login)
            n_logins = len(logins)
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', ''], client=client)
            self.assertEqual(len(logins), n_logins)
            self.assertTrue(os.path.isfile(sess_file))
            self.assertIn('Unpaid account', stub.directory_items[7][1].label)

            # Signed-in account status dialog: two lines, no auto-scrolling
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?action=account_status'], client=client)
            self.assertEqual(stub.ok_dialogs[-1][1], 'Account: fan@example.com[CR]Status: Unpaid account (Freemium)')

            # Service: the password field being emptied after sign-in is NOT a sign-out
            svc_spec = importlib.util.spec_from_file_location('pdc_kodi_service2', os.path.join(KODI_DIR, 'service.py'))
            svc_mod = importlib.util.module_from_spec(svc_spec)
            svc_spec.loader.exec_module(svc_mod)
            mon = svc_mod.PdcSettingsMonitor(client_factory=lambda: client, sleep_ms=0)
            stub.settings['password'] = 'goodpass'
            stub.notifications.clear()
            mon.onSettingsChanged()          # OK-save with a new password -> sign in, password dropped
            self.assertEqual(stub.settings['password'], '')
            self.assertTrue(os.path.isfile(sess_file))
            mon.onSettingsChanged()          # Kodi callback caused by clearing the password
            self.assertTrue(os.path.isfile(sess_file))
            self.assertFalse(any('cleared' in msg for _, msg, _ in stub.notifications))

            # Service start-up migration drops a leftover password when a session already exists
            stub.settings['password'] = 'leftover'
            svc_mod._migrate_stored_password()
            self.assertEqual(stub.settings['password'], '')

            # Switching to another email without a password signs the old account out
            stub.settings['email'] = 'someone.else@example.com'
            stub.notifications.clear()
            mon.onSettingsChanged()
            self.assertFalse(os.path.isfile(sess_file))
            self.assertTrue(any('cleared' in msg for _, msg, _ in stub.notifications))

            # Expired/revoked refresh token -> session dropped, guest mode, no password needed
            stub.settings['email'] = 'fan@example.com'
            client._session = {'email_hash': mod_hash('fan@example.com'), 'id_token': 'old', 'id_token_exp': 0,
                               'refresh_token': 'revoked', 'sub': 'u1'}
            with open(sess_file, 'w', encoding='utf-8') as fh:
                json.dump(client._session, fh)

            def refused(token, fallback_email=''):
                raise PdcAuthError('Refresh Token has been revoked', code='NotAuthorizedException')
            client.cognito.refresh_tokens = refused
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', ''], client=client)
            self.assertFalse(os.path.isfile(sess_file))
            self.assertEqual(client.export_session(), {})
            self.assertEqual(stub.directory_items[7][1].label, 'Account Status: Not signed in (Free videos)')

            # "Check account status" right after typing credentials in Settings (button saves & closes):
            # signs in, shows the status, drops the password, leaves no lock behind
            stub.settings['password'] = 'goodpass'
            client.cognito.refresh_tokens = refused
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?action=account_status'], client=client)
            self.assertEqual(stub.ok_dialogs[-1][1], 'Account: fan@example.com[CR]Status: Unpaid account (Freemium)')
            self.assertEqual(stub.settings['password'], '')
            self.assertTrue(os.path.isfile(sess_file))
            self.assertFalse(os.path.isfile(os.path.join(self.tmpdir, 'signin.lock')))

            # Root menu: unified status labels and a short description on every item (no footer)
            stub.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', ''], client=client)
            self.assertEqual(stub.directory_items[7][1].label, 'Account Status: Unpaid account (Freemium)')
            for _, li, _ in stub.directory_items:
                plot = li._tag.fields.get('plot', '')
                self.assertTrue(plot)
                self.assertNotIn('github', plot)

            # Settings > About: one normal button opening a three-line dialog (version, GitHub, web)
            settings_root = ET.parse(os.path.join(KODI_DIR, 'resources', 'settings.xml')).getroot()
            general = [c for c in settings_root.iter('category') if c.get('id') == 'general'][0]
            self.assertEqual([st.get('id') for st in general.iter('setting')][-1], 'show_about')  # bottom of General
            self.assertEqual([c.get('id') for c in settings_root.iter('category')], ['account', 'general', 'playback'])
            about_btn = [st for st in settings_root.iter('setting') if st.get('id') == 'show_about'][0]
            self.assertIsNone(about_btn.find('enable'))
            self.assertIn('action=about', about_btn.findtext('data'))
            ids = [el.get('id') for el in settings_root.iter() if el.tag in ('category', 'setting')]
            self.assertEqual(len(ids), len(set(ids)))  # no id shared by a category and a setting
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?action=about'], client=client)
            heading, text = stub.ok_dialogs[-1]
            self.assertEqual(heading, 'PDC.tv (unofficial add-on)')
            self.assertEqual(text.split('[CR]'), [
                'Version: ' + ET.parse(os.path.join(KODI_DIR, 'addon.xml')).getroot().attrib['version'],
                'GitHub: github.com/IDzOR/plugin.video.tv.pdc',
                'Website: www.idzor.eu',
            ])
        finally:
            stub.uninstall()

    def test_playback_isa_kodi21_kodi20_and_fixed_720_and_errors(self):
        client = self._make_fake_client()

        # 1. Kodi 21 with ISA (populates OSD Info plot with stream resolution, Mbps, qualities & subtitles)
        stub21 = KodiRuntimeStub(self.tmpdir, settings={'use_isa': 'true', 'video_quality': 'auto'}, kodi_version='21.1', has_isa=True)
        stub21.install()
        try:
            mod = stub21.load_default_module()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=v1&playback_id=pb1&title=Test&tier=free&country_ok=1'], client=client)
            ok, li = stub21.resolved[-1]
            self.assertTrue(ok)
            self.assertEqual(li.properties.get('inputstream'), 'inputstream.adaptive')
            self.assertNotIn('inputstream.adaptive.manifest_type', li.properties)
            plot = li._tag.fields.get('plot', '')
            self.assertIn('Stream: 1920x1080', plot)
            self.assertIn('7.5 Mbps', plot)
            self.assertNotIn('Available qualities:', plot)
            self.assertIn('Subtitles: English', plot)
            self.assertIn('Availability (CZ): Available', plot)
            self.assertIn('Access: No account (Free)', plot)
        finally:
            stub21.uninstall()

        # 1b. Diagnostic ISA manifests: rewritten local master without subtitles / single 720p
        for mode, expect_720_only in (('nosubs', False), ('single720', True)):
            stub_m = KodiRuntimeStub(self.tmpdir, settings={'use_isa': 'true', 'video_quality': 'auto', 'isa_manifest': mode}, kodi_version='21.1', has_isa=True)
            stub_m.install()
            try:
                mod = stub_m.load_default_module()
                mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=v1&playback_id=pb1&title=Test'], client=client)
                ok, li = stub_m.resolved[-1]
                self.assertTrue(ok)
                self.assertEqual(li.properties.get('inputstream'), 'inputstream.adaptive')
                self.assertTrue(li.path.endswith('isa_master.m3u8'), li.path)
                text = open(li.path).read()
                self.assertNotIn('SUBTITLES', text)
                self.assertIn('#EXT-X-STREAM-INF', text)
                self.assertTrue(all(line.startswith('http') for line in text.splitlines() if line and not line.startswith('#')))
                self.assertEqual(text.count('#EXT-X-STREAM-INF'), 1 if expect_720_only else text.count('#EXT-X-STREAM-INF'))
                if expect_720_only:
                    self.assertIn('x720', text)
            finally:
                stub_m.uninstall()

        # 2. Kodi 20 with ISA (includes manifest_type=hls)
        stub20 = KodiRuntimeStub(self.tmpdir, settings={'use_isa': 'true', 'video_quality': 'auto'}, kodi_version='20.5', has_isa=True)
        stub20.install()
        try:
            mod = stub20.load_default_module()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=v1&playback_id=pb1&title=Test'], client=client)
            ok, li = stub20.resolved[-1]
            self.assertTrue(ok)
            self.assertEqual(li.properties.get('inputstream.adaptive.manifest_type'), 'hls')
        finally:
            stub20.uninstall()

        # 3. Fixed 720p cap attaches subtitles & picks 720.m3u8
        stub720 = KodiRuntimeStub(self.tmpdir, settings={'use_isa': 'true', 'video_quality': '720'}, has_isa=True)
        stub720.install()
        try:
            mod = stub720.load_default_module()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=v1&playback_id=pb1&title=Test'], client=client)
            ok, li = stub720.resolved[-1]
            self.assertTrue(ok)
            self.assertTrue(li.path.endswith('/720.m3u8'))
            self.assertEqual(li.subtitles, ['https://stream.mux.com/en.m3u8'])
            self.assertIn('Stream: 1280x720', li._tag.fields.get('plot', ''))
            self.assertIn('2.5 Mbps', li._tag.fields.get('plot', ''))
        finally:
            stub720.uninstall()

        # 4. Playback errors: the resolver fails at once with NO modal dialog (Kodi would count the
        #    time as a failed attempt and show "Playback failed"); the explanation runs as a separate
        #    RunPlugin(play_error) call.
        stub_err = KodiRuntimeStub(self.tmpdir, settings={})
        stub_err.yesno_return = True
        stub_err.install()
        try:
            mod = stub_err.load_default_module()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=need-login&playback_id=pb1'], client=client)
            self.assertFalse(stub_err.resolved[-1][0])
            self.assertEqual(stub_err.settings_opened, 0)
            self.assertEqual(stub_err.yesno_dialogs, [])
            run_cmd = [b for b in stub_err.builtins if b.startswith('RunPlugin(') and 'action=play_error' in b][-1]
            self.assertIn('reason=login_required', run_cmd)

            # The follow-up call asks (two short lines) and opens settings on "Yes"
            query = run_cmd[len('RunPlugin('):-1].split('?', 1)[1]
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?' + query], client=client)
            self.assertEqual(stub_err.settings_opened, 1)
            self.assertEqual(stub_err.yesno_dialogs[-1][1].count('[CR]'), 1)

            stub_err.builtins.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=need-sub&playback_id=pb2'], client=client)
            self.assertFalse(stub_err.resolved[-1][0])
            self.assertEqual(len(stub_err.ok_dialogs), 0)
            run_cmd = [b for b in stub_err.builtins if 'action=play_error' in b][-1]
            self.assertIn('reason=subscription_required', run_cmd)
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?action=play_error&reason=subscription_required'], client=client)
            self.assertEqual(len(stub_err.ok_dialogs), 1)

            # Lists never offer a doomed playback: guest sees non-Free items as action items
            stub_err.directory_items.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=videos&mode=latest'], client=client)
            urls = [u for u, _, _ in stub_err.directory_items]
            self.assertTrue(any('action=play&' in u and 'video_id=v1' in u for u in urls))      # free
            self.assertTrue(any('action=play_error' in u and 'reason=login_paid_required' in u for u in urls))  # pdctv

            # PDCTV content: the prompt asks for a paid subscription, not just a free account
            stub_err.yesno_dialogs.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '-1', '?action=play_error&reason=login_paid_required'], client=client)
            self.assertTrue(stub_err.yesno_dialogs[-1][1].startswith('This video requires a paid PDC.tv account.[CR]'))
            # Server says "login required" for a PDCTV item -> same paid wording
            stub_err.builtins.clear()
            mod.run(['plugin://plugin.video.tv.pdc/', '1', '?action=play&video_id=need-login&playback_id=pb1&tier=paid'], client=client)
            self.assertIn('reason=login_paid_required', [b for b in stub_err.builtins if 'play_error' in b][-1])
            self.assertIn('[Access: By my account]', stub_err.directory_items[1][1].label)
        finally:
            stub_err.uninstall()

    def test_build_kodi_zip_package(self):
        spec = importlib.util.spec_from_file_location('build_kodi_zip', os.path.join(ROOT, 'runs', 'build_kodi_zip.py'))
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        zip_path, files = builder.build_zip(output_dir=self.tmpdir)
        self.assertTrue(os.path.isfile(zip_path))
        with zipfile.ZipFile(zip_path, 'r') as zf:
            names = set(zf.namelist())
        expected = {
            'plugin.video.tv.pdc/addon.xml',
            'plugin.video.tv.pdc/default.py',
            'plugin.video.tv.pdc/service.py',
            'plugin.video.tv.pdc/icon.png',
            'plugin.video.tv.pdc/fanart.jpg',
            'plugin.video.tv.pdc/resources/settings.xml',
            'plugin.video.tv.pdc/resources/language/resource.language.en_gb/strings.po',
            'plugin.video.tv.pdc/resources/language/resource.language.cs_cz/strings.po',
            'plugin.video.tv.pdc/resources/language/resource.language.sk_sk/strings.po',
            'plugin.video.tv.pdc/resources/language/resource.language.de_de/strings.po',
            'plugin.video.tv.pdc/resources/language/resource.language.nl_nl/strings.po',
            'plugin.video.tv.pdc/resources/lib/pdc_core/__init__.py',
            'plugin.video.tv.pdc/resources/lib/pdc_core/client.py',
            'plugin.video.tv.pdc/resources/lib/pdc_core/cognito_srp.py',
            'plugin.video.tv.pdc/resources/lib/pdc_core/compat.py',
            'plugin.video.tv.pdc/resources/lib/pdc_core/errors.py',
            'plugin.video.tv.pdc/resources/lib/pdc_core/hls.py',
        }
        self.assertTrue(expected.issubset(names), 'Missing in zip: %s' % sorted(expected - names))
        self.assertFalse(any('__pycache__' in n or n.endswith('.pyc') for n in names))


if __name__ == '__main__':
    unittest.main()
