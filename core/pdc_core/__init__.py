# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, unicode_literals

from .errors import (
    PLAYBACK_ERROR_CODES,
    PdcApiError,
    PdcAuthError,
    PdcError,
    PdcPlaybackError,
)
from .cognito_srp import (
    CLIENT_ID,
    COGNITO_URL,
    REGION,
    USER_POOL_ID,
    CognitoSrpClient,
    decode_jwt_unverified,
    hash_email,
    is_token_valid,
)
from .hls import parse_master_playlist, rewrite_master_playlist, select_variant
from .client import (
    ACCESS_FILTER_ORDER,
    DEFAULT_UA,
    IMAGES_BASE,
    MUX_IMAGE_BASE,
    MUX_STREAM_BASE,
    PARTICIPANTS_BASE,
    SORT_OPTIONS,
    SORT_ORDER,
    STREAMLINE_BASE,
    VIDEOS_CMS_BASE,
    PdcClient,
    build_search_query,
    escape_lucene_phrase,
)

__version__ = '0.1.1'

__all__ = [
    '__version__',
    'ACCESS_FILTER_ORDER',
    'CLIENT_ID',
    'COGNITO_URL',
    'DEFAULT_UA',
    'IMAGES_BASE',
    'MUX_IMAGE_BASE',
    'MUX_STREAM_BASE',
    'PARTICIPANTS_BASE',
    'PLAYBACK_ERROR_CODES',
    'REGION',
    'SORT_OPTIONS',
    'SORT_ORDER',
    'STREAMLINE_BASE',
    'USER_POOL_ID',
    'VIDEOS_CMS_BASE',
    'CognitoSrpClient',
    'PdcApiError',
    'PdcAuthError',
    'PdcClient',
    'PdcError',
    'PdcPlaybackError',
    'build_search_query',
    'decode_jwt_unverified',
    'escape_lucene_phrase',
    'hash_email',
    'is_token_valid',
    'parse_master_playlist',
    'rewrite_master_playlist',
    'select_variant',
]
