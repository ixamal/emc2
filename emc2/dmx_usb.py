from __future__ import annotations

import glob
from typing import Sequence

from dmxpy.DmxPy import DmxPy


class DmxOutput:
    """Enttec USB DMX Pro packets (DMXKing ultraDMX MAX and similar)."""

    def __init__(self, device: str | None, *, dry_run: bool = False) -> None:
        self.dry_run = dry_run or not device
        self._dmx: DmxPy | None = None
        if not self.dry_run:
            self._dmx = DmxPy(
                serial_port=device,
                baud_rate=57600,
                default_level=0,
                dmx_size=512,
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
        n = len(values)
        slots = [0] * 512
        for i, val in enumerate(values):
            idx = start - 1 + i
            if idx < 512:
                slots[idx] = max(0, min(255, int(val)))
        self.send_universe(slots)

    def send_universe(self, slots: Sequence[int]) -> None:
        payload = [max(0, min(255, int(v))) for v in slots[:512]]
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