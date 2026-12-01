"""
LMS number entities for player volume.

:copyright: (c) 2025-2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

from __future__ import annotations

import logging
from typing import Any

from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity

from uc_intg_lmserver.config import LMServerConfig
from uc_intg_lmserver.device import LMServerDevice

_LOG = logging.getLogger(__name__)


def _sanitize_name(name: str) -> str:
    sanitized = name.lower()
    sanitized = "".join(c if c.isalnum() else "_" for c in sanitized)
    return "_".join(filter(None, sanitized.split("_")))


def create_numbers(
    device_config: LMServerConfig, device: LMServerDevice
) -> list[NumberEntity]:
    entities: list[NumberEntity] = []
    for player in device_config.players:
        pid = player.get("player_id", "")
        pname = player.get("name", "Unknown")
        entities.append(LMSVolumeNumber(device_config, device, pid, pname))
    return entities


class LMSVolumeNumber(NumberEntity):

    def __init__(
        self, device_config: LMServerConfig, device: LMServerDevice,
        player_id: str, player_name: str,
    ) -> None:
        self._device = device
        self._player_id = player_id

        super().__init__(
            f"number.{device_config.identifier}.{_sanitize_name(player_name)}_volume",
            f"{player_name} Volume",
            [],
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            options={
                number.Options.MIN: 0,
                number.Options.MAX: 100,
                number.Options.STEP: 1,
                number.Options.DECIMALS: 0,
                number.Options.UNIT: "%",
                number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    async def sync_state(self) -> None:
        ps = self._device.get_player_state(self._player_id)
        if not ps or ps.get("state") == "unavailable":
            self.update({number.Attributes.STATE: number.States.UNAVAILABLE})
            return
        self.update({
            number.Attributes.STATE: number.States.ON,
            number.Attributes.VALUE: ps.get("volume", 0),
        })

    async def _handle_command(
        self, entity: NumberEntity, cmd_id: str, params: dict[str, Any] | None = None
    ) -> StatusCodes:
        params = params or {}
        ps = self._device.get_player_state(self._player_id)
        current = ps.get("volume", 0) if ps else 0
        try:
            step = float(params.get("step") or 1)
            if cmd_id == number.Commands.SET_VALUE and "value" in params:
                target = float(params["value"])
            elif cmd_id == number.Commands.INCREMENT:
                target = current + step
            elif cmd_id == number.Commands.DECREMENT:
                target = current - step
            else:
                return StatusCodes.NOT_IMPLEMENTED
        except (TypeError, ValueError):
            return StatusCodes.BAD_REQUEST

        volume = max(0, min(100, round(target)))
        if await self._device.cmd_volume(self._player_id, volume):
            return StatusCodes.OK
        return StatusCodes.SERVER_ERROR
