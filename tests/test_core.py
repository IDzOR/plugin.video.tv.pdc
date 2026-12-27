#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline unit tests for shared core/pdc_core (Py 2.7 + Py 3 compatible)."""

import ast
import base64
import json
import os
import py_compile
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE_PARENT = os.path.join(ROOT, 'core')
CORE_DIR = os.path.join(CORE_PARENT, 'pdc_core')
if CORE_PARENT not in sys.path:
    sys.path.insert(0, CORE_PARENT)

from pdc_core import (  # noqa: E402
    CognitoSrpClient,
    PLAYBACK_ERROR_CODES,
    PdcApiError,
    PdcAuthError,
    PdcClient,
    PdcPlaybackError,
    SORT_OPTIONS,
    SORT_ORDER,
    build_search_query,
    decode_jwt_unverified,
    escape_lucene_phrase,
    hash_email,
    is_token_valid,
    parse_master_playlist,
    select_variant,
)
from pdc_core.client import normalize_video_item  # noqa: E402
from pdc_core.compat import parse_iso_utc_ts, strip_html  # noqa: E402


def make_fake_jwt(payload):
    def _b64(obj):
        raw = json.dumps(obj).encode('utf-8')
        return base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')
    return '%s.%s.sig' % (_b64({'alg': 'RS256', 'typ': 'JWT'}), _b64(payload))


class TestPy27AstCompatibility(unittest.TestCase):
    """Ensure every module in core/pdc_core/ remains strictly Python 2.7 + 3 compatible."""

    def test_py_compile_and_py27_ast(self):
        py_files = []
        for dp, _, fns in os.walk(CORE_DIR):
            for fn in sorted(fns):
                if fn.endswith('.py'):
                    py_files.append(os.path.join(dp, fn))
        self.assertGreaterEqual(len(py_files), 6)

        forbidden_nodes = tuple(
            getattr(ast, name)
            for name in (
                'JoinedStr',
                'FormattedValue',
                'AnnAssign',
                'AsyncFunctionDef',
                'AsyncFor',
                'AsyncWith',
                'Await',
                'NamedExpr',
                'Match',
                'Nonlocal',
                'YieldFrom',
            )
            if hasattr(ast, name)
        )

        for path in py_files:
            py_compile.compile(path, doraise=True)
            with open(path, 'r', encoding='utf-8') as fh:
                src = fh.read()
            tree = ast.parse(src, filename=path)
            self.assertNotIn('bytes.fromhex', src, path)
            self.assertNotIn('int.from_bytes', src, path)
            self.assertNotIn('import secrets', src, path)
            self.assertNotIn('datetime.timezone', src, path)
            for node in ast.walk(tree):
                self.assertNotIsInstance(node, forbidden_nodes, 'Py3-only AST %s in %s' % (type(node).__name__, path))
                if isinstance(node, ast.FunctionDef):
                    self.assertIsNone(node.returns, 'Return annotation in %s:%s' % (path, node.name))
                    for arg in node.args.args + node.args.kwonlyargs:
                        self.assertIsNone(arg.annotation, 'Arg annotation in %s:%s' % (path, node.name))
                    self.assertEqual(node.args.kwonlyargs, [], 'kwonlyargs in %s:%s' % (path, node.name))
                elif isinstance(node, ast.ClassDef):
                    self.assertTrue(len(node.bases) > 0, 'Old-style class in %s:%s' % (path, node.name))
                elif isinstance(node, ast.Raise):
                    self.assertIsNone(node.cause, 'raise from in %s' % path)
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id == 'super':
                        self.assertGreater(len(node.args), 0, '0-arg super() in %s' % path)


