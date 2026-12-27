# -*- coding: utf-8 -*-
"""PDC.tv JSON:API client, Lucene query builder, and playback resolver (Py 2.7 + Py 3)."""
from __future__ import absolute_import, division, unicode_literals

import json
import re
import time
import unicodedata

from .cognito_srp import (
    CognitoSrpClient,
    hash_email,
    is_token_valid,
)
from .compat import (
    DEFAULT_UA,
    default_http_request,
    format_local_datetime,
    format_local_time,
    parse_iso_utc_ts,
    parse_qs,
    strip_html,
    to_text,
    url_parse,
    url_quote,
)
from .errors import (
    PLAYBACK_ERROR_CODES,
    PdcApiError,
    PdcAuthError,
    PdcPlaybackError,
)
from .hls import parse_master_playlist

STREAMLINE_BASE = 'https://streamline.web.gc.pdcservices.co.uk/v2'
VIDEOS_CMS_BASE = 'https://videos.cms.web.gc.pdcservices.co.uk/v2'
PARTICIPANTS_BASE = 'https://participants.darts.web.gc.pdcservices.co.uk/v2'
IMAGES_BASE = 'https://images.gc.pdcservices.co.uk'
MUX_STREAM_BASE = 'https://stream.mux.com'
MUX_IMAGE_BASE = 'https://image.mux.com'

SORT_ORDER = ['newest', 'oldest', 'longest', 'shortest', 'title_asc', 'title_desc']
SORT_OPTIONS = {
    'newest': 'publicationData.startAt:desc',
    'oldest': 'publicationData.startAt:asc',
    'longest': 'assetData.duration:desc',
    'shortest': 'assetData.duration:asc',
    'title_asc': 'title.keyword:asc',
    'title_desc': 'title.keyword:desc',
}
ACCESS_FILTER_ORDER = ['account', 'all', 'free', 'freemium', 'pdctv']

_LUCENE_SPECIAL_RE = re.compile(r'([\+\-\&\|\!\(\)\{\}\[\]\^\"\~\*\?\:\\/])')
_SEARCH_WORD_RE = re.compile(r"[\w']+", re.UNICODE)
_TAG_PREFIXES = ('tag_searchTags_', 'tag_players_', 'tag_tournament_type_')


def escape_lucene_phrase(term):
    """Sanitize user search phrase for safe inclusion inside Lucene double-quoted clause."""
    cleaned = to_text(term or '').strip()
    cleaned = cleaned.replace('\\', ' ').replace('"', ' ')
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def build_search_clause(search_term):
    """Lucene clause for user search: the exact phrase, or all words (or their parts) in any order."""
    phrase = escape_lucene_phrase(search_term)
    # Split like the search index does, so user punctuation never reaches the query syntax
    words = [w.strip("'") for w in _SEARCH_WORD_RE.findall(phrase.replace('\u2019', "'"))]
    words = [w for w in words if w]
    if not words:
        return ''

    word_clauses = []
    for word in words:
        # The index does not fold diacritics and most titles are written without them
        folded = ''.join(c for c in unicodedata.normalize('NFKD', word) if not unicodedata.combining(c))
        variants = []
        for w in ([word] if folded == word else [word, folded]):
            # "?" matches both apostrophe types; 1-2 letters inside words would match nearly everything
            pattern = ('*%s*' if len(w) > 2 else '%s*') % w.replace("'", '?')
            variants.append('title:%s' % pattern)
            for field, prefix in (('tagData.players', 'tag_players_'), ('tagData.searchTags', 'tag_searchtags_')):
                # Parts of the internal tag prefix and numeric player ids would match unrelated videos
                if w.lower() not in prefix and not (w.isdigit() and field == 'tagData.players'):
                    variants.append('%s:%s' % (field, pattern))
        word_clauses.append('(%s)' % ' OR '.join(variants))

    exact = ' OR '.join('%s:"%s"' % (f, phrase) for f in ('title', 'tagData.players', 'tagData.searchTags'))
    return '(%s OR (%s))' % (exact, ' AND '.join(word_clauses))


