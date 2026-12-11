from __future__ import annotations

import glob
from typing import Sequence

from dmxpy.DmxPy import DmxPy

# Enttec Pro / DMXKing ultraDMX: Send DMX payload is start code + 24–512 channels.
MIN_DMX_SIZE = 24
MAX_DMX_SIZE = 512


def clamp_dmx_size(n: int) -> int:
    return max(MIN_DMX_SIZE, min(MAX_DMX_SIZE, int(n)))


class DmxOutput:
    """Enttec USB DMX Pro packets (DMXKing ultraDMX MAX and similar)."""

    def __init__(
        self,
        device: str | None,
        *,
        dry_run: bool = False,
        dmx_size: int = MAX_DMX_SIZE,
    ) -> None:
        self.dry_run = dry_run or not device
        self.dmx_size = clamp_dmx_size(dmx_size)
        self._dmx: DmxPy | None = None
        if not self.dry_run:
            self._dmx = DmxPy(
                serial_port=device,
                baud_rate=57600,
                default_level=0,
                dmx_size=self.dmx_size,
            )

    def close(self) -> None:
        if self._dmx is not None:
            try:
                self._dmx.blackout()
                self._dmx.render()
            except OSError:
                pass
            port = getattr(self._dmx, "serial", None)
            if port is not None and getattr(port, "is_open", False):
                port.close()
            self._dmx = None

    def send_channels_at(self, start_address: int, values: Sequence[int]) -> None:
        """Write a short run starting at DMX slot (1-based), rest black."""
        start = max(1, start_address)
        needed = start - 1 + len(values)
        slots = [0] * max(self.dmx_size, needed)
        for i, val in enumerate(values):
            idx = start - 1 + i
            if idx < len(slots):
                slots[idx] = max(0, min(255, int(val)))
        self.send_universe(slots)

    def send_universe(self, slots: Sequence[int]) -> None:
        payload = [max(0, min(255, int(v))) for v in slots[: self.dmx_size]]
        if len(payload) < self.dmx_size:
            payload.extend([0] * (self.dmx_size - len(payload)))
        if self.dry_run:
            nonzero = sum(1 for v in payload if v)
            print(f"[dmx dry-run] {len(payload)} slots, {nonzero} non-zero")
            return
        assert self._dmx is not None
        for i, value in enumerate(payload):
            self._dmx.set_channel(i + 1, value)
        self._dmx.render()


def guess_dmx_device() -> str | None:
    for pattern in ("/dev/cu.usbmodem*", "/dev/cu.usbserial*", "/dev/cu.SLAB_USBtoUART*"):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[0]
    return None
