"""
LMS web view entity for the Lyrion web interface.

:copyright: (c) 2025-2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

from __future__ import annotations

from ucapi import webview
from ucapi_framework import WebViewEntity

from uc_intg_lmserver.config import LMServerConfig
from uc_intg_lmserver.device import LMServerDevice


def create_webviews(
    device_config: LMServerConfig, device: LMServerDevice
) -> list[WebViewEntity]:
    if not device_config.use_webview:
        return []
    return [
        WebViewEntity(
            f"webview.{device_config.identifier}.web_ui",
            f"{device_config.name} Web Interface",
            options={
                webview.Options.URL: f"http://{device_config.host}:{device_config.port}/",
                webview.Options.USER_AGENT: webview.UserAgent.MOBILE,
            },
            icon="uc:globe",
        )
    ]
