"""Runtime knobs over loopback OSC (emc² Panel, AppleScript, later iOS)."""

from __future__ import annotations

import threading

from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer

from .osc_schema import EMC2_GAIN, OSC_CONTROL_PORT, OSC_HOST


class _ReuseOSCServer(ThreadingOSCUDPServer):
    allow_reuse_address = True


class GainBus:
    def __init__(self, initial: float = 0.85) -> None:
        self._lock = threading.Lock()
        self._gain = max(0.0, min(1.0, float(initial)))

    @property
    def gain(self) -> float:
        with self._lock:
            return self._gain

    def set(self, value: float) -> None:
        with self._lock:
            self._gain = max(0.0, min(1.0, float(value)))


def start_gain_server(bus: GainBus, stop: threading.Event) -> tuple[threading.Thread, ThreadingOSCUDPServer]:
    def on_gain(_addr: str, value: float) -> None:
        bus.set(value)

    dispatcher = Dispatcher()
    dispatcher.map(EMC2_GAIN, on_gain)
    server = _ReuseOSCServer((OSC_HOST, OSC_CONTROL_PORT), dispatcher)

    def run() -> None:
        server.serve_forever()

    thread = threading.Thread(target=run, name="emc2-gain-ctl", daemon=True)
    thread.start()
    return thread, server