def build_image_url(image_key, size='600x400'):
    if not image_key:
        return ''
    key = to_text(image_key).lstrip('/')
    if key.startswith('http://') or key.startswith('https://'):
        return key
    return '%s/fit-in/%s/%s' % (IMAGES_BASE, size, key)


def build_search_query(
    category=None,
    year=None,
    year_max=None,
    player_id=None,
    min_duration=None,
    search_term=None,
    access_filter=None,
    hide_paid_mode='auto',
    account_tier='guest',
):
    """Construct verified Lucene query string for Streamline /v2/search."""
    clauses = []
    if category:
        clauses.append('(tagData.categories:"%s")' % escape_lucene_phrase(category))
    if year is not None:
        clauses.append('publicationData.startAt:[%04d-01-01 TO %04d-12-31]' % (int(year), int(year)))
    elif year_max is not None:
        clauses.append('publicationData.startAt:[* TO %04d-12-31]' % int(year_max))
    if player_id:
        pid = to_text(player_id).strip()
        if not pid.startswith('tag_players_'):
            pid = 'tag_players_%s' % pid
        clauses.append('(tagData.players:"%s")' % escape_lucene_phrase(pid))
    if min_duration is not None:
        clauses.append('assetData.duration:>=%d' % int(min_duration))
    if search_term:
        search_clause = build_search_clause(search_term)
        if search_clause:
            clauses.append(search_clause)

    # Apply entitlement access filter (new access_filter takes precedence over legacy hide_paid_mode)
    if access_filter is not None:
        af = to_text(access_filter).strip().lower()
        if af in ('free', 'free_only'):
            clauses.append('(accessData.entitlements:"free")')
        elif af == 'freemium':
            clauses.append('(accessData.entitlements:"freemium")')
        elif af in ('pdctv', 'paid'):
            clauses.append('(accessData.entitlements:"pdctv")')
        elif af == 'account':
            # Only what the current account can play: guest -> Free, unpaid -> Free+Freemium, paid -> all
            if account_tier == 'guest':
                clauses.append('(accessData.entitlements:"free")')
            elif account_tier != 'paid':
                clauses.append('(accessData.entitlements:"free" OR accessData.entitlements:"freemium")')
        # af == 'all' -> no entitlement restriction
    else:
        if hide_paid_mode == 'always' or (hide_paid_mode == 'auto' and account_tier != 'paid'):
            clauses.append('(accessData.entitlements:"free" OR accessData.entitlements:"freemium")')

    if year is None and year_max is None:
        clauses.append('(_exists_:publicationData.startAt)')

    return ' AND '.join(clauses)


def _clean_tag(tag):
    t = to_text(tag or '').strip()
    for prefix in _TAG_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):]
            break
    return t.replace('_', ' ').strip()


def _is_country_allowed(access_data, country_code='CZ'):
    if not isinstance(access_data, dict):
        return True
    specific = access_data.get('allowedCountriesSpecific') or []
    profile = access_data.get('allowedCountriesProfile') or []
    cp = access_data.get('countryProfile')
    cp_countries = cp.get('countries') if isinstance(cp, dict) else []
    # Empty allow-lists mean worldwide (no restriction)
    if not specific and not profile and not cp_countries:
        return True
    combined = set([to_text(c).upper() for c in (list(specific) + list(profile) + list(cp_countries or []))])
    code = to_text(country_code).upper()
    if code == 'OTHER':
        return len(combined) > 50
    return code in combined


def _extract_entitlement_tier(entitlements):
    ents = [to_text(e).lower() for e in (entitlements or [])]
    if not ents or 'free' in ents:
        return 'free'
    if 'freemium' in ents:
        return 'freemium'
    return 'paid'


