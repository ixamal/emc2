from __future__ import annotations

import argparse
import time
from pathlib import Path

from pythonosc.udp_client import SimpleUDPClient

from .audio_osc import (
    DEFAULT_ATTACK,
    DEFAULT_BLOCK_MS,
    DEFAULT_RELEASE,
    main as audio_main,
)
from .dmx_usb import MAX_DMX_SIZE, DmxOutput, guess_dmx_device
from .engine import DEFAULT_DMX_FPS, Emc2Engine
from .fixtures import DEFAULT_FIXTURES, load_fixture_plan
from .mapper import DEFAULT_DIM_ATTACK_S, DEFAULT_DIM_RELEASE_S, MapperConfig
from .osc_schema import AUDIO_RMS, EMC2_GAIN, OSC_CONTROL_PORT, OSC_HOST, OSC_PORT


def cmd_listen(args: argparse.Namespace) -> None:
    device = args.device or guess_dmx_device()
    if not device and not args.dry_run:
        print("No USB serial device found; use --dry-run or --device /dev/cu....")
    mapper_cfg = MapperConfig(
        dim_attack_s=max(0.0, args.dim_attack_ms) / 1000.0,
        dim_release_s=max(0.0, args.dim_release_ms) / 1000.0,
    )
    engine = Emc2Engine(
        fixture_path=Path(args.fixtures),
        dmx_device=device,
        dry_run=args.dry_run,
        dmx_fps=args.dmx_fps,
        dmx_size=args.dmx_size,
        mapper_cfg=mapper_cfg,
    )
    print(
        f"OSC {OSC_HOST}:{OSC_PORT} → DMX device={device!r} dry_run={args.dry_run} "
        f"fps={engine.dmx_fps:g} frame={engine.dmx.dmx_size} "
        f"fixtures={Path(args.fixtures).name}"
    )
    engine.run()


def cmd_solid(args: argparse.Namespace) -> None:
    plan = load_fixture_plan(Path(args.fixtures))
    device = args.device or guess_dmx_device()
    rgb = _parse_rgb(args.color)
    out = DmxOutput(
        device,
        dry_run=args.dry_run or not device,
        dmx_size=plan.dmx_frame_size,
    )
    try:
        interval = 1.0 / DEFAULT_DMX_FPS
        for _ in range(max(1, args.repeat)):
            out.send_universe(plan.fill_universe(*rgb))
            time.sleep(interval)
    finally:
        out.close()


def cmd_probe(args: argparse.Namespace) -> None:
    """Sweep channel layouts at address 1 only — chain may go dark; watch PAR on the dongle."""
    device = args.device or guess_dmx_device()
    if not device:
        raise SystemExit("No USB DMX device; pass --device")
    out = DmxOutput(device)
    addr = args.address
    steps: list[tuple[str, list[int]]] = [
        ("ch1=255 only (master dimmer?)", [255]),
        ("ch2=255 only", [0, 255]),
        ("ch3=255 only", [0, 0, 255]),
        ("3ch red at base (R,G,B)", [255, 0, 0]),
        ("3ch white", [255, 255, 255]),
        ("7ch: dimmer + red", [255, 255, 0, 0]),
        ("7ch: dimmer + RGB white", [255, 255, 255, 255]),
        ("7ch: RGB on 2-4, dimmer off", [0, 255, 255, 255]),
        ("ch1-8 all full", [255] * 8),
    ]
    try:
        for label, values in steps:
            print(f">>> {label} (addr {addr}) — watch PAR on dongle")
            for _ in range(max(1, int(args.hold_s * 30))):
                out.send_channels_at(addr, values)
                time.sleep(1.0 / 30)
        print(">>> off")
        out.send_universe([0] * MAX_DMX_SIZE)
    finally:
        out.close()


def cmd_ping(args: argparse.Namespace) -> None:
    client = SimpleUDPClient(OSC_HOST, OSC_PORT)
    for i in range(args.count):
        v = args.rms if args.rms is not None else (0.2 + 0.6 * (i % 2))
        client.send_message(AUDIO_RMS, float(v))
        print(f"sent {AUDIO_RMS} {v}")
        time.sleep(args.interval)


