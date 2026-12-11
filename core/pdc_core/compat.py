# -*- coding: utf-8 -*-
"""Python 2.7 + Python 3 compatibility helpers and stdlib HTTP transport."""
from __future__ import absolute_import, division, unicode_literals

import binascii
import calendar
import re
import sys
import time

PY2 = sys.version_info[0] == 2

if PY2:
    text_type = unicode  # noqa: F821
    binary_type = str
    integer_types = (int, long)  # noqa: F821
    import urllib2 as _urllib_request
    import urllib as _urllib_quote_mod
    import urlparse as _urllib_parse
    from HTMLParser import HTMLParser as _HTMLParser
else:
    text_type = str
    binary_type = bytes
    integer_types = (int,)
    import urllib.request as _urllib_request
    import urllib.error as _urllib_error
    import urllib.parse as _urllib_parse
    _urllib_quote_mod = _urllib_parse
    import html as _html_mod

# Identify honestly as an unofficial Kodi client (no browser impersonation).
DEFAULT_UA = 'Kodi-PDCtv-addon/0.2.3 (unofficial; +https://github.com/IDzOR/plugin.video.tv.pdc)'

_ISO_RE = re.compile(
    r'^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?$'
)
_HTML_TAG_RE = re.compile(r'<[^>]+>')
_WHITESPACE_RE = re.compile(r'[ \t\r\f\v]+')


def to_text(value, encoding='utf-8'):
    if value is None:
        return ''
    if isinstance(value, text_type):
        return value
    if isinstance(value, binary_type):
        return value.decode(encoding, 'replace')
    return text_type(value)


def to_bytes(value, encoding='utf-8'):
    if value is None:
        return b''
    if isinstance(value, binary_type):
        return value
    if isinstance(value, text_type):
        return value.encode(encoding)
    return text_type(value).encode(encoding)


def unhex(hex_str):
    return binascii.unhexlify(to_bytes(hex_str, 'ascii'))


def hex_bytes(raw_bytes):
    return to_text(binascii.hexlify(raw_bytes), 'ascii')


def url_quote(value, safe='/'):
    if PY2:
        return to_text(_urllib_quote_mod.quote(to_bytes(value), safe=to_bytes(safe, 'ascii')), 'ascii')
    return _urllib_parse.quote(to_text(value), safe=safe)


def url_parse(url):
    return _urllib_parse.urlparse(to_text(url))


def url_join(base, url):
    return _urllib_parse.urljoin(to_text(base), to_text(url))


def parse_qs(query):
    return _urllib_parse.parse_qs(to_text(query))


def unescape_html(text):
    if not text:
        return ''
    text = to_text(text)
    if PY2:
        return _HTMLParser().unescape(text)
    return _html_mod.unescape(text)


def strip_html(text):
    if not text:
        return ''
    cleaned = _HTML_TAG_RE.sub(' ', to_text(text))
    cleaned = unescape_html(cleaned)
    lines = [_WHITESPACE_RE.sub(' ', line).strip() for line in cleaned.splitlines()]
    return '\n'.join([line for line in lines if line])


def parse_iso_utc_ts(iso_str):
    """Parse ISO-8601 timestamp string into UTC epoch seconds (int), or None."""
    if not iso_str:
        return None
    match = _ISO_RE.match(to_text(iso_str).strip())
    if not match:
        return None
    year = int(match.group(1))
    month = int(match.group(2))
    day = int(match.group(3))
    hour = int(match.group(4) or 0)
    minute = int(match.group(5) or 0)
    second = int(match.group(6) or 0)
    tz = match.group(7) or 'Z'
    ts = calendar.timegm((year, month, day, hour, minute, second, 0, 0, 0))
    if tz and tz != 'Z':
        sign = 1 if tz[0] == '+' else -1
        tz_clean = tz[1:].replace(':', '')
        if len(tz_clean) == 4:
            offset_sec = (int(tz_clean[:2]) * 3600 + int(tz_clean[2:]) * 60) * sign
            ts -= offset_sec
    return int(ts)


def format_local_datetime(ts):
    """Format UTC epoch seconds to local DD.MM.YYYY HH:MM."""
    if ts is None:
        return ''
    lt = time.localtime(ts)
    return '%02d.%02d.%04d %02d:%02d' % (lt.tm_mday, lt.tm_mon, lt.tm_year, lt.tm_hour, lt.tm_min)


def format_local_time(ts):
    """Format UTC epoch seconds to local HH:MM."""
    if ts is None:
        return ''
    lt = time.localtime(ts)
    return '%02d:%02d' % (lt.tm_hour, lt.tm_min)


class _MethodRequest(_urllib_request.Request):
    """urllib Request subclass that supports custom HTTP methods on Py 2.7 and Py 3."""

    def __init__(self, url, data=None, headers=None, method='GET'):
        _urllib_request.Request.__init__(self, url, data=data, headers=headers or {})
        self._pdc_method = method

    def get_method(self):
        return self._pdc_method


def default_http_request(method, url, headers=None, body=None, timeout=20):
    """Perform HTTP request using Python stdlib. Returns (status_code, text_body)."""
    hdrs = {'User-Agent': DEFAULT_UA}
    if headers:
        for key, val in headers.items():
            hdrs[str(key)] = str(val)
    data = to_bytes(body) if body is not None else None
    req = _MethodRequest(str(url) if PY2 else to_text(url), data=data, headers=hdrs, method=str(method))
    http_err_cls = _urllib_request.HTTPError if PY2 else _urllib_error.HTTPError
    url_err_cls = _urllib_request.URLError if PY2 else _urllib_error.URLError
    resp = None
    try:
        resp = _urllib_request.urlopen(req, timeout=timeout)
        status = getattr(resp, 'status', None)
        if status is None:
            status = resp.getcode()
        raw = resp.read()
        return int(status), to_text(raw)
    except http_err_cls as exc:
        try:
            raw = exc.read()
        except Exception:
            raw = b''
        return int(exc.code), to_text(raw)
    except url_err_cls as exc:
        raise IOError('Network error: %s' % to_text(getattr(exc, 'reason', exc)))
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass
