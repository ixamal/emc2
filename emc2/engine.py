from __future__ import annotations

import socket
import sys
import threading
import time
from pathlib import Path

from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import ThreadingOSCUDPServer

from .dmx_usb import DmxOutput
from .fixtures import DEFAULT_FIXTURES, FixturePlan, load_fixture_plan
from .mapper import Mapper
from .osc_schema import OSC_HOST, OSC_PORT


class _ReuseOSCServer(ThreadingOSCUDPServer):
    allow_reuse_address = True


def _assert_osc_port_free(host: str, port: int) -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if hasattr(socket, "SO_REUSEADDR"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((host, port))
    except OSError as exc:
        print(
            f"Port {host}:{port} in use — another `emc2 listen` is already running.\n"
            f"Stop it (Ctrl+C that terminal) or: pkill -f 'emc2 listen'",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    finally:
        probe.close()


class Emc2Engine:
    def __init__(
        self,
        *,
        fixture_path: Path = DEFAULT_FIXTURES,
        dmx_device: str | None = None,
        dry_run: bool = False,
        dmx_fps: float = 30.0,
    ) -> None:
        self.plan: FixturePlan = load_fixture_plan(fixture_path)
        self.mapper = Mapper()
        self.dmx = DmxOutput(dmx_device, dry_run=dry_run)
        self.dmx_fps = dmx_fps
        self._stop = threading.Event()
        self._server: ThreadingOSCUDPServer | None = None
        self._osc_error: BaseException | None = None

    def _on_float(self, address: str, value: float) -> None:
        if address.startswith("/audio/"):
            self.mapper.feed_audio(address, value)
        elif address.startswith("/vibe/"):
            self.mapper.feed_vibe(address, value)

    def _osc_loop(self) -> None:
        try:
            dispatcher = Dispatcher()
            for path in (
                "/audio/rms",
                "/audio/bass",
                "/audio/onset",
                "/vibe/r",
                "/vibe/g",
                "/vibe/b",
                "/vibe/confidence",
            ):
                dispatcher.map(path, self._on_float)
            dispatcher.map("/audio/*", self._on_float)
            dispatcher.map("/vibe/*", self._on_float)
            self._server = _ReuseOSCServer((OSC_HOST, OSC_PORT), dispatcher)
            self._server.serve_forever()
        except BaseException as exc:  # noqa: BLE001 — surface in main thread
            self._osc_error = exc
            self._stop.set()

    def _dmx_loop(self) -> None:
        interval = 1.0 / self.dmx_fps
        while not self._stop.is_set():
            if self._osc_error is not None:
                raise self._osc_error
            r, g, b = self.mapper.rgb_byte()
            self.dmx.send_universe(self.plan.fill_universe(r, g, b))
            time.sleep(interval)

    def run(self) -> None:
        _assert_osc_port_free(OSC_HOST, OSC_PORT)
        osc_thread = threading.Thread(target=self._osc_loop, name="emc2-osc", daemon=True)
        osc_thread.start()
        try:
            self._dmx_loop()
        finally:
            self._stop.set()
            if self._server:
                self._server.shutdown()
            self.dmx.close()