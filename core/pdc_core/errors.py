# -*- coding: utf-8 -*-
"""Typed exceptions and PDC.tv error code mapping."""
from __future__ import absolute_import, division, unicode_literals


PLAYBACK_ERROR_CODES = {
    'ERR_3684853_1': 'login_required',
    'ERR_3684853_3': 'subscription_required',
    'ERR_56882466_2': 'geoblocked',
    'ERR_54648_1': 'concurrent_limit',
    'ERR_56882466_1': 'account_blocked',
    'ERR_3684853_2': 'unavailable',
}


class PdcError(Exception):
    """Base exception for all pdc_core failures."""

    def __init__(self, message, code=None, status=None):
        Exception.__init__(self, message)
        self.message = message
        self.code = code
        self.status = status


class PdcAuthError(PdcError):
    """Authentication or token refresh error (AWS Cognito)."""


class PdcApiError(PdcError):
    """HTTP / JSON:API communication error."""


class PdcPlaybackError(PdcError):
    """Playback authorization / Mux stream error from /v2/session/check."""

    def __init__(self, message, code=None, status=None, reason_key=None):
        PdcError.__init__(self, message, code=code, status=status)
        self.reason_key = reason_key or PLAYBACK_ERROR_CODES.get(code, 'unavailable')