def normalize_video_item(item):
    """Normalize JSON:API item from either /v2/videos or /v2/search (attributes._source)."""
    raw_attrs = item.get('attributes') or {}
    attrs = raw_attrs.get('_source') if isinstance(raw_attrs.get('_source'), dict) else raw_attrs
    vid_id = to_text(item.get('id') or raw_attrs.get('_id') or '')
    title = to_text(attrs.get('title') or '').strip()
    description = strip_html(attrs.get('description') or '')

    asset_data = attrs.get('assetData') or {}
    playback_ids = asset_data.get('playbackIds') or []
    playback_id = ''
    if playback_ids and isinstance(playback_ids[0], dict):
        playback_id = to_text(playback_ids[0].get('id') or '')
    raw_duration = asset_data.get('duration')
    try:
        duration = int(round(float(raw_duration))) if raw_duration is not None else 0
    except Exception:
        duration = 0

    pub_data = attrs.get('publicationData') or {}
    start_at = to_text(pub_data.get('startAt') or pub_data.get('createdAt') or '')
    start_ts = parse_iso_utc_ts(start_at)
    aired = start_at[:10] if len(start_at) >= 10 else ''
    year = 0
    if len(aired) >= 4 and aired[:4].isdigit():
        year = int(aired[:4])

    image_data = attrs.get('imageData') or {}
    img_key = ''
    if isinstance(image_data, dict):
        landscape = image_data.get('landscape') or {}
        img_key = to_text(landscape.get('imageKey') or image_data.get('posterImageKey') or '')
    elif isinstance(image_data, list) and image_data and isinstance(image_data[0], dict):
        landscape = image_data[0].get('landscape') or {}
        img_key = to_text(landscape.get('imageKey') or '')

    thumb = build_image_url(img_key, '600x400')
    fanart = build_image_url(img_key, '1280x720')
    if not thumb and playback_id and attrs.get('thumbnailToken'):
        thumb = '%s/%s/thumbnail.jpg?token=%s' % (
            MUX_IMAGE_BASE, playback_id, url_quote(attrs.get('thumbnailToken'), safe='')
        )
        fanart = thumb

    access_data = attrs.get('accessData') or {}
    entitlements = [to_text(e) for e in (access_data.get('entitlements') or [])]
    tier = _extract_entitlement_tier(entitlements)

    tag_data = attrs.get('tagData') or {}
    categories = [to_text(c) for c in (tag_data.get('categories') or [])]
    tags = [_clean_tag(t) for t in (tag_data.get('searchTags') or []) if _clean_tag(t)]

    return {
        'id': vid_id,
        'title': title,
        'description': description,
        'duration': duration,
        'playback_id': playback_id,
        'media_type': to_text(attrs.get('mediaType') or 'video'),
        'start_at': start_at,
        'start_ts': start_ts,
        'aired': aired,
        'year': year,
        'thumb': thumb,
        'fanart': fanart,
        'entitlements': entitlements,
        'tier': tier,
        'categories': categories,
        'tags': tags,
    }