class TestCognitoAndSession(unittest.TestCase):
    def test_jwt_decode_and_validity(self):
        from pdc_core.cognito_srp import N_HEX
        self.assertEqual(len(N_HEX), 768)
        tok = make_fake_jwt({'sub': 'u-123', 'email': 'a@b.cz', 'exp': 2000})
        hdr, claims = decode_jwt_unverified(tok)
        self.assertEqual(hdr['alg'], 'RS256')
        self.assertEqual(claims['sub'], 'u-123')
        self.assertTrue(is_token_valid(2000, now_ts=1500, leeway=300))
        self.assertFalse(is_token_valid(2000, now_ts=1800, leeway=300))
        self.assertEqual(hash_email(' User@Test.CZ '), hash_email('user@test.cz'))

    def test_srp_login_and_refresh_flow(self):
        calls = []
        id_tok_1 = make_fake_jwt({'sub': 'sub-1', 'email': 'u@example.com', 'exp': 10000})
        id_tok_2 = make_fake_jwt({'sub': 'sub-1', 'email': 'u@example.com', 'exp': 30000})

        def fake_http(method, url, headers=None, body=None, timeout=20):
            target = (headers or {}).get('X-Amz-Target', '')
            data = json.loads(body)
            calls.append((target, data))
            if target.endswith('.InitiateAuth') and data.get('AuthFlow') == 'USER_SRP_AUTH':
                return 200, json.dumps({
                    'ChallengeName': 'PASSWORD_VERIFIER',
                    'ChallengeParameters': {
                        'USER_ID_FOR_SRP': 'sub-1',
                        'USERNAME': 'sub-1',
                        'SALT': 'a1b2c3d4e5f60708',
                        'SRP_B': '02' * 64,
                        'SECRET_BLOCK': base64.b64encode(b'secret-block-bytes').decode('ascii'),
                    },
                })
            if target.endswith('.RespondToAuthChallenge'):
                self.assertIn('PASSWORD_CLAIM_SIGNATURE', data['ChallengeResponses'])
                self.assertIn('UTC', data['ChallengeResponses']['TIMESTAMP'])
                return 200, json.dumps({
                    'AuthenticationResult': {
                        'IdToken': id_tok_1,
                        'AccessToken': 'acc-1',
                        'RefreshToken': 'ref-1',
                        'ExpiresIn': 21600,
                    }
                })
            if target.endswith('.InitiateAuth') and data.get('AuthFlow') == 'REFRESH_TOKEN_AUTH':
                self.assertEqual(data['AuthParameters']['REFRESH_TOKEN'], 'ref-1')
                return 200, json.dumps({
                    'AuthenticationResult': {
                        'IdToken': id_tok_2,
                        'AccessToken': 'acc-2',
                        'ExpiresIn': 21600,
                    }
                })
            return 400, json.dumps({'__type': 'NotAuthorizedException', 'message': 'Bad credentials'})

        now_box = [1000]
        cog = CognitoSrpClient(
            http_fn=fake_http,
            rand_bytes_fn=lambda n: b'\x07' * n,
            time_fn=lambda: now_box[0],
        )
        client = PdcClient(http_fn=fake_http, cognito_client=cog, time_fn=lambda: now_box[0])

        # 1. Full SRP login
        sess1 = client.ensure_logged_in('u@example.com', 's3cr3t')
        self.assertEqual(sess1['sub'], 'sub-1')
        self.assertEqual(sess1['refresh_token'], 'ref-1')
        self.assertEqual(len(calls), 2)

        # 2. Cached session reused without network calls
        sess_cached = client.ensure_logged_in('u@example.com', 's3cr3t')
        self.assertEqual(sess_cached['id_token'], id_tok_1)
        self.assertEqual(len(calls), 2)

        # 3. Near expiry -> automatic REFRESH_TOKEN_AUTH
        now_box[0] = 9800
        sess2 = client.ensure_logged_in('u@example.com', 's3cr3t')
        self.assertEqual(sess2['id_token'], id_tok_2)
        self.assertEqual(sess2['refresh_token'], 'ref-1')
        self.assertEqual(len(calls), 3)

        # 4. Password-less restore: valid token reused, expired token refreshed, other email rejected
        self.assertTrue(client.has_session_for('U@example.com '))
        self.assertFalse(client.has_session_for('other@example.com'))
        self.assertEqual(client.restore_session('u@example.com')['id_token'], id_tok_2)
        self.assertEqual(len(calls), 3)
        now_box[0] = 29900
        restored = client.restore_session('u@example.com')
        self.assertEqual(restored['refresh_token'], 'ref-1')
        self.assertEqual(len(calls), 4)
        with self.assertRaises(PdcAuthError) as ctx:
            client.restore_session('other@example.com')
        self.assertEqual(ctx.exception.code, 'SESSION_EXPIRED')

        # 5. Refresh token rejected by Cognito -> SESSION_EXPIRED (user must sign in again)
        client._session['refresh_token'] = 'revoked'
        client._session['id_token_exp'] = 0
        with self.assertRaises(PdcAuthError) as ctx:
            client.restore_session('u@example.com')
        self.assertEqual(ctx.exception.code, 'SESSION_EXPIRED')

    def test_srp_bad_credentials_raises(self):
        def fail_http(method, url, headers=None, body=None, timeout=20):
            return 400, json.dumps({
                '__type': 'com.amazonaws.cognito#NotAuthorizedException',
                'message': 'Incorrect username or password.',
            })
        cog = CognitoSrpClient(http_fn=fail_http, rand_bytes_fn=lambda n: b'\x05' * n)
        with self.assertRaises(PdcAuthError) as ctx:
            cog.login_srp('u@example.com', 'wrong')
        self.assertEqual(ctx.exception.code, 'NotAuthorizedException')


