"""BlackHole → loopback OSC (optional [audio] extra)."""

from __future__ import annotations

import argparse
import threading
import time

from pythonosc.udp_client import SimpleUDPClient

from .control_bus import GainBus, start_gain_server
from .osc_schema import AUDIO_BASS, AUDIO_ONSET, AUDIO_RMS, OSC_CONTROL_PORT, OSC_HOST, OSC_PORT

# ~512 samples at 44.1 kHz. Smaller than the old 46–80 ms blocks so OSC
# follows transients; the one-pole envelope still tames hat flutter.
DEFAULT_BLOCK_MS = 12.0
DEFAULT_ATTACK = 0.65  # per-block rise (wall-clock ≈ 18 ms at default block)
DEFAULT_RELEASE = 0.22  # per-block fall (wall-clock ≈ 55 ms at default block)


def _bass_energy(mono, sample_rate: int) -> float:
    import numpy as np

    if mono.size < 256:
        return float(np.sqrt(np.mean(mono**2)))
    spec = np.abs(np.fft.rfft(mono))
    freqs = np.fft.rfftfreq(mono.size, 1.0 / sample_rate)
    mask = (freqs >= 40) & (freqs <= 160)
    if not np.any(mask):
        return 0.0
    return float(np.mean(spec[mask]) / max(1, mono.size))


def _run_analyzer(
    device: str | None,
    block_s: float,
    *,
    gain: float,
    attack: float,
    release: float,
    onset_floor: float,
    gain_bus: GainBus,
) -> None:
    import numpy as np
    import sounddevice as sd

    stop = threading.Event()
    _ctl_thread, ctl_server = start_gain_server(gain_bus, stop)

    client = SimpleUDPClient(OSC_HOST, OSC_PORT)
    last_onset = 0.0
    smooth_rms = 0.0
    smooth_bass = 0.0
    peak_rms = 0.002
    blocks = 0
    sr = 44100

    def _envelope(peak: float, smoothed: float) -> float:
        if peak >= smoothed:
            return smoothed + attack * (peak - smoothed)
        return smoothed + release * (peak - smoothed)

    def callback(indata, _frames, _time_info, _status) -> None:  # noqa: ANN001
        nonlocal last_onset, smooth_rms, smooth_bass, peak_rms, blocks
        blocks += 1
        mono = indata.mean(axis=1)
        rms = float(np.sqrt(np.mean(mono**2)))
        bass = _bass_energy(mono, sr)
        peak_rms = max(peak_rms * 0.995, rms, 0.002)
        smooth_rms = _envelope(rms, smooth_rms)
        smooth_bass = _envelope(bass, smooth_bass)
        live_gain = gain_bus.gain
        level = smooth_rms / peak_rms
        rms_out = min(1.0, level * live_gain)
        bass_out = min(1.0, (smooth_bass / peak_rms) * live_gain)
        client.send_message(AUDIO_RMS, rms_out)
        client.send_message(AUDIO_BASS, bass_out)
        now = time.monotonic()
        if bass_out > onset_floor and now - last_onset > 0.25:
            client.send_message(AUDIO_ONSET, 1.0)
            last_onset = now
        else:
            client.send_message(AUDIO_ONSET, 0.0)
        if blocks % 120 == 0:
            if peak_rms < 0.003:
                print(
                    "audio: no input signal — System Settings → Privacy → Microphone "
                    "→ allow Python (and Emc2Panel if listed). Is Rekordbox playing?",
                    flush=True,
                )
            else:
                print(f"audio: peak={peak_rms:.4f} out rms={rms_out:.2f}", flush=True)

    stream = sd.InputStream(
        device=device,
        channels=2,
        callback=callback,
        blocksize=int(sr * block_s),
        samplerate=sr,
    )
    with stream:
        print(
            f"audio_osc → {OSC_HOST}:{OSC_PORT} control={OSC_HOST}:{OSC_CONTROL_PORT} "
            f"device={device or 'default'} gain={gain_bus.gain:.2f} "
            f"block={block_s * 1000:.0f}ms"
        )
        try:
            while True:
                time.sleep(1)
        finally:
            stop.set()
            ctl_server.shutdown()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Publish /audio/* from an input device")
    parser.add_argument("--device", help="sounddevice device name or index (e.g. BlackHole 2ch)")
    parser.add_argument(
        "--block-ms",
        type=float,
        default=DEFAULT_BLOCK_MS,
        help="audio callback period in ms (smaller = lower latency; more hat flutter)",
    )
    parser.add_argument("--gain", type=float, default=0.85, help="scales AGC level 0-1 (not raw multiply)")
    parser.add_argument("--attack", type=float, default=DEFAULT_ATTACK, help="0–1 envelope rise per block")
    parser.add_argument("--release", type=float, default=DEFAULT_RELEASE, help="0–1 envelope fall per block")
    parser.add_argument("--onset-floor", type=float, default=0.38, help="bass level for flash")
    parser.add_argument("--no-flash", action="store_true", help="disable /audio/onset strobe")
    args = parser.parse_args(argv)
    try:
        _run_analyzer(
            args.device,
            args.block_ms / 1000.0,
            gain=args.gain,
            attack=args.attack,
            release=args.release,
            onset_floor=1.0 if args.no_flash else args.onset_floor,
            gain_bus=GainBus(initial=args.gain),
        )
    except ImportError as e:
        raise SystemExit(
            'Install audio extra: pip install -e ".[audio]"'
        ) from e


if __name__ == "__main__":
    main()