class PdcClient(object):
    """Stateless/session-aware client for PDC.tv Streamline, CMS, Participants and Cognito."""

    def __init__(self, http_fn=None, cognito_client=None, timeout=20, time_fn=None, country_code='CZ'):
        self.http_fn = http_fn or default_http_request
        self.timeout = timeout
        self._time = time_fn or time.time
        self.country_code = country_code
        self.cognito = cognito_client or CognitoSrpClient(http_fn=self.http_fn, timeout=timeout, time_fn=self._time)
        self._session = {}

    def load_session(self, session_dict):
        if isinstance(session_dict, dict):
            self._session = dict(session_dict)
        else:
            self._session = {}

    def export_session(self):
        return dict(self._session)

    def clear_session(self):
        self._session = {}

    def _get_json(self, url, headers=None, retries=1):
        hdrs = {'Accept': 'application/json'}
        if headers:
            hdrs.update(headers)
        last_status = 0
        last_body = ''
        for attempt in range(int(retries) + 1):
            try:
                status, body_text = self.http_fn('GET', url, headers=hdrs, body=None, timeout=self.timeout)
            except Exception as exc:
                if attempt < retries:
                    continue
                raise PdcApiError('Network error: %s' % to_text(exc), code='network_error')
            last_status, last_body = status, body_text
            if status in (502, 503, 504) and attempt < retries:
                continue
            break
        try:
            data = json.loads(last_body) if last_body else {}
        except Exception:
            data = {'raw': last_body}
        return last_status, data

    def _post_json(self, url, payload, headers=None):
        hdrs = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        if headers:
            hdrs.update(headers)
        try:
            status, body_text = self.http_fn(
                'POST', url, headers=hdrs, body=json.dumps(payload), timeout=self.timeout
            )
        except Exception as exc:
            raise PdcApiError('Network error: %s' % to_text(exc), code='network_error')
        try:
            data = json.loads(body_text) if body_text else {}
        except Exception:
            data = {'raw': body_text}
        return status, data

    def ensure_logged_in(self, email, password, force_login=False):
        """Ensure valid Cognito session for email/password. Returns updated session dict."""
        email = to_text(email or '').strip()
        password = to_text(password or '')
        if not email or not password:
            self._session = {}
            return {}

        target_hash = hash_email(email)
        sess = self._session
        if (
            not force_login
            and sess.get('email_hash') == target_hash
            and sess.get('id_token')
            and is_token_valid(sess.get('id_token_exp'), now_ts=self._time(), leeway=300)
        ):
            return dict(sess)

        # Try refresh token first if same account
        if (
            not force_login
            and sess.get('email_hash') == target_hash
            and sess.get('refresh_token')
        ):
            try:
                refreshed = self.cognito.refresh_tokens(sess['refresh_token'], fallback_email=email)
                self._session.update(refreshed)
                self._session['email_hash'] = target_hash
                return dict(self._session)
            except PdcAuthError:
                pass

        # Full SRP-6a login
        tokens = self.cognito.login_srp(email, password)
        self._session = dict(tokens)
        self._session['email_hash'] = target_hash
        self._session.pop('entitlements', None)
        self._session.pop('entitlements_checked_at', None)
        return dict(self._session)

    def has_session_for(self, email):
        """True when a stored session (with refresh token) belongs to this email."""
        email = to_text(email or '').strip()
        sess = self._session
        return bool(
            email
            and sess.get('email_hash') == hash_email(email)
            and (sess.get('refresh_token') or sess.get('id_token'))
        )

    def restore_session(self, email):
        """Keep a stored session alive without a password (valid ID token or refresh token).

        Raises PdcAuthError(code='SESSION_EXPIRED') when the user has to sign in again.
        """
        email = to_text(email or '').strip()
        if not self.has_session_for(email):
            raise PdcAuthError('Not signed in', code='SESSION_EXPIRED')
        sess = self._session
        if sess.get('id_token') and is_token_valid(sess.get('id_token_exp'), now_ts=self._time(), leeway=300):
            return dict(sess)
        if not sess.get('refresh_token'):
            raise PdcAuthError('Session expired, please sign in again', code='SESSION_EXPIRED')
        try:
            refreshed = self.cognito.refresh_tokens(sess['refresh_token'], fallback_email=email)
        except PdcAuthError as exc:
            raise PdcAuthError(
                'Session expired, please sign in again (%s)' % exc.message, code='SESSION_EXPIRED'
            )
        self._session.update(refreshed)
        self._session['email_hash'] = hash_email(email)
        return dict(self._session)

    def check_entitlements(self, force=False, cache_ttl=3600):
        """Query /v2/users/entitlements/{sub}. 404 => [] (free account)."""
        sub = self._session.get('sub')
        id_token = self._session.get('id_token')
        if not sub or not id_token:
            return []
        checked_at = self._session.get('entitlements_checked_at') or 0
        if not force and 'entitlements' in self._session and (self._time() - checked_at) < cache_ttl:
            return list(self._session['entitlements'])

        url = '%s/users/entitlements/%s' % (STREAMLINE_BASE, url_quote(sub, safe=''))
        status, data = self._get_json(url, headers={'Authorization': id_token})
        if status == 404:
            ents = []
        elif status == 200 and isinstance(data, dict):
            attrs = (data.get('data') or {}).get('attributes') or {}
            raw_ents = attrs.get('entitlements') or []
            ents = [to_text(e) for e in raw_ents if e]
        else:
            raise PdcApiError('Failed to check entitlements (HTTP %d)' % status, status=status)

        self._session['entitlements'] = ents
        self._session['entitlements_checked_at'] = int(self._time())
        return list(ents)

    def has_paid_subscription(self):
        ents = [to_text(e).lower() for e in (self._session.get('entitlements') or [])]
        return any(e not in ('', 'free', 'freemium') for e in ents)

    def account_tier(self):
        if not self._session.get('sub'):
            return 'guest'
        if self.has_paid_subscription():
            return 'paid'
        return 'free'

    def get_categories(self):
        status, data = self._get_json('%s/categories' % VIDEOS_CMS_BASE)
        if status != 200 or not isinstance(data, dict):
            raise PdcApiError('Failed to load categories (HTTP %d)' % status, status=status)
        results = []
        for item in (data.get('data') or []):
            attrs = item.get('attributes') or {}
            link = to_text(attrs.get('link') or '')
            qs = parse_qs(url_parse(link).query)
            slug = to_text((qs.get('category') or [''])[0]).strip()
            if not slug:
                continue
            images = attrs.get('images') or {}
            portrait_key = (images.get('portrait') or {}).get('imageKey')
            bg_key = (images.get('background') or {}).get('imageKey')
            results.append({
                'id': to_text(item.get('id') or ''),
                'name': to_text(attrs.get('name') or slug).strip(),
                'slug': slug,
                'order': int(attrs.get('orderPosition') or 99),
                'thumb': build_image_url(bg_key or portrait_key, '600x400'),
                'fanart': build_image_url(bg_key or portrait_key, '1280x720'),
            })
        results.sort(key=lambda c: c['order'])
        return results

    def get_players(self, page_size=64):
        url = '%s/?page.size=%d&sort=ranking' % (PARTICIPANTS_BASE, int(page_size))
        status, data = self._get_json(url)
        if status != 200 or not isinstance(data, dict):
            raise PdcApiError('Failed to load players (HTTP %d)' % status, status=status)
        players = []
        for item in (data.get('data') or []):
            attrs = item.get('attributes') or {}
            first = to_text(attrs.get('firstName') or '').strip()
            last = to_text(attrs.get('lastName') or '').strip()
            full_name = ('%s %s' % (first, last)).strip()
            if not full_name:
                continue
            media = attrs.get('media') or {}
            img_key = media.get('image') if isinstance(media, dict) else ''
            pid = to_text(item.get('id') or '')
            ranking = attrs.get('ranking')
            players.append({
                'id': pid,
                'tag': 'tag_players_%s' % pid,
                'ranking': int(ranking) if ranking is not None else 9999,
                'name': full_name,
                'nickname': to_text(attrs.get('nickname') or '').strip(),
                'country': to_text(attrs.get('countryCode') or '').strip(),
                'thumb': build_image_url(img_key, '400x400'),
            })
        players.sort(key=lambda p: p['ranking'])
        return players

    def search_videos(self, query, sort_key='newest', page=1, page_size=50):
        sort_param = SORT_OPTIONS.get(sort_key, SORT_OPTIONS['newest'])
        url = '%s/search?page.number=%d&page.size=%d&q=%s&sort=%s' % (
            STREAMLINE_BASE,
            int(page),
            int(page_size),
            url_quote(query, safe=''),
            url_quote(sort_param, safe=':'),
        )
        status, data = self._get_json(url)
        if status != 200 or not isinstance(data, dict):
            raise PdcApiError('Search request failed (HTTP %d)' % status, status=status)
        meta = data.get('meta') or {}
        items = [normalize_video_item(row) for row in (data.get('data') or [])]
        return {
            'items': items,
            'total_count': int(meta.get('totalCount') or len(items)),
            'total_pages': int(meta.get('totalPages') or 1),
            'page': int(page),
            'page_size': int(page_size),
            'sort_key': sort_key,
        }

    def get_streams(self, page_size=50):
        url = '%s/streams?page.size=%d' % (STREAMLINE_BASE, int(page_size))
        status, data = self._get_json(url)
        if status != 200 or not isinstance(data, dict):
            raise PdcApiError('Failed to load live streams (HTTP %d)' % status, status=status)
        streams = []
        for item in (data.get('data') or []):
            attrs = item.get('attributes') or {}
            asset_data = attrs.get('assetData') or {}
            image_data = attrs.get('imageData') or {}
            access_data = attrs.get('accessData') or {}
            playback_ids = asset_data.get('playbackIds') or []
            playback_id = to_text(asset_data.get('activeAssetPlaybackId') or '')
            if not playback_id and playback_ids and isinstance(playback_ids[0], dict):
                playback_id = to_text(playback_ids[0].get('id') or '')
            status_val = to_text(asset_data.get('status') or 'idle').lower()
            connected = bool(asset_data.get('connected'))
            is_live = status_val == 'active' or bool(asset_data.get('activeAssetPlaybackId'))
            img_key = ''
            if isinstance(image_data, dict):
                img_key = to_text(
                    image_data.get('posterImageKey') or image_data.get('offlineImageKey') or ''
                )
            entitlements = [to_text(e) for e in (access_data.get('entitlements') or [])]
            streams.append({
                'id': to_text(item.get('id') or ''),
                'title': to_text(attrs.get('title') or '').strip(),
                'media_type': to_text(attrs.get('mediaType') or 'live-stream'),
                'status': status_val,
                'connected': connected,
                'is_live': is_live,
                'playback_id': playback_id,
                'entitlements': entitlements,
                'tier': _extract_entitlement_tier(entitlements),
                'is_country_allowed': _is_country_allowed(access_data, self.country_code),
                'thumb': build_image_url(img_key, '600x400'),
                'fanart': build_image_url(img_key, '1280x720'),
            })
        streams.sort(key=lambda s: (not s['is_live'], not s['connected'], s['title'].lower()))
        return streams

    def get_scheduler(self, page_size=50, streams=None):
        url = '%s/scheduler?page.size=%d&sort=-startAt' % (STREAMLINE_BASE, int(page_size))
        status, data = self._get_json(url)
        if status != 200 or not isinstance(data, dict):
            raise PdcApiError('Failed to load schedule (HTTP %d)' % status, status=status)
        streams_by_id = {}
        for st in (streams or []):
            if isinstance(st, dict) and st.get('id'):
                streams_by_id[to_text(st['id'])] = st
        now_ts = int(self._time())
        entries = []
        for item in (data.get('data') or []):
            attrs = item.get('attributes') or {}
            start_at = to_text(attrs.get('startAt') or '')
            finish_at = to_text(attrs.get('finishAt') or '')
            start_ts = parse_iso_utc_ts(start_at)
            finish_ts = parse_iso_utc_ts(finish_at)
            is_now = bool(start_ts and finish_ts and start_ts <= now_ts <= finish_ts)
            is_upcoming = bool(start_ts and start_ts > now_ts)
            img_data = attrs.get('imageData')
            img_key = ''
            if isinstance(img_data, list) and img_data and isinstance(img_data[0], dict):
                img_key = to_text((img_data[0].get('landscape') or {}).get('imageKey') or '')
            elif isinstance(img_data, dict):
                img_key = to_text((img_data.get('landscape') or {}).get('imageKey') or '')
            access_data = attrs.get('accessData') or {}
            sl_data = attrs.get('streamlineData') or {}
            assets = sl_data.get('assetData') or []
            direct_ents = [to_text(e) for e in (access_data.get('entitlements') or [])]
            entitlements = list(direct_ents)
            linked_found = False
            if not entitlements:
                seen_ents = set()
                for asset in assets:
                    if not isinstance(asset, dict):
                        continue
                    aid = to_text(asset.get('assetID') or '')
                    st = streams_by_id.get(aid)
                    if st is not None:
                        linked_found = True
                        for ent in (st.get('entitlements') or []):
                            ent_txt = to_text(ent)
                            if ent_txt and ent_txt not in seen_ents:
                                seen_ents.add(ent_txt)
                                entitlements.append(ent_txt)
            tier = _extract_entitlement_tier(entitlements) if (direct_ents or linked_found) else ''
            entries.append({
                'id': to_text(item.get('id') or ''),
                'title': to_text(attrs.get('title') or '').strip(),
                'description': strip_html(attrs.get('description') or ''),
                'start_at': start_at,
                'finish_at': finish_at,
                'start_ts': start_ts,
                'finish_ts': finish_ts,
                'start_local': format_local_datetime(start_ts),
                'finish_local': format_local_time(finish_ts),
                'is_now': is_now,
                'is_upcoming': is_upcoming,
                'entitlements': entitlements,
                'tier': tier,
                'is_country_allowed': _is_country_allowed(access_data, self.country_code),
                'thumb': build_image_url(img_key, '600x400'),
                'fanart': build_image_url(img_key, '1280x720'),
                'assets': assets,
            })
        # Sort: live now first, then upcoming ascending, then recent past descending
        def _sort_key(e):
            if e['is_now']:
                return (0, e['start_ts'] or 0)
            if e['is_upcoming']:
                return (1, e['start_ts'] or 0)
            return (2, -(e['start_ts'] or 0))

        entries.sort(key=_sort_key)
        return entries

    def resolve_playback(
        self,
        video_id,
        playback_id='',
        media_type='video',
        dvr_mode=False,
        email=None,
        password=None,
    ):
        """Request a fresh Mux playback JWT via POST /v2/session/check (never cached)."""
        if email and password:
            self.ensure_logged_in(email, password)

        attrs = {
            'videoID': to_text(video_id),
            'mediaType': to_text(media_type or 'video'),
            'dvrMode': bool(dvr_mode),
            'userID': to_text(self._session.get('sub') or ''),
            'userEmail': to_text(self._session.get('email') or ''),
        }
        payload = {'data': {'attributes': attrs}}
        headers = {}
        if self._session.get('id_token'):
            headers['Authorization'] = self._session['id_token']

        status, data = self._post_json('%s/session/check' % STREAMLINE_BASE, payload, headers=headers)
        if status != 200 or not isinstance(data, dict):
            err_code = None
            err_detail = 'Playback denied (HTTP %d)' % status
            if isinstance(data, dict):
                errors = data.get('errors') or []
                if errors and isinstance(errors[0], dict):
                    err_code = to_text(errors[0].get('code') or '')
                    err_detail = to_text(errors[0].get('detail') or errors[0].get('title') or err_detail)
            reason_key = PLAYBACK_ERROR_CODES.get(err_code, 'unavailable')
            raise PdcPlaybackError(err_detail, code=err_code, status=status, reason_key=reason_key)

        res_attrs = (data.get('data') or {}).get('attributes') or {}
        token = to_text(res_attrs.get('token') or '')
        resolved_pid = to_text(playback_id or res_attrs.get('playbackId') or res_attrs.get('playbackID') or '')
        if not token or not resolved_pid:
            raise PdcPlaybackError('Missing Mux playback token or playbackId', code='MISSING_TOKEN', status=status)

        master_url = '%s/%s.m3u8?token=%s' % (MUX_STREAM_BASE, resolved_pid, url_quote(token, safe=''))
        return {
            'video_id': to_text(video_id),
            'playback_id': resolved_pid,
            'token': token,
            'master_url': master_url,
            'media_type': to_text(media_type or 'video'),
            'is_live': media_type == 'live-stream',
        }

    def fetch_hls_info(self, master_url):
        """Fetch and parse Mux master .m3u8 playlist into variants and subtitle tracks."""
        try:
            status, body_text = self.http_fn(
                'GET',
                master_url,
                headers={'Accept': 'application/vnd.apple.mpegurl, */*'},
                body=None,
                timeout=self.timeout,
            )
        except Exception as exc:
            raise PdcApiError('Failed to fetch HLS playlist: %s' % to_text(exc), code='network_error')
        if status != 200:
            raise PdcApiError('HLS playlist returned HTTP %d' % status, status=status)
        return parse_master_playlist(body_text, base_url=master_url)
