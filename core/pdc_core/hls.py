# -*- coding: utf-8 -*-
"""Mux HLS master playlist (.m3u8) parser (Py 2.7 + Py 3)."""
from __future__ import absolute_import, division, unicode_literals

import re

from .compat import to_text, url_join

_ATTR_RE = re.compile(r'([A-Z0-9-]+)=(?:"([^"]*)"|([^,]*))')


def _parse_attrs(attr_str):
    result = {}
    for match in _ATTR_RE.finditer(to_text(attr_str)):
        key = match.group(1)
        val = match.group(2) if match.group(2) is not None else match.group(3)
        result[key] = val.strip()
    return result


def parse_master_playlist(playlist_text, base_url=''):
    """Parse HLS master playlist into sorted variants and subtitle tracks."""
    lines = [line.strip() for line in to_text(playlist_text).splitlines() if line.strip()]
    variants = []
    subtitles = []
    pending_stream = None

    for line in lines:
        if line.startswith('#EXT-X-MEDIA:'):
            attrs = _parse_attrs(line[len('#EXT-X-MEDIA:'):])
            if attrs.get('TYPE') == 'SUBTITLES':
                uri = attrs.get('URI', '')
                if uri and base_url:
                    uri = url_join(base_url, uri)
                subtitles.append({
                    'group_id': attrs.get('GROUP-ID', ''),
                    'language': attrs.get('LANGUAGE', ''),
                    'name': attrs.get('NAME', attrs.get('LANGUAGE', 'Subtitles')),
                    'uri': uri,
                    'default': attrs.get('DEFAULT', 'NO').upper() == 'YES',
                })
            continue

        if line.startswith('#EXT-X-STREAM-INF:'):
            pending_stream = _parse_attrs(line[len('#EXT-X-STREAM-INF:'):])
            continue

        if line.startswith('#'):
            continue

        if pending_stream is not None:
            res = pending_stream.get('RESOLUTION', '')
            width = 0
            height = 0
            if 'x' in res:
                parts = res.lower().split('x', 1)
                try:
                    width = int(parts[0])
                    height = int(parts[1])
                except Exception:
                    width, height = 0, 0
            try:
                bandwidth = int(pending_stream.get('BANDWIDTH', '0'))
            except Exception:
                bandwidth = 0
            try:
                frame_rate = float(pending_stream.get('FRAME-RATE', '0'))
            except Exception:
                frame_rate = 0.0
            uri = url_join(base_url, line) if base_url else line
            label = _format_variant_label(height, bandwidth, frame_rate)
            variants.append({
                'url': uri,
                'width': width,
                'height': height,
                'bandwidth': bandwidth,
                'frame_rate': frame_rate,
                'codecs': pending_stream.get('CODECS', ''),
                'subtitles_group': pending_stream.get('SUBTITLES', ''),
                'label': label,
            })
            pending_stream = None

    variants.sort(key=lambda v: (v['height'], v['bandwidth']), reverse=True)
    return {
        'master_url': to_text(base_url),
        'variants': variants,
        'subtitles': subtitles,
    }


def _format_variant_label(height, bandwidth, frame_rate):
    parts = []
    if height:
        if frame_rate and frame_rate >= 45.0:
            parts.append('%dp%d' % (height, int(round(frame_rate))))
        else:
            parts.append('%dp' % height)
    if bandwidth:
        mbps = bandwidth / 1000000.0
        if mbps >= 1.0:
            parts.append('%.1f Mbps' % mbps)
        else:
            parts.append('%d kbps' % int(round(bandwidth / 1000.0)))
    if len(parts) > 1 and parts[0]:
        return '%s (%s)' % (parts[0], ', '.join(parts[1:]))
    return parts[0] if parts else 'HLS'


def select_variant(variants, max_height=None):
    """Pick highest-quality variant (or highest <= max_height if specified)."""
    if not variants:
        return None
    ordered = sorted(variants, key=lambda v: (v.get('height', 0), v.get('bandwidth', 0)), reverse=True)
    if max_height is None:
        return ordered[0]
    max_h = int(max_height)
    candidates = [v for v in ordered if v.get('height', 0) and v['height'] <= max_h]
    if candidates:
        return candidates[0]
    return ordered[-1]


def rewrite_master_playlist(playlist_text, base_url='', drop_subtitles=True, only_height=None):
    """Return a master playlist with absolute URIs, optionally without subtitle
    renditions and/or reduced to the single variant of the given height.

    Used to work around InputStream Adaptive builds that stall on the original manifest.
    """
    out = []
    pending = None
    variants = []
    for raw in to_text(playlist_text).splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('#EXT-X-MEDIA:'):
            attrs = _parse_attrs(line[len('#EXT-X-MEDIA:'):])
            if drop_subtitles and attrs.get('TYPE') == 'SUBTITLES':
                continue
            uri = attrs.get('URI', '')
            if uri and base_url:
                line = line.replace('URI="%s"' % uri, 'URI="%s"' % url_join(base_url, uri))
            out.append(line)
            continue
        if line.startswith('#EXT-X-STREAM-INF:'):
            if drop_subtitles:
                line = re.sub(r',SUBTITLES="[^"]*"', '', line)
            pending = line
            continue
        if line.startswith('#'):
            if pending is None:
                out.append(line)
            continue
        if pending is not None:
            uri = url_join(base_url, line) if base_url else line
            m = re.search(r'RESOLUTION=\d+x(\d+)', pending)
            variants.append((int(m.group(1)) if m else 0, pending, uri))
            pending = None
    if only_height:
        exact = [v for v in variants if v[0] == only_height]
        if exact:
            variants = exact
    for _height, inf, uri in variants:
        out.append(inf)
        out.append(uri)
    return '\n'.join(out) + '\n'
