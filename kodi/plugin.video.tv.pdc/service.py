#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lightweight Kodi background monitor that authenticates & refreshes PDC.tv views on settings changes."""

import hashlib
import json
import os
import sys
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

_ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
_LIB_DIR = os.path.join(_ADDON_DIR, 'resources', 'lib')
_DEV_CORE_DIR = os.path.abspath(os.path.join(_ADDON_DIR, '..', '..', 'core'))
for _p in (_LIB_DIR, _DEV_CORE_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from pdc_core import PdcApiError, PdcAuthError, PdcClient  # noqa: E402

ADDON_ID = 'plugin.video.tv.pdc'
PLUGIN_PREFIX = 'plugin://%s' % ADDON_ID
SIGNIN_LOCK_TTL = 30
RECENT_SESSION_TTL = 5


def _hash_email(email):
    normalized = (email or '').strip().lower()
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def _read_json(path):
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_json(path, data, secret=False):
    if not path:
        return
    tmp = path + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        if secret and os.name == 'posix':
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
        os.replace(tmp, path)
    except Exception:
        pass


def _remove_file(path):
    if not path:
        return
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def _forget_password(addon):
    """PDC.tv terms (2.8.5) forbid storing the password in plain text: drop it after use."""
    if addon.getSetting('password'):
        addon.setSetting('password', '')


class PdcSettingsMonitor(xbmc.Monitor):
    """React to settings saves: authenticate on OK with notifier, invalidate stale overrides, refresh active window."""

    def __init__(self, client_factory=None, sleep_ms=500):
        super().__init__()
        self._client_factory = client_factory
        self._sleep_ms = int(sleep_ms)
        self._last_state = self._capture_state()

    def _profile_dir(self):
        addon = xbmcaddon.Addon(ADDON_ID)
        profile = xbmcvfs.translatePath(addon.getAddonInfo('profile'))
        if profile and not os.path.isdir(profile):
            try:
                os.makedirs(profile, exist_ok=True)
            except OSError:
                xbmcvfs.mkdirs(profile)
        return profile

    def _capture_state(self):
        addon = xbmcaddon.Addon(ADDON_ID)
        email_raw = (addon.getSetting('email') or '').strip()
        pwd = addon.getSetting('password') or ''
        return {
            'email_raw': email_raw,
            'email': email_raw.lower(),
            'has_password': bool(pwd),
            'password_hash': hashlib.sha256(pwd.encode('utf-8')).hexdigest() if pwd else '',
            'default_sort': (addon.getSetting('default_sort') or 'newest').strip(),
            'access_filter': (addon.getSetting('access_filter') or 'account').strip(),
        }

    def _signin_lock_active(self, profile):
        lock = _read_json(os.path.join(profile, 'signin.lock'))
        lock_ts = lock.get('ts', 0) if isinstance(lock, dict) else 0
        return bool(lock_ts) and (time.time() - float(lock_ts)) < SIGNIN_LOCK_TTL

    def _signin_handled_by_action(self, profile, email_hash):
        now = time.time()
        if self._signin_lock_active(profile):
            return True
        session_path = os.path.join(profile, 'session.json')
        if os.path.isfile(session_path):
            try:
                mtime = os.path.getmtime(session_path)
            except OSError:
                mtime = 0
            sess = _read_json(session_path)
            if sess.get('email_hash') == email_hash and (now - mtime) < RECENT_SESSION_TTL:
                return True
        return False

    def _authenticate_and_notify(self, addon, profile, email_raw, password):
        session_path = os.path.join(profile, 'session.json')
        _remove_file(session_path)
        addon_name = addon.getAddonInfo('name') or 'PDC.tv'
        country_code = (addon.getSetting('country_code') or 'CZ').strip().upper() or 'CZ'
        client = self._client_factory() if self._client_factory else PdcClient(country_code=country_code)
        try:
            client.ensure_logged_in(email_raw, password, force_login=True)
            ents = client.check_entitlements(force=True)
        except PdcAuthError as exc:
            _forget_password(addon)
            xbmcgui.Dialog().notification(
                addon_name,
                addon.getLocalizedString(30206) % exc.message,
                xbmcgui.NOTIFICATION_ERROR,
                5000,
            )
            return
        except PdcApiError as exc:
            _forget_password(addon)
            xbmcgui.Dialog().notification(
                addon_name,
                addon.getLocalizedString(30207) % exc.message,
                xbmcgui.NOTIFICATION_ERROR,
                5000,
            )
            return

        _write_json(session_path, client.export_session(), secret=True)
        _forget_password(addon)
        tier = client.account_tier()
        if tier == 'paid':
            status_text = addon.getLocalizedString(30132)
            norm_ents = ['Premium' if str(e).lower() == 'pdctv' else str(e) for e in (ents or [])]
            ents_text = ', '.join(norm_ents) if norm_ents else 'Premium'
        else:
            status_text = addon.getLocalizedString(30131)
            ents_text = 'Freemium'
        xbmcgui.Dialog().notification(
            addon_name,
            addon.getLocalizedString(30214) % (email_raw, status_text, ents_text),
            xbmcgui.NOTIFICATION_INFO,
            4500,
        )

    def onSettingsChanged(self):
        prev = self._last_state
        curr = self._capture_state()
        self._last_state = curr
        profile = self._profile_dir()
        session_path = os.path.join(profile, 'session.json')
        cache_path = os.path.join(profile, 'cache.json')

        creds_changed = (
            curr['email'] != prev['email'] or curr['password_hash'] != prev['password_hash']
        )
        if creds_changed:
            if self._sleep_ms > 0 and hasattr(xbmc, 'sleep'):
                xbmc.sleep(self._sleep_ms)
            addon = xbmcaddon.Addon(ADDON_ID)
            email_hash = _hash_email(curr['email']) if curr['email'] else ''
            stored = _read_json(session_path)
            session_matches = bool(email_hash) and stored.get('email_hash') == email_hash
            if not curr['email'] or (not curr['has_password'] and not session_matches):
                # Email removed or switched to another account without a password: sign out.
                # (The password field being emptied after a successful sign-in is NOT a sign-out.)
                if not curr['email']:
                    _forget_password(addon)
                if os.path.isfile(session_path):
                    _remove_file(session_path)
                    addon_name = addon.getAddonInfo('name') or 'PDC.tv'
                    xbmcgui.Dialog().notification(
                        addon_name,
                        addon.getLocalizedString(30208),
                        xbmcgui.NOTIFICATION_INFO,
                        4000,
                    )
            elif curr['has_password']:
                if not self._signin_handled_by_action(profile, email_hash):
                    pwd = addon.getSetting('password') or ''
                    if curr['email_raw'] and pwd:
                        self._authenticate_and_notify(addon, profile, curr['email_raw'], pwd)
                elif not self._signin_lock_active(profile):
                    # A fresh session for this email already exists: the password is not needed.
                    _forget_password(addon)
                # else: the "Sign in" button is running; default.py consumes and clears the password.
            self._last_state = self._capture_state()

        # If user changed default_sort or access_filter in Settings, clear transient overrides so new default takes effect
        if curr['default_sort'] != prev['default_sort'] or curr['access_filter'] != prev['access_filter']:
            cache = _read_json(cache_path)
            changed = False
            if curr['default_sort'] != prev['default_sort'] and 'active_sort' in cache:
                cache.pop('active_sort', None)
                changed = True
            if curr['access_filter'] != prev['access_filter'] and 'active_access' in cache:
                cache.pop('active_access', None)
                changed = True
            if changed:
                _write_json(cache_path, cache)

        folder_path = xbmc.getInfoLabel('Container.FolderPath') or ''
        if folder_path.startswith(PLUGIN_PREFIX):
            xbmc.executebuiltin('Container.Refresh')


def _migrate_stored_password():
    """Upgrade from <= 0.2.2: drop a stored password if a session for that email already exists."""
    try:
        addon = xbmcaddon.Addon(ADDON_ID)
        email = (addon.getSetting('email') or '').strip()
        if not email or not addon.getSetting('password'):
            return
        profile = xbmcvfs.translatePath(addon.getAddonInfo('profile'))
        stored = _read_json(os.path.join(profile, 'session.json'))
        if stored.get('email_hash') == _hash_email(email) and stored.get('refresh_token'):
            _forget_password(addon)
    except Exception:
        pass


def _sync_info_version():
    """Settings > About shows the installed version (Kodi keeps the old stored value on upgrade)."""
    try:
        addon = xbmcaddon.Addon(ADDON_ID)
        version = addon.getAddonInfo('version') or ''
        if version and addon.getSetting('info_version') != version:
            addon.setSetting('info_version', version)
    except Exception:
        pass


def run_service():
    _migrate_stored_password()
    _sync_info_version()
    monitor = PdcSettingsMonitor()
    while not monitor.abortRequested():
        if monitor.waitForAbort(5):
            break


if __name__ == '__main__':
    run_service()