def _parse_rgb(s: str) -> tuple[int, int, int]:
    named = {
        "red": (255, 0, 0),
        "green": (0, 255, 0),
        "blue": (0, 0, 255),
        "white": (255, 255, 255),
        "off": (0, 0, 0),
    }
    if s.lower() in named:
        return named[s.lower()]
    parts = [int(p) for p in s.split(",")]
    if len(parts) != 3:
        raise SystemExit("color: red|green|blue|white|off or R,G,B")
    return parts[0], parts[1], parts[2]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="emc2", description="OSC → USB DMX for the show Mac")
    sub = parser.add_subparsers(dest="cmd", required=True)

    listen = sub.add_parser("listen", help="Subscribe to /audio/* and /vibe/*, drive DMX")
    listen.add_argument(
        "--fixtures",
        default=str(DEFAULT_FIXTURES),
        help="Fixture JSON (default: par4_rgb.json — 3ch RGB at 1, 8, 15, 22)",
    )
    listen.add_argument("--device", help="Serial device path for USB DMX")
    listen.add_argument("--dry-run", action="store_true", help="Print frames, no serial")
    listen.add_argument(
        "--dmx-fps",
        type=float,
        default=DEFAULT_DMX_FPS,
        help="DMX refresh target in Hz (deadline-paced; Enttec Pro ceiling is ~40–44)",
    )
    listen.add_argument(
        "--dmx-size",
        type=int,
        default=None,
        help=f"Enttec frame size 24–{MAX_DMX_SIZE} (default: trimmed to used channels)",
    )
    listen.add_argument(
        "--dim-attack-ms",
        type=float,
        default=DEFAULT_DIM_ATTACK_S * 1000.0,
        help="Mapper dim rise time-constant in ms (0 = snap; audio already envelopes)",
    )
    listen.add_argument(
        "--dim-release-ms",
        type=float,
        default=DEFAULT_DIM_RELEASE_S * 1000.0,
        help="Mapper dim fall time-constant in ms",
    )
    listen.set_defaults(func=cmd_listen)

    solid = sub.add_parser("solid", help="Bypass OSC — solid color smoke test")
    solid.add_argument("color", help="red|green|blue|white|off or R,G,B")
    solid.add_argument(
        "--fixtures",
        default=str(DEFAULT_FIXTURES),
        help="par1_rgb7.json for dimmer+RGB at address 1",
    )
    solid.add_argument("--device")
    solid.add_argument("--dry-run", action="store_true")
    solid.add_argument("--repeat", type=int, default=90)
    solid.set_defaults(func=cmd_solid)

    probe = sub.add_parser(
        "probe",
        help="Try DMX layouts on one start address (PAR on dongle); chain may dim",
    )
    probe.add_argument("--device")
    probe.add_argument("--address", type=int, default=1, help="DMX start channel (display d001 → 1)")
    probe.add_argument("--hold-s", type=float, default=2.5)
    probe.set_defaults(func=cmd_probe)

    ping = sub.add_parser("ping", help="Inject /audio/rms for bench tests")
    ping.add_argument("--rms", type=float)
    ping.add_argument("--count", type=int, default=20)
    ping.add_argument("--interval", type=float, default=0.25)
    ping.set_defaults(func=cmd_ping)

    def cmd_audio(a: argparse.Namespace) -> None:
        argv: list[str] = []
        if a.device:
            argv.extend(["--device", a.device])
        argv.extend(["--block-ms", str(a.block_ms)])
        argv.extend(["--attack", str(a.attack)])
        argv.extend(["--release", str(a.release)])
        if a.gain is not None:
            argv.extend(["--gain", str(a.gain)])
        if a.no_flash:
            argv.append("--no-flash")
        audio_main(argv)

    audio = sub.add_parser("audio", help="BlackHole/device → /audio/* (needs [audio] extra)")
    audio.add_argument("--device")
    audio.add_argument("--block-ms", type=float, default=DEFAULT_BLOCK_MS)
    audio.add_argument("--attack", type=float, default=DEFAULT_ATTACK)
    audio.add_argument("--release", type=float, default=DEFAULT_RELEASE)
    audio.add_argument("--gain", type=float, default=None)
    audio.add_argument("--no-flash", action="store_true")
    audio.set_defaults(func=cmd_audio)

    def cmd_set(a: argparse.Namespace) -> None:
        if a.kind != "gain":
            raise SystemExit("only: emc2 set gain <0-1>")
        client = SimpleUDPClient(OSC_HOST, OSC_CONTROL_PORT)
        client.send_message(EMC2_GAIN, float(a.value))
        print(f"sent {EMC2_GAIN} {a.value} → {OSC_HOST}:{OSC_CONTROL_PORT}")

    set_p = sub.add_parser("set", help="Live runtime knobs (audio must be running)")
    set_p.add_argument("kind", choices=["gain"])
    set_p.add_argument("value", type=float)
    set_p.set_defaults(func=cmd_set)

    def cmd_blackout(a: argparse.Namespace) -> None:
        device = a.device or guess_dmx_device()
        out = DmxOutput(device, dry_run=a.dry_run or not device)
        try:
            out.send_universe([0] * MAX_DMX_SIZE)
            print("DMX blackout sent")
        finally:
            out.close()

    blackout = sub.add_parser("blackout", help="Send all-zero universe (lights off)")
    blackout.add_argument("--device")
    blackout.add_argument("--dry-run", action="store_true")
    blackout.set_defaults(func=cmd_blackout)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()