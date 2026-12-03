# emc²

Local sound-to-light for the show Mac: master audio drives PAR brightness; mood tinting comes later. [ixamal](https://github.com/ixamal) · [alkalurops.org](https://www.alkalurops.org)

## Stack

```text
BlackHole (master tap) → audio_osc → /audio/*  on 127.0.0.1:9200
OSC mapper (brightness + optional tint) → USB DMX → RGB fixtures
/vibe/* reserved for combo library replay — not wired in v0.1
```

ix (`127.0.0.1:9000`) and Unreal stay separate. emc² owns **`127.0.0.1:9200`**.

## For performers

1. Route deck **master** into BlackHole (2ch or 16ch tap — one path only; snapshot Audio MIDI Setup first).
2. Start the mapper: `emc2 listen` (add `--device` when the USB DMX interface is connected).
3. Start the analyzer: `emc2 audio` (requires `pip install -e ".[audio]"`).
4. Smoke test without music: `emc2 solid red` or `emc2 ping --rms 0.8`.

FACS / ARKit capture is **out of scope** until the audio → DMX loop is boringly reliable.

## For developers

| Module | Role |
| --- | --- |
| `audio_osc` | Capture → publish `/audio/rms`, `/audio/bass`, `/audio/onset` |
| `mapper` | `/audio/*` + optional `/vibe/*` → per-fixture RGB |
| `dmx_usb` | Serial Open DMX–style frames to Enttec / DMXKing USB |
| `engine` | UDP listener + ~40 Hz DMX refresh |

Fixture layout: edit under `schemas/fixtures/` (bench chain uses **addresses 2–4** until the head PAR listens on ch 1).

**Head PAR won’t follow ch 1:** the dongle can still pass DMX downstream. Use remote to confirm **DMX mode** and **d001**, or temporarily set the head to **d002** and run `emc2 probe --address 2`. If it then tracks, it was addressing—not a dead light. If it never tracks, put **dongle → second PAR IN** and drop the head from the map (through-hole only).

**Security:** bind OSC and control HTTP to `127.0.0.1` only.

**macOS panel:** `apps/Emc2Panel` — Xcode SwiftUI app for listen/audio + gain slider (`/emc2/gain` on `:9201`), **Test flash**, and **Blackout**.

**Roadmap:** `docs/ROADMAP.md` (OSC-only RGB + intensity). **Rig audio tests:** `docs/audio-routing-tests.md` (Traktor, Maschine, S88 taps).

## License

Apache-2.0 (Alkalurops open core).