class TestQueryBuilderAndParsers(unittest.TestCase):
    def test_escape_lucene_and_queries(self):
        self.assertEqual(escape_lucene_phrase('  Luke "The Nuke" \\ Littler  '), 'Luke The Nuke Littler')
        q_guest = build_search_query(category='highlights', hide_paid_mode='auto', account_tier='guest')
        self.assertIn('tagData.categories:"highlights"', q_guest)
        self.assertIn('accessData.entitlements:"freemium"', q_guest)
        self.assertIn('_exists_:publicationData.startAt', q_guest)

        q_paid = build_search_query(category='full-replays', hide_paid_mode='auto', account_tier='paid')
        self.assertNotIn('freemium', q_paid)

        q_year = build_search_query(year=2025, hide_paid_mode='never', account_tier='free')
        self.assertEqual(q_year, 'publicationData.startAt:[2025-01-01 TO 2025-12-31]')

        q_player = build_search_query(player_id='40676', min_duration=1800, hide_paid_mode='always', account_tier='paid')
        self.assertIn('tagData.players:"tag_players_40676"', q_player)
        self.assertIn('assetData.duration:>=1800', q_player)
        self.assertIn('accessData.entitlements:"free"', q_player)

        # Pure tier access_filter modes (all / free / freemium / pdctv + legacy aliases)
        q_all = build_search_query(access_filter='all', account_tier='guest')
        self.assertNotIn('entitlements', q_all)
        q_free = build_search_query(access_filter='free', account_tier='paid')
        self.assertIn('(accessData.entitlements:"free")', q_free)
        self.assertNotIn('freemium', q_free)
        q_freemium = build_search_query(access_filter='freemium', account_tier='guest')
        self.assertIn('(accessData.entitlements:"freemium")', q_freemium)
        self.assertNotIn('entitlements:"free"', q_freemium)
        q_pdctv = build_search_query(access_filter='pdctv', account_tier='guest')
        self.assertIn('(accessData.entitlements:"pdctv")', q_pdctv)
        self.assertNotIn('freemium', q_pdctv)
        # "By my account": guest -> Free, unpaid -> Free+Freemium, paid -> everything
        q_acc_guest = build_search_query(access_filter='account', account_tier='guest')
        self.assertIn('(accessData.entitlements:"free")', q_acc_guest)
        self.assertNotIn('freemium', q_acc_guest)
        q_acc_free = build_search_query(access_filter='account', account_tier='free')
        self.assertIn('accessData.entitlements:"free" OR accessData.entitlements:"freemium"', q_acc_free)
        self.assertNotIn('pdctv', q_acc_free)
        q_acc_paid = build_search_query(access_filter='account', account_tier='paid')
        self.assertNotIn('entitlements', q_acc_paid)
        q_all = build_search_query(access_filter='all', account_tier='guest')
        self.assertNotIn('entitlements', q_all)
        q_legacy_free = build_search_query(access_filter='free_only', account_tier='guest')
        self.assertIn('(accessData.entitlements:"free")', q_legacy_free)

    def test_search_parts_of_words(self):
        def clause(term):
            return build_search_query(search_term=term, access_filter='all')

        q = clause('Luke Litt')
        self.assertIn('title:"Luke Litt"', q)
        self.assertIn(') AND (title:*Litt*', q)
        # diacritics, both apostrophes, short words
        self.assertIn('title:*P\u00f6lz*', clause('P\u00f6lz'))
        self.assertIn('title:*Polz*', clause('P\u00f6lz'))
        self.assertIn('title:*O?Conn*', clause("O'Conn"))
        self.assertIn('title:*O?Conn*', clause('O\u2019Conn'))
        self.assertIn('title:de*', clause('de'))
        # internal tag prefixes and player ids
        self.assertNotIn('tagData.players:*', clause('Players'))
        self.assertIn('tagData.searchTags:*Players*', clause('Players'))
        self.assertNotIn('tagData.searchTags:*', clause('search'))
        self.assertNotIn('tagData.players:*', clause('180'))
        # Lucene syntax typed by the user stays inside quotes
        parts = clause('nine-dart) OR *:* AND "x" \\ [a TO b]').split(' OR (', 1)[1].split(' AND (_exists_')[0]
        for bad in ('"', '\\', '[', '-', ':*:', '**'):
            self.assertNotIn(bad, parts)
        # nothing searchable -> no search clause
        for empty in ('', '  ', '"', "'", '***', '?!'):
            self.assertNotIn('title:', clause(empty))

    def test_normalize_video_source_and_direct(self):
        search_hit = {
            'id': 'v1',
            'attributes': {
                '_source': {
                    'title': '  Littler v Humphries  ',
                    'description': '<p>Final &amp; highlights</p>',
                    'assetData': {'duration': 1842.6, 'playbackIds': [{'id': 'pb123'}]},
                    'publicationData': {'startAt': '2026-01-03T21:00:00Z'},
                    'imageData': {'landscape': {'imageKey': 'abc.jpg'}},
                    'accessData': {'entitlements': ['freemium']},
                    'tagData': {'categories': ['full-replays'], 'searchTags': ['tag_searchTags_World_Championship']},
                }
            },
        }
        v = normalize_video_item(search_hit)
        self.assertEqual(v['title'], 'Littler v Humphries')
        self.assertEqual(v['description'], 'Final & highlights')
        self.assertEqual(v['duration'], 1843)
        self.assertEqual(v['year'], 2026)
        self.assertEqual(v['aired'], '2026-01-03')
        self.assertEqual(v['tier'], 'freemium')
        self.assertEqual(v['playback_id'], 'pb123')
        self.assertEqual(v['tags'], ['World Championship'])
        self.assertIn('images.gc.pdcservices.co.uk/fit-in/600x400/abc.jpg', v['thumb'])

        # Direct attributes with Mux thumbnail fallback
        direct_item = {
            'id': 'v2',
            'attributes': {
                'title': 'Free Clip',
                'assetData': {'duration': 90, 'playbackIds': [{'id': 'pb999'}]},
                'thumbnailToken': 'tok123',
                'accessData': {'entitlements': ['free']},
            },
        }
        v2 = normalize_video_item(direct_item)
        self.assertEqual(v2['tier'], 'free')
        self.assertIn('image.mux.com/pb999/thumbnail.jpg?token=tok123', v2['thumb'])

    def test_compat_helpers(self):
        self.assertEqual(parse_iso_utc_ts('2026-12-29T19:00:00.000Z'), 1798570800)
        self.assertEqual(parse_iso_utc_ts('2026-12-29T20:00:00+01:00'), 1798570800)
        self.assertEqual(strip_html('<div>Hello <b>world</b> &amp; PDC</div>'), 'Hello world & PDC')


