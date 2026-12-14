#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDC.tv video add-on for Kodi 19+ (plugin.video.tv.pdc)."""

import datetime
import json
import os
import re
import sys
import time
from urllib.parse import parse_qsl, urlencode

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs

_ADDON_DIR = os.path.dirname(os.path.abspath(__file__))
_LIB_DIR = os.path.join(_ADDON_DIR, 'resources', 'lib')
_DEV_CORE_DIR = os.path.abspath(os.path.join(_ADDON_DIR, '..', '..', 'core'))
for _p in (_LIB_DIR, _DEV_CORE_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from pdc_core import (  # noqa: E402
    ACCESS_FILTER_ORDER,
    PdcApiError,
    PdcAuthError,
    PdcClient,
    PdcPlaybackError,
    SORT_ORDER,
    build_search_query,
    rewrite_master_playlist,
    select_variant,
)

ADDON_ID = 'plugin.video.tv.pdc'
CATEGORIES_TTL = 6 * 3600
PLAYERS_TTL = 24 * 3600
MAX_SEARCH_HISTORY = 15

SORT_LABELS = {
    'newest': 30040,
    'oldest': 30041,
    'longest': 30042,
    'shortest': 30043,
    'title_asc': 30044,
    'title_desc': 30045,
}

PROJECT_URL = 'github.com/IDzOR/plugin.video.tv.pdc'
AUTHOR_URL = 'www.idzor.eu'

ACCESS_FILTER_LABELS = {
    'account': 30036,
    'all': 30021,
    'free': 30022,
    'freemium': 30031,
    'pdctv': 30023,
}

CATEGORY_LABELS = {
    'highlights': 30150,
    'full-replays': 30151,
    'full replays': 30151,
    'nine-dart-finishes': 30152,
    'nine-dart finishes': 30152,
    'interviews': 30153,
    'classic matches': 30154,
    'classic-matches': 30154,
    'the-darts-show': 30155,
    'the darts show': 30155,
    'special features': 30156,
    'special-features': 30156,
    'featured': 30157,
}

TIER_BADGES_TEXT = {
    'free': '[COLOR lime][FREE][/COLOR]',
    'freemium': '[COLOR deepskyblue][FREEMIUM][/COLOR]',
    'paid': '[COLOR gold][PREMIUM][/COLOR]',
}

TIER_BADGES_COMPACT = {
    'free': '[COLOR lime][*][/COLOR]',
    'freemium': '[COLOR deepskyblue][*][/COLOR]',
    'paid': '[COLOR gold][*][/COLOR]',
}

REASON_STRING_IDS = {
    'login_required': 30200,
    'subscription_required': 30201,
    'geoblocked': 30202,
    'concurrent_limit': 30203,
    'account_blocked': 30204,
}


def _sanitize_kodi_text(text, single_line=True):
    """Strip non-BMP emoji and pictographs that render as boxes and corrupt Kodi [COLOR] spans."""
    if not text:
        return ''
    out = []
    for ch in text:
        cp = ord(ch)
        if cp > 0xFFFF:
            continue
        if 0xFE00 <= cp <= 0xFE0F or cp in (0x200D, 0x20E3):
            continue
        if 0x2600 <= cp <= 0x27BF:
            continue
        out.append(ch)
    cleaned = ''.join(out)
    if single_line:
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        cleaned = re.sub(r'\s*\|\s*', ' | ', cleaned)
        return cleaned.strip()
    return '\n'.join(re.sub(r'[ \t]{2,}', ' ', line).strip() for line in cleaned.splitlines()).strip()


def _format_codecs(codecs_str):
    raw = (codecs_str or '').lower()
    video = ''
    audio = ''
    if 'avc1' in raw or 'h264' in raw:
        video = 'H.264'
    elif 'hvc1' in raw or 'hev1' in raw or 'hevc' in raw:
        video = 'H.265'
    elif 'av01' in raw:
        video = 'AV1'
    if 'ec-3' in raw:
        audio = 'E-AC3'
    elif 'ac-3' in raw:
        audio = 'AC3'
    elif 'mp4a' in raw or 'aac' in raw:
        audio = 'AAC'
    elif 'opus' in raw:
        audio = 'Opus'
    parts = [p for p in (video, audio) if p]
    return ' / '.join(parts)


def _video_codec_kodi(codecs_str):
    raw = (codecs_str or '').lower()
    if 'avc1' in raw or 'h264' in raw:
        return 'h264'
    if 'hvc1' in raw or 'hev1' in raw or 'hevc' in raw:
        return 'hevc'
    if 'av01' in raw:
        return 'av1'
    return ''


def _audio_codec_kodi(codecs_str):
    raw = (codecs_str or '').lower()
    if 'ec-3' in raw:
        return 'eac3'
    if 'ac-3' in raw:
        return 'ac3'
    if 'mp4a' in raw or 'aac' in raw:
        return 'aac'
    if 'opus' in raw:
        return 'opus'
    return ''


def _format_stream_summary(variant, auto_mode=False):
    if not isinstance(variant, dict):
        return ''
    parts = []
    w = int(variant.get('width') or 0)
    h = int(variant.get('height') or 0)
    if w and h:
        parts.append('%dx%d' % (w, h))
    elif h:
        parts.append('%dp' % h)
    fps = float(variant.get('frame_rate') or 0.0)
    if fps >= 1.0:
        fps_str = ('%d' % int(round(fps))) if abs(fps - round(fps)) < 0.1 else ('%.2f' % fps)
        parts.append('%s fps' % fps_str)
    bw = int(variant.get('bandwidth') or 0)
    if bw >= 1000000:
        parts.append('%.1f Mbps' % (bw / 1000000.0))
    elif bw >= 1000:
        parts.append('%d kbps' % int(round(bw / 1000.0)))
    codecs = _format_codecs(variant.get('codecs', ''))
    if codecs:
        parts.append(codecs)
    summary = ' • '.join(parts) if parts else (variant.get('label') or 'HLS')
    if auto_mode:
        summary = '%s (Auto)' % summary
    return summary


class PdcKodiApp:
    """Thin Kodi UI adapter over shared pdc_core.PdcClient."""

    def __init__(self, base_url, handle, client=None):
        self.base_url = base_url
        self.handle = int(handle)
        self.addon = xbmcaddon.Addon(ADDON_ID)
        self.addon_name = self.addon.getAddonInfo('name') or 'PDC.tv'
        self.default_icon = os.path.join(_ADDON_DIR, 'icon.png')
        self.default_fanart = os.path.join(_ADDON_DIR, 'fanart.jpg')
        self.profile_dir = xbmcvfs.translatePath(self.addon.getAddonInfo('profile'))
        if self.profile_dir and not os.path.isdir(self.profile_dir):
            try:
                os.makedirs(self.profile_dir, exist_ok=True)
            except OSError:
                xbmcvfs.mkdirs(self.profile_dir)
        self.session_path = os.path.join(self.profile_dir, 'session.json')
        self.cache_path = os.path.join(self.profile_dir, 'cache.json')
        self.signin_lock_path = os.path.join(self.profile_dir, 'signin.lock')
        country_code = (self.addon.getSetting('country_code') or 'CZ').strip().upper() or 'CZ'
        self.client = client or PdcClient(country_code=country_code)
        self.client.country_code = country_code
        self.client.load_session(self._load_json(self.session_path))
        self._cache = self._load_json(self.cache_path)

    def loc(self, string_id):
        return self.addon.getLocalizedString(int(string_id))

    def log(self, message, level=None):
        if level is None:
            level = getattr(xbmc, 'LOGINFO', 1)
        xbmc.log('[%s] %s' % (ADDON_ID, message), level)

    def build_url(self, **params):
        clean = {k: str(v) for k, v in params.items() if v is not None and v != ''}
        return '%s?%s' % (self.base_url, urlencode(clean))

    def _load_json(self, path):
        if not path or not os.path.isfile(path):
            return {}
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_json(self, path, data, secret=False):
        if not path:
            return
        tmp_path = path + '.tmp'
        try:
            with open(tmp_path, 'w', encoding='utf-8') as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
            if secret and os.name == 'posix':
                try:
                    os.chmod(tmp_path, 0o600)
                except OSError:
                    pass
            os.replace(tmp_path, path)
        except Exception as exc:
            self.log('Failed to write %s: %s' % (os.path.basename(path), exc))

    def _save_session(self):
        self._save_json(self.session_path, self.client.export_session(), secret=True)

    def _save_cache(self):
        self._save_json(self.cache_path, self._cache, secret=False)

    def _kodi_major_version(self):
        raw = xbmc.getInfoLabel('System.BuildVersion') or ''
        match = re.match(r'^(\d+)', raw.strip())
        return int(match.group(1)) if match else 20

    def _credentials(self):
        email = (self.addon.getSetting('email') or '').strip()
        password = self.addon.getSetting('password') or ''
        return email, password

    def _forget_password(self):
        """PDC.tv terms (2.8.5) forbid storing the password in plain text: drop it after use."""
        if self.addon.getSetting('password'):
            self.addon.setSetting('password', '')

    def _drop_session(self):
        self.client.clear_session()
        try:
            if os.path.isfile(self.session_path):
                os.remove(self.session_path)
        except OSError:
            pass

    def _authenticate(self):
        """Sign in with a freshly entered password, or keep the stored token session alive.

        Returns the signed-in email, or '' in guest mode. Raises PdcAuthError/PdcApiError.
        The password is never kept in settings after an attempt.
        """
        email, password = self._credentials()
        if not email:
            if self.client.export_session():
                self._drop_session()
            self._forget_password()
            return ''
        if password:
            try:
                self.client.ensure_logged_in(email, password)
            finally:
                self._forget_password()
            self._save_session()
            return email
        if not self.client.has_session_for(email):
            if self.client.export_session():
                self._drop_session()
            return ''
        try:
            self.client.restore_session(email)
        except PdcAuthError:
            self._drop_session()
            raise
        self._save_session()
        return email

    def _ensure_session_quiet(self, check_entitlements=True):
        """Refresh the token session (or finish a pending sign-in); stay in guest mode otherwise."""
        try:
            email = self._authenticate()
            if email and check_entitlements:
                self.client.check_entitlements()
                self._save_session()
        except (PdcAuthError, PdcApiError) as exc:
            self.log('Quiet login/entitlements warning: %s' % exc)

    def _active_sort_key(self):
        saved = self._cache.get('active_sort')
        if saved in SORT_LABELS:
            return saved
        default_sort = (self.addon.getSetting('default_sort') or 'newest').strip()
        return default_sort if default_sort in SORT_LABELS else 'newest'

    def _page_size(self):
        try:
            val = int(self.addon.getSetting('page_size') or '50')
            return val if val in (25, 50, 100) else 50
        except ValueError:
            return 50

    def _normalize_access_filter(self, val):
        key = (val or '').strip().lower()
        if key == 'free_only':
            key = 'free'
        elif key == 'paid':
            key = 'pdctv'
        return key if key in ACCESS_FILTER_LABELS else 'account'

    def _active_access_filter(self):
        saved = self._cache.get('active_access')
        if saved:
            norm = self._normalize_access_filter(saved)
            if saved in ACCESS_FILTER_LABELS or saved in ('free_only', 'paid'):
                return norm
        return self._normalize_access_filter(self.addon.getSetting('access_filter') or 'account')

    def _access_badge_style(self):
        style = (self.addon.getSetting('access_badge_style') or '').strip()
        if style in ('text', 'compact', 'off'):
            return style
        return 'text'

    def _format_tier_badge(self, tier):
        style = self._access_badge_style()
        if style == 'off':
            return ''
        table = TIER_BADGES_COMPACT if style == 'compact' else TIER_BADGES_TEXT
        return table.get(tier, table['paid'])

    def _account_status_short(self):
        tier = self.client.account_tier()
        if tier == 'paid':
            return self.loc(30222)
        if tier == 'free':
            return self.loc(30221)
        return self.loc(30220)

    def _set_video_info(self, list_item, title, plot='', duration=0, year=0, aired='', genres=None):
        if hasattr(list_item, 'getVideoInfoTag'):
            tag = list_item.getVideoInfoTag()
            tag.setTitle(title)
            if plot:
                tag.setPlot(plot)
            if duration:
                tag.setDuration(int(duration))
            if year:
                tag.setYear(int(year))
            if aired:
                tag.setFirstAired(aired)
            if genres:
                tag.setGenres(list(genres))
            tag.setMediaType('video')
        else:
            info = {'title': title, 'mediatype': 'video'}
            if plot:
                info['plot'] = plot
            if duration:
                info['duration'] = int(duration)
            if year:
                info['year'] = int(year)
            if aired:
                info['aired'] = aired
            if genres:
                info['genre'] = list(genres)
            list_item.setInfo('video', info)

    def _attach_stream_details(self, list_item, variant):
        w = int(variant.get('width') or 0)
        h = int(variant.get('height') or 0)
        vcodec = _video_codec_kodi(variant.get('codecs', ''))
        acodec = _audio_codec_kodi(variant.get('codecs', ''))
        aspect = (float(w) / float(h)) if (w and h) else 0.0
        if hasattr(list_item, 'getVideoInfoTag') and hasattr(xbmc, 'VideoStreamDetail'):
            tag = list_item.getVideoInfoTag()
            if hasattr(tag, 'addVideoStream') and (w or h or vcodec):
                try:
                    tag.addVideoStream(xbmc.VideoStreamDetail(width=w, height=h, aspect=aspect, codec=vcodec))
                except Exception:
                    pass
            if hasattr(tag, 'addAudioStream') and hasattr(xbmc, 'AudioStreamDetail') and acodec:
                try:
                    tag.addAudioStream(xbmc.AudioStreamDetail(channels=2, codec=acodec))
                except Exception:
                    pass
        elif hasattr(list_item, 'addStreamInfo'):
            if w or h or vcodec:
                vinfo = {}
                if w:
                    vinfo['width'] = w
                if h:
                    vinfo['height'] = h
                if aspect:
                    vinfo['aspect'] = aspect
                if vcodec:
                    vinfo['codec'] = vcodec
                list_item.addStreamInfo('video', vinfo)
            if acodec:
                list_item.addStreamInfo('audio', {'codec': acodec, 'channels': 2})

    def _set_art(self, list_item, thumb='', fanart=''):
        list_item.setArt({
            'thumb': thumb or self.default_icon,
            'icon': thumb or self.default_icon,
            'poster': thumb or self.default_icon,
            'fanart': fanart or self.default_fanart,
        })

    def _add_dir(self, label, url, thumb='', fanart='', plot=''):
        li = xbmcgui.ListItem(label=label)
        self._set_art(li, thumb=thumb, fanart=fanart)
        if plot:
            self._set_video_info(li, title=label, plot=plot)
        xbmcplugin.addDirectoryItem(self.handle, url, li, isFolder=True)

    def _add_action_item(self, label, url, thumb='', fanart='', plot='', context_menu=None):
        li = xbmcgui.ListItem(label=label)
        self._set_art(li, thumb=thumb, fanart=fanart)
        if plot:
            self._set_video_info(li, title=label, plot=plot)
        if context_menu:
            li.addContextMenuItems(context_menu)
        xbmcplugin.addDirectoryItem(self.handle, url, li, isFolder=False)

    def _locked_reason(self, tier):
        """Predict access we know the current account lacks (guest/unpaid), so the item never
        starts a doomed playback attempt. Kodi counts failed attempts and shows its own
        "Playback failed" dialog; an action item with our own explanation avoids that."""
        account = self.client.account_tier()
        if account == 'guest' and tier == 'freemium':
            return 'login_required'
        if account == 'guest' and tier != 'free':
            return 'login_paid_required'
        if account == 'free' and tier not in ('free', 'freemium'):
            return 'subscription_required'
        return ''

    def _tier_label(self, tier):
        if tier == 'free':
            return self.loc(30130)
        if tier == 'freemium':
            return self.loc(30131)
        return self.loc(30132)

    def _localize_category(self, slug_or_name, fallback=''):
        raw = (slug_or_name or '').strip()
        key = re.sub(r'[–—]+', '-', raw.lower())
        sid = CATEGORY_LABELS.get(key)
        if sid:
            return self.loc(sid)
        return fallback or raw

    def _format_video_plot(self, item):
        lines = []
        if item.get('aired'):
            lines.append(self.loc(30135) % item['aired'])
        lines.append(self.loc(30134) % self._tier_label(item.get('tier', 'paid')))
        if item.get('categories'):
            loc_cats = [self._localize_category(c, fallback=c) for c in item['categories']]
            lines.append(self.loc(30136) % ', '.join(loc_cats))
        if item.get('tags'):
            lines.append(self.loc(30137) % ', '.join(item['tags'][:8]))
        if item.get('description'):
            desc = _sanitize_kodi_text(item['description'], single_line=False)
            if desc:
                lines.append('')
                lines.append(desc)
        return '\n'.join(lines)

    def _get_cached_categories(self):
        entry = self._cache.get('categories')
        now = int(time.time())
        if isinstance(entry, dict) and (now - entry.get('ts', 0)) < CATEGORIES_TTL and entry.get('data'):
            return entry['data']
        data = self.client.get_categories()
        self._cache['categories'] = {'ts': now, 'data': data}
        self._save_cache()
        return data

    def _get_cached_players(self):
        entry = self._cache.get('players')
        now = int(time.time())
        if isinstance(entry, dict) and (now - entry.get('ts', 0)) < PLAYERS_TTL and entry.get('data'):
            return entry['data']
        data = self.client.get_players(page_size=64)
        self._cache['players'] = {'ts': now, 'data': data}
        self._save_cache()
        return data

    def _notify_error(self, message):
        xbmcgui.Dialog().notification(self.addon_name, message, xbmcgui.NOTIFICATION_ERROR, 5000)

    def _notify_info(self, message):
        xbmcgui.Dialog().notification(self.addon_name, message, xbmcgui.NOTIFICATION_INFO, 4000)

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------
    def route_root(self):
        xbmcplugin.setContent(self.handle, 'videos')
        self._ensure_session_quiet(check_entitlements=True)
        def info(desc_id):
            return self.loc(desc_id)

        self._add_dir(self.loc(30100), self.build_url(action='live'), plot=info(30230))
        self._add_dir(self.loc(30101), self.build_url(action='categories'), plot=info(30231))
        self._add_dir(self.loc(30102), self.build_url(action='videos', mode='latest'), plot=info(30232))
        self._add_dir(self.loc(30103), self.build_url(action='videos', mode='long'), plot=info(30233))
        self._add_dir(self.loc(30104), self.build_url(action='years'), plot=info(30234))
        self._add_dir(self.loc(30105), self.build_url(action='players'), plot=info(30235))
        self._add_dir(self.loc(30106), self.build_url(action='search'), plot=info(30236))
        account_ctx = [
            (self.loc(30212), 'RunPlugin(%s)' % self.build_url(action='open_settings')),
            (self.loc(30013), 'RunPlugin(%s)' % self.build_url(action='clear_session')),
        ]
        self._add_action_item(
            self.loc(30108) % self._account_status_short(),
            self.build_url(action='account_status'),
            plot=info(30237),
            context_menu=account_ctx,
        )
        xbmcplugin.endOfDirectory(self.handle, cacheToDisc=False)

    def route_live(self):
        xbmcplugin.setContent(self.handle, 'videos')
        try:
            streams = self.client.get_streams(page_size=100)
            schedule = self.client.get_scheduler(page_size=50, streams=streams)
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        active_streams = [s for s in streams if s.get('is_live')]
        for stream in active_streams:
            self._add_stream_item(stream)

        if not active_streams:
            self._add_action_item(
                self.loc(30128),
                self.build_url(action='noop'),
                plot=self.loc(30128),
            )

        self._add_dir(
            self.loc(30117) % len(schedule),
            self.build_url(action='schedule'),
        )
        self._add_dir(
            self.loc(30116) % len(streams),
            self.build_url(action='live_all_channels'),
        )
        xbmcplugin.endOfDirectory(self.handle)

    def route_live_all_channels(self):
        xbmcplugin.setContent(self.handle, 'videos')
        try:
            streams = self.client.get_streams(page_size=100)
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        for stream in streams:
            self._add_stream_item(stream)
        xbmcplugin.endOfDirectory(self.handle)

    def _add_stream_item(self, stream):
        title = _sanitize_kodi_text(stream['title'])
        prefix = self.loc(30118) if stream.get('is_live') else self.loc(30119)
        tier = stream.get('tier') or ''
        if not tier:
            ents = [str(e).lower() for e in (stream.get('entitlements') or [])]
            if not ents or 'free' in ents:
                tier = 'free'
            elif 'freemium' in ents:
                tier = 'freemium'
            else:
                tier = 'paid'
        tier_badge = self._format_tier_badge(tier)
        label = '%s %s %s' % (tier_badge, prefix, title) if tier_badge else '%s %s' % (prefix, title)
        if not stream.get('is_country_allowed', True):
            label = '%s %s' % (label, self.loc(30123))
        avail_id = 30138 if stream.get('is_country_allowed', True) else 30139
        plot = '\n'.join([
            self.loc(avail_id) % self.client.country_code,
            self.loc(30134) % self._tier_label(tier),
        ])
        li = xbmcgui.ListItem(label=label)
        self._set_art(li, thumb=stream.get('thumb', ''), fanart=stream.get('fanart', ''))
        self._set_video_info(li, title=title, plot=plot)
        locked = self._locked_reason(tier)
        if locked:
            li.setProperty('IsPlayable', 'false')
            xbmcplugin.addDirectoryItem(
                self.handle, self.build_url(action='play_error', reason=locked), li, isFolder=False
            )
            return
        li.setProperty('IsPlayable', 'true')
        url = self.build_url(
            action='play',
            video_id=stream['id'],
            playback_id=stream.get('playback_id', ''),
            media_type=stream.get('media_type', 'live-stream'),
            title=title,
            tier=tier,
            country_ok='1' if stream.get('is_country_allowed', True) else '0',
        )
        xbmcplugin.addDirectoryItem(self.handle, url, li, isFolder=False)

    def route_schedule(self):
        xbmcplugin.setContent(self.handle, 'videos')
        try:
            try:
                streams = self.client.get_streams(page_size=100)
            except PdcApiError:
                streams = []
            entries = self.client.get_scheduler(page_size=50, streams=streams)
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        for entry in entries:
            if entry.get('is_now'):
                badge = self.loc(30120)
            elif entry.get('is_upcoming'):
                badge = self.loc(30121)
            else:
                badge = self.loc(30122)
            time_str = entry.get('start_local', '')
            if time_str and entry.get('finish_local'):
                time_str = '%s-%s' % (time_str, entry['finish_local'])
            title = _sanitize_kodi_text(entry['title'])
            label = '%s %s | %s' % (badge, time_str, title) if time_str else '%s %s' % (badge, title)
            tier = entry.get('tier') or ''
            tier_badge = self._format_tier_badge(tier) if tier else ''
            if tier_badge:
                label = '%s %s' % (tier_badge, label)
            if not entry.get('is_country_allowed', True):
                label = '%s %s' % (label, self.loc(30123))
            avail_id = 30138 if entry.get('is_country_allowed', True) else 30139
            plot_lines = [self.loc(avail_id) % self.client.country_code]
            if tier:
                plot_lines.append(self.loc(30134) % self._tier_label(tier))
            if entry.get('description'):
                desc = _sanitize_kodi_text(entry['description'], single_line=False)
                if desc:
                    plot_lines.append('')
                    plot_lines.append(desc)
            self._add_action_item(
                label=label,
                url=self.build_url(
                    action='schedule_info',
                    title=title,
                    start_local=time_str,
                ),
                thumb=entry.get('thumb', ''),
                fanart=entry.get('fanart', ''),
                plot='\n'.join(plot_lines),
            )
        xbmcplugin.endOfDirectory(self.handle)

    def route_schedule_info(self, params):
        start_local = params.get('start_local', '')
        title = params.get('title', self.addon_name)
        xbmcgui.Dialog().ok(title, self.loc(30211) % (start_local or '-'))

    def route_categories(self):
        xbmcplugin.setContent(self.handle, 'videos')
        try:
            categories = self._get_cached_categories()
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        for cat in categories:
            self._add_dir(
                label=self._localize_category(cat.get('slug', ''), fallback=cat.get('name', '')),
                url=self.build_url(action='videos', mode='category', category=cat['slug']),
                thumb=cat.get('thumb', ''),
                fanart=cat.get('fanart', ''),
            )
        xbmcplugin.endOfDirectory(self.handle)

    def route_years(self):
        xbmcplugin.setContent(self.handle, 'videos')
        current_year = datetime.date.today().year
        for yr in range(current_year, 2019, -1):
            self._add_dir(
                label=str(yr),
                url=self.build_url(action='videos', mode='year', year=yr),
            )
        self._add_dir(
            label=self.loc(30112) % 2019,
            url=self.build_url(action='videos', mode='year_max', year_max=2019),
        )
        xbmcplugin.endOfDirectory(self.handle)

    def route_players(self):
        xbmcplugin.setContent(self.handle, 'videos')
        self._add_action_item(self.loc(30140), self.build_url(action='search_new'))
        try:
            players = self._get_cached_players()
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        for player in players:
            rank = player.get('ranking')
            prefix = '#%d ' % rank if rank and rank < 9999 else ''
            nick = ' (%s)' % player['nickname'] if player.get('nickname') else ''
            label = '%s%s%s' % (prefix, player['name'], nick)
            self._add_dir(
                label=label,
                url=self.build_url(action='videos', mode='player', player_id=player['id']),
                thumb=player.get('thumb', ''),
            )
        xbmcplugin.endOfDirectory(self.handle)

    def route_search(self):
        xbmcplugin.setContent(self.handle, 'videos')
        self._add_action_item(self.loc(30113), self.build_url(action='search_new'))
        history = self._cache.get('search_history') or []
        for term in history:
            self._add_dir(
                label=term,
                url=self.build_url(action='videos', mode='search', query=term),
            )
        if history:
            self._add_action_item(self.loc(30114), self.build_url(action='search_clear'))
        xbmcplugin.endOfDirectory(self.handle)

    def route_search_new(self):
        term = xbmcgui.Dialog().input(self.loc(30115), type=xbmcgui.INPUT_ALPHANUM)
        term = (term or '').strip()
        if not term:
            return
        history = [h for h in (self._cache.get('search_history') or []) if h.lower() != term.lower()]
        history.insert(0, term)
        self._cache['search_history'] = history[:MAX_SEARCH_HISTORY]
        self._save_cache()
        target = self.build_url(action='videos', mode='search', query=term)
        xbmc.executebuiltin('Container.Update(%s)' % target)

    def route_search_clear(self):
        self._cache['search_history'] = []
        self._save_cache()
        xbmc.executebuiltin('Container.Refresh')

    def route_change_sort(self):
        labels = [self.loc(SORT_LABELS[k]) for k in SORT_ORDER]
        idx = xbmcgui.Dialog().select(self.loc(30124), labels)
        if idx < 0 or idx >= len(SORT_ORDER):
            return
        self._cache['active_sort'] = SORT_ORDER[idx]
        self._save_cache()
        xbmc.executebuiltin('Container.Refresh')

    def route_change_access(self):
        labels = [self.loc(ACCESS_FILTER_LABELS[k]) for k in ACCESS_FILTER_ORDER]
        idx = xbmcgui.Dialog().select(self.loc(30129), labels)
        if idx < 0 or idx >= len(ACCESS_FILTER_ORDER):
            return
        self._cache['active_access'] = ACCESS_FILTER_ORDER[idx]
        self._save_cache()
        xbmc.executebuiltin('Container.Refresh')

    def route_videos(self, params):
        xbmcplugin.setContent(self.handle, 'videos')
        self._ensure_session_quiet(check_entitlements=True)
        sort_key = self._active_sort_key()
        access_filter = self._active_access_filter()
        page = max(1, int(params.get('page', '1') or '1'))
        page_size = self._page_size()
        tier = self.client.account_tier()

        mode = params.get('mode', 'latest')
        query = build_search_query(
            category=params.get('category') if mode == 'category' else None,
            year=int(params['year']) if mode == 'year' and params.get('year') else None,
            year_max=int(params['year_max']) if mode == 'year_max' and params.get('year_max') else None,
            player_id=params.get('player_id') if mode == 'player' else None,
            min_duration=1800 if mode == 'long' else None,
            search_term=params.get('query') if mode == 'search' else None,
            access_filter=access_filter,
            account_tier=tier,
        )

        try:
            result = self.client.search_videos(query, sort_key=sort_key, page=page, page_size=page_size)
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.endOfDirectory(self.handle, succeeded=False)
            return

        # Top quick switchers (refresh in place without stacking Back history)
        sort_label = self.loc(30110) % self.loc(SORT_LABELS[sort_key])
        self._add_action_item(sort_label, self.build_url(action='change_sort'))
        access_label = self.loc(30109) % self.loc(ACCESS_FILTER_LABELS[access_filter])
        self._add_action_item(access_label, self.build_url(action='change_access'))

        items = result.get('items') or []
        if not items:
            self._notify_info(self.loc(30127))

        ctx_menu = [
            (self.loc(30126), 'RunPlugin(%s)' % self.build_url(action='change_sort')),
            (self.loc(30141), 'RunPlugin(%s)' % self.build_url(action='change_access')),
        ]
        for vid in items:
            title = _sanitize_kodi_text(vid['title'])
            label = title
            badge = self._format_tier_badge(vid.get('tier', 'paid'))
            if badge:
                label = '%s %s' % (badge, label)
            li = xbmcgui.ListItem(label=label)
            self._set_art(li, thumb=vid.get('thumb', ''), fanart=vid.get('fanart', ''))
            self._set_video_info(
                li,
                title=title,
                plot=self._format_video_plot(vid),
                duration=vid.get('duration', 0),
                year=vid.get('year', 0),
                aired=vid.get('aired', ''),
                genres=vid.get('categories') or ['Darts'],
            )
            li.addContextMenuItems(ctx_menu)
            locked = self._locked_reason(vid.get('tier', 'paid'))
            if locked:
                li.setProperty('IsPlayable', 'false')
                xbmcplugin.addDirectoryItem(
                    self.handle, self.build_url(action='play_error', reason=locked), li, isFolder=False
                )
                continue
            li.setProperty('IsPlayable', 'true')
            play_url = self.build_url(
                action='play',
                video_id=vid['id'],
                playback_id=vid.get('playback_id', ''),
                media_type=vid.get('media_type', 'video'),
                title=title,
                tier=vid.get('tier', 'paid'),
                aired=vid.get('aired', ''),
                duration=vid.get('duration', 0),
            )
            xbmcplugin.addDirectoryItem(self.handle, play_url, li, isFolder=False)

        total_pages = result.get('total_pages', 1)
        if page < total_pages:
            next_params = dict(params)
            next_params['action'] = 'videos'
            next_params['page'] = str(page + 1)
            self._add_dir(
                label=self.loc(30111) % (page + 1, total_pages),
                url=self.build_url(**next_params),
            )

        xbmcplugin.endOfDirectory(self.handle, cacheToDisc=False)

    def route_play(self, params):
        video_id = params.get('video_id', '')
        playback_id = params.get('playback_id', '')
        media_type = params.get('media_type', 'video')
        title = params.get('title', '')
        try:
            self._authenticate()
        except PdcAuthError as exc:
            # Expired/invalid session: tell the user, then continue as guest (Free content still plays).
            self._notify_error(self.loc(30206) % exc.message)
        except PdcApiError as exc:
            self.log('Session refresh failed before playback: %s' % exc)

        try:
            playback = self.client.resolve_playback(
                video_id=video_id,
                playback_id=playback_id,
                media_type=media_type,
                dvr_mode=(media_type == 'live-stream'),
            )
        except PdcAuthError as exc:
            self._notify_error(self.loc(30206) % exc.message)
            xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
            return
        except PdcPlaybackError as exc:
            xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
            # Explain from a separate plugin call so this resolver returns at once. Kodi waits for
            # the resolver script to end; time spent in our dialog/settings would count as a failed
            # playback attempt (20 s playlist timeout) and trigger Kodi's own "Playback failed".
            reason = exc.reason_key
            if reason == 'login_required' and params.get('tier') not in (None, '', 'free', 'freemium'):
                reason = 'login_paid_required'
            xbmc.executebuiltin('RunPlugin(%s)' % self.build_url(
                action='play_error', reason=reason, code=exc.code or exc.message))
            return
        except PdcApiError as exc:
            self._notify_error(self.loc(30207) % exc.message)
            xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
            return

        stream_url = playback['master_url']
        use_master = True
        variants = []
        subtitle_tracks = []
        subtitles = []
        chosen = None
        quality_pref = (self.addon.getSetting('video_quality') or 'auto').strip()

        hls_info = {}
        try:
            hls_info = self.client.fetch_hls_info(stream_url)
            variants = hls_info.get('variants') or []
            subtitle_tracks = hls_info.get('subtitles') or []
            subtitles = [s['uri'] for s in subtitle_tracks if s.get('uri')]
            if quality_pref == 'ask' and variants:
                choices = [self.loc(30027)] + [v['label'] for v in variants]
                idx = xbmcgui.Dialog().select(self.loc(30125), choices)
                if idx < 0:
                    xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
                    return
                if idx > 0:
                    chosen = variants[idx - 1]
                    stream_url = chosen['url']
                    use_master = False
            elif quality_pref.isdigit() and variants:
                chosen = select_variant(variants, max_height=int(quality_pref))
                if chosen:
                    stream_url = chosen['url']
                    use_master = False
        except PdcApiError as exc:
            self.log('HLS master parse fallback to master URL: %s' % exc)

        active_variant = chosen if chosen else (variants[0] if variants else None)
        play_plot_lines = []
        if active_variant:
            summary = _format_stream_summary(active_variant, auto_mode=use_master)
            if summary:
                play_plot_lines.append(self.loc(30160) % summary)
        if subtitle_tracks:
            sub_names = []
            for st in subtitle_tracks:
                nm = (st.get('name') or st.get('language') or '').strip()
                if nm and nm not in sub_names:
                    sub_names.append(nm)
            if sub_names:
                play_plot_lines.append(self.loc(30162) % ', '.join(sub_names))
        if params.get('country_ok') in ('0', '1'):
            avail_id = 30138 if params.get('country_ok') == '1' else 30139
            play_plot_lines.append(self.loc(avail_id) % self.client.country_code)
        if params.get('aired'):
            play_plot_lines.append(self.loc(30135) % params['aired'])
        if params.get('tier'):
            play_plot_lines.append(self.loc(30134) % self._tier_label(params['tier']))

        play_item = xbmcgui.ListItem(label=title, path=stream_url)
        if play_plot_lines:
            try:
                dur = int(params.get('duration') or 0)
            except ValueError:
                dur = 0
            self._set_video_info(
                play_item,
                title=title,
                plot='\n'.join(play_plot_lines),
                duration=dur,
                aired=params.get('aired', ''),
            )
        if active_variant:
            self._attach_stream_details(play_item, active_variant)
        play_item.setMimeType('application/vnd.apple.mpegurl')
        play_item.setContentLookup(False)

        use_isa = (self.addon.getSetting('use_isa') or 'true').lower() == 'true'
        has_isa = bool(xbmc.getCondVisibility('System.HasAddon(inputstream.adaptive)'))
        if use_isa and has_isa and use_master:
            isa_manifest = (self.addon.getSetting('isa_manifest') or 'original').strip()
            self.log('ISA playback: manifest=%s, android=%s' % (
                isa_manifest, bool(xbmc.getCondVisibility('System.Platform.Android'))))
            if isa_manifest != 'original' and hls_info.get('raw'):
                local = self._write_isa_manifest(hls_info['raw'], playback['master_url'], isa_manifest)
                if local:
                    play_item.setPath(local)
            play_item.setProperty('inputstream', 'inputstream.adaptive')
            if self._kodi_major_version() < 21:
                play_item.setProperty('inputstream.adaptive.manifest_type', 'hls')
        elif not use_master and subtitles:
            play_item.setSubtitles(subtitles)

        xbmcplugin.setResolvedUrl(self.handle, True, play_item)

    def _write_isa_manifest(self, raw, master_url, mode):
        """Diagnostic: feed ISA a rewritten local master playlist (no subtitles / one variant)."""
        try:
            text = rewrite_master_playlist(
                raw, base_url=master_url, drop_subtitles=True,
                only_height=720 if mode == 'single720' else None)
            path = os.path.join(self.profile_dir, 'isa_master.m3u8')
            with open(path, 'w') as handle:
                handle.write(text)
            self.log('ISA manifest rewritten (%s): %s' % (mode, path))
            return path
        except Exception as exc:  # pragma: no cover - diagnostics only
            self.log('ISA manifest rewrite failed: %s' % exc)
            return ''

    def route_play_error(self, params):
        reason = params.get('reason', '')
        if reason in ('login_required', 'login_paid_required'):
            # Paid (Premium) content needs a subscription, not just any account
            msg_id = 30201 if reason == 'login_paid_required' else 30200
            if xbmcgui.Dialog().yesno(self.addon_name, self.loc(msg_id) + '[CR]' + self.loc(30210)):
                self.addon.openSettings()
            return
        str_id = REASON_STRING_IDS.get(reason)
        msg = self.loc(str_id) if str_id else (self.loc(30205) % (params.get('code') or reason or '?'))
        xbmcgui.Dialog().ok(self.addon_name, msg)

    def _account_status_parts(self, ents):
        tier = self.client.account_tier()
        if tier == 'paid':
            status_text = self.loc(30132)
            norm_ents = ['Premium' if str(e).lower() == 'pdctv' else str(e) for e in (ents or [])]
            ents_text = ', '.join(norm_ents) if norm_ents else 'Premium'
        else:
            status_text = self.loc(30131)
            ents_text = 'Freemium'
        return status_text, ents_text

    def _format_account_status_dialog(self, email, ents):
        status_text, ents_text = self._account_status_parts(ents)
        return self.loc(30209) % (email, status_text, ents_text)

    def route_sign_in(self):
        self._save_json(self.signin_lock_path, {'ts': time.time()}, secret=False)
        try:
            email, password = self._credentials()
            if not email or not password:
                self._notify_error(self.loc(30215))
                return
            try:
                self.client.ensure_logged_in(email, password, force_login=True)
                ents = self.client.check_entitlements(force=True)
            except PdcAuthError as exc:
                self._drop_session()
                self._notify_error(self.loc(30206) % exc.message)
                xbmc.executebuiltin('Container.Refresh')
                return
            except PdcApiError as exc:
                self._notify_error(self.loc(30207) % exc.message)
                return
            finally:
                self._forget_password()

            self._save_session()
            status_text, ents_text = self._account_status_parts(ents)
            self._notify_info(self.loc(30214) % (email, status_text, ents_text))
            xbmc.executebuiltin('Container.Refresh')
        finally:
            try:
                if os.path.isfile(self.signin_lock_path):
                    os.remove(self.signin_lock_path)
            except OSError:
                pass

    def route_account_status(self):
        # Also reachable from Settings (button saves & closes first): if a new password was just
        # entered, this call signs in. The lock stops service.py from signing in a second time.
        self._save_json(self.signin_lock_path, {'ts': time.time()}, secret=False)
        try:
            self._route_account_status()
        finally:
            try:
                if os.path.isfile(self.signin_lock_path):
                    os.remove(self.signin_lock_path)
            except OSError:
                pass

    def _route_account_status(self):
        try:
            email = self._authenticate()
            if not email:
                if xbmcgui.Dialog().yesno(self.loc(30107), self.loc(30217) + '[CR]' + self.loc(30210)):
                    self.addon.openSettings()
                return
            ents = self.client.check_entitlements(force=True)
            self._save_session()
        except PdcAuthError as exc:
            xbmcgui.Dialog().ok(self.addon_name, self.loc(30206) % exc.message)
            xbmc.executebuiltin('Container.Refresh')
            return
        except PdcApiError as exc:
            xbmcgui.Dialog().ok(self.addon_name, self.loc(30207) % exc.message)
            return

        xbmcgui.Dialog().ok(self.loc(30107), self._format_account_status_dialog(email, ents))
        xbmc.executebuiltin('Container.Refresh')

    def route_about(self):
        lines = [
            '%s: %s' % (self.loc(30242), self.addon.getAddonInfo('version') or '?'),
            '%s: %s' % (self.loc(30243), PROJECT_URL),
            '%s: %s' % (self.loc(30244), AUTHOR_URL),
        ]
        xbmcgui.Dialog().ok(self.loc(30241), '[CR]'.join(lines))

    def route_clear_session(self):
        self.client.clear_session()
        self.addon.setSetting('email', '')
        self.addon.setSetting('password', '')
        for p in (self.session_path, self.signin_lock_path):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass
        self._notify_info(self.loc(30208))
        xbmc.executebuiltin('Container.Refresh')

    def dispatch(self, query_string):
        params = dict(parse_qsl(query_string.lstrip('?')))
        action = params.get('action', 'root')
        if action == 'root':
            self.route_root()
        elif action == 'live':
            self.route_live()
        elif action == 'live_all_channels':
            self.route_live_all_channels()
        elif action == 'schedule':
            self.route_schedule()
        elif action == 'schedule_info':
            self.route_schedule_info(params)
        elif action == 'categories':
            self.route_categories()
        elif action == 'years':
            self.route_years()
        elif action == 'players':
            self.route_players()
        elif action == 'search':
            self.route_search()
        elif action == 'search_new':
            self.route_search_new()
        elif action == 'search_clear':
            self.route_search_clear()
        elif action == 'change_sort':
            self.route_change_sort()
        elif action == 'change_access':
            self.route_change_access()
        elif action == 'videos':
            self.route_videos(params)
        elif action == 'play':
            self.route_play(params)
        elif action == 'play_error':
            self.route_play_error(params)
        elif action == 'sign_in':
            self.route_sign_in()
        elif action == 'open_settings':
            self.addon.openSettings()
        elif action == 'account_status':
            self.route_account_status()
        elif action == 'clear_session':
            self.route_clear_session()
        elif action == 'about':
            self.route_about()
        elif action == 'noop':
            return
        else:
            self.route_root()


def run(argv=None, client=None):
    args = argv if argv is not None else sys.argv
    base_url = args[0] if len(args) > 0 else 'plugin://%s/' % ADDON_ID
    handle = int(args[1]) if len(args) > 1 else -1
    query = args[2] if len(args) > 2 else ''
    app = PdcKodiApp(base_url=base_url, handle=handle, client=client)
    app.dispatch(query)


if __name__ == '__main__':
    run()