class TestPlaybackAndCatalogClient(unittest.TestCase):
    def test_entitlements_404_vs_200(self):
        responses = []

        def fake_http(method, url, headers=None, body=None, timeout=20):
            return responses.pop(0)

        client = PdcClient(http_fn=fake_http, time_fn=lambda: 5000)
        client.load_session({'sub': 'u1', 'id_token': 'tok1', 'email': 'u@x.cz'})
        responses.append((404, '{}'))
        self.assertEqual(client.check_entitlements(force=True), [])
        self.assertEqual(client.account_tier(), 'free')

        responses.append((200, json.dumps({'data': {'attributes': {'entitlements': ['pdctv', 'Annual']}}})))
        self.assertEqual(client.check_entitlements(force=True), ['pdctv', 'Annual'])
        self.assertEqual(client.account_tier(), 'paid')

    def test_transient_504_get_retry(self):
        attempts = []

        def flaky_http(method, url, headers=None, body=None, timeout=20):
            attempts.append(url)
            if len(attempts) == 1:
                return 504, 'Gateway Timeout'
            return 200, json.dumps({'meta': {'totalCount': 1, 'totalPages': 1}, 'data': []})

        client = PdcClient(http_fn=flaky_http)
        res = client.search_videos('(_exists_:publicationData.startAt)')
        self.assertEqual(len(attempts), 2)
        self.assertEqual(res['total_count'], 1)

    def test_all_six_playback_error_codes(self):
        for err_code, expected_reason in PLAYBACK_ERROR_CODES.items():
            def fake_http(method, url, headers=None, body=None, timeout=20, c=err_code):
                return 403, json.dumps({'errors': [{'code': c, 'detail': 'Denied ' + c}]})
            client = PdcClient(http_fn=fake_http)
            with self.assertRaises(PdcPlaybackError) as ctx:
                client.resolve_playback('vid-1', playback_id='pb-1')
            self.assertEqual(ctx.exception.code, err_code)
            self.assertEqual(ctx.exception.reason_key, expected_reason)

    def test_resolve_playback_success_and_hls_parser(self):
        master_m3u8 = (
            '#EXTM3U\n'
            '#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="subs",NAME="English",LANGUAGE="en",DEFAULT=YES,URI="subs/en.m3u8"\n'
            '#EXT-X-STREAM-INF:BANDWIDTH=7900000,RESOLUTION=1920x1080,FRAME-RATE=50.000,SUBTITLES="subs"\n'
            'rendition_1080.m3u8\n'
            '#EXT-X-STREAM-INF:BANDWIDTH=2800000,RESOLUTION=1280x720,FRAME-RATE=25.000,SUBTITLES="subs"\n'
            'rendition_720.m3u8\n'
            '#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=854x480,SUBTITLES="subs"\n'
            'rendition_480.m3u8\n'
        )

        def fake_http(method, url, headers=None, body=None, timeout=20):
            if url.endswith('/session/check'):
                return 200, json.dumps({'data': {'attributes': {'token': 'jwt.tok.sig'}}})
            if 'stream.mux.com' in url:
                return 200, master_m3u8
            return 404, '{}'

        client = PdcClient(http_fn=fake_http)
        res = client.resolve_playback('vid-1', playback_id='pb-1')
        self.assertEqual(res['master_url'], 'https://stream.mux.com/pb-1.m3u8?token=jwt.tok.sig')

        hls = client.fetch_hls_info(res['master_url'])
        self.assertEqual(len(hls['variants']), 3)
        self.assertEqual(hls['variants'][0]['height'], 1080)
        self.assertEqual(hls['variants'][0]['label'], '1080p50 (7.9 Mbps)')
        self.assertEqual(hls['variants'][0]['url'], 'https://stream.mux.com/rendition_1080.m3u8')
        self.assertEqual(len(hls['subtitles']), 1)
        self.assertEqual(hls['subtitles'][0]['uri'], 'https://stream.mux.com/subs/en.m3u8')

        picked = select_variant(hls['variants'], max_height=720)
        self.assertEqual(picked['height'], 720)
        self.assertEqual(select_variant(hls['variants'], max_height=240)['height'], 480)

    def test_categories_players_streams_scheduler(self):
        def fake_http(method, url, headers=None, body=None, timeout=20):
            if '/categories' in url:
                return 200, json.dumps({'data': [
                    {'id': 'c2', 'attributes': {'name': 'Full Replays', 'orderPosition': 2, 'link': '/videos/browse?category=full-replays', 'images': {}}},
                    {'id': 'c1', 'attributes': {'name': 'Highlights', 'orderPosition': 1, 'link': '/videos/browse?category=highlights', 'images': {'background': {'imageKey': 'bg.jpg'}}}},
                ]})
            if 'participants.darts' in url:
                return 200, json.dumps({'data': [
                    {'id': '40676', 'attributes': {'firstName': 'Luke', 'lastName': 'Littler', 'nickname': 'The Nuke', 'ranking': 1, 'countryCode': 'GB-ENG', 'media': {'image': 'll.png'}}},
                ]})
            if '/streams?' in url:
                return 200, json.dumps({'data': [
                    {'id': 's1', 'attributes': {'title': 'Board 2', 'mediaType': 'live-stream', 'assetData': {'status': 'idle', 'connected': False, 'playbackIds': [{'id': 'p2'}]}, 'accessData': {'entitlements': ['pdctv'], 'allowedCountriesSpecific': ['GB']}}},
                    {'id': 's2', 'attributes': {'title': 'Main Stage', 'mediaType': 'live-stream', 'assetData': {'status': 'active', 'connected': True, 'activeAssetPlaybackId': 'p1'}, 'accessData': {'entitlements': ['free']}}},
                ]})
            if '/scheduler?' in url:
                return 200, json.dumps({'data': [
                    {'id': 'e1', 'attributes': {'title': 'Past Session', 'startAt': '2026-12-01T12:00:00Z', 'finishAt': '2026-12-01T16:00:00Z', 'imageData': [{'landscape': {'imageKey': 's.jpg'}}], 'accessData': {}}},
                    {'id': 'e2', 'attributes': {'title': 'Live Session', 'startAt': '2026-12-10T15:00:00Z', 'finishAt': '2026-12-10T20:00:00Z', 'accessData': {}, 'streamlineData': {'assetData': [{'assetID': 's2'}]}}},
                    {'id': 'e3', 'attributes': {'title': 'Future Session', 'startAt': '2026-12-20T19:00:00Z', 'finishAt': '2026-12-20T23:00:00Z', 'accessData': {'allowedCountriesSpecific': ['GB']}, 'streamlineData': {'assetData': [{'assetID': 's1'}]}}},
                ]})
            return 500, '{}'

        now_ts = parse_iso_utc_ts('2026-12-10T17:00:00Z')
        client = PdcClient(http_fn=fake_http, time_fn=lambda: now_ts, country_code='CZ')

        cats = client.get_categories()
        self.assertEqual([c['slug'] for c in cats], ['highlights', 'full-replays'])

        players = client.get_players()
        self.assertEqual(players[0]['name'], 'Luke Littler')
        self.assertEqual(players[0]['tag'], 'tag_players_40676')

        streams = client.get_streams()
        self.assertTrue(streams[0]['is_live'])
        self.assertEqual(streams[0]['title'], 'Main Stage')
        self.assertEqual(streams[0]['tier'], 'free')
        self.assertEqual(streams[1]['tier'], 'paid')
        self.assertTrue(streams[0]['is_country_allowed'])
        self.assertFalse(streams[1]['is_country_allowed'])

        sched = client.get_scheduler(streams=streams)
        self.assertEqual([e['title'] for e in sched], ['Live Session', 'Future Session', 'Past Session'])
        self.assertTrue(sched[0]['is_now'])
        self.assertEqual(sched[0]['tier'], 'free')
        self.assertTrue(sched[1]['is_upcoming'])
        self.assertEqual(sched[1]['tier'], 'paid')
        self.assertEqual(sched[2]['tier'], '')  # unlinked entry stays unknown
        self.assertFalse(sched[1]['is_country_allowed'])


if __name__ == '__main__':
    unittest.main()
