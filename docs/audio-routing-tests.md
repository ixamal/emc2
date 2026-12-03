# Audio routing tests (Traktor · Maschine · S88)

emc² only sees whatever Core Audio device `emc2 audio --device …` opens. Rig layout lives in [blackhole RUNBOOK](https://github.com/ixamal/blackhole/blob/main/docs/RUNBOOK.md); this doc is the emc² checklist.

## Prerequisites

```bash
cd ~/github/ixamal/emc2
.venv/bin/pip install -e ".[audio]"
.venv/bin/emc2 listen --device /dev/cu.usbmodem001A19380E301
```

Second terminal (or Emc2Panel **Audio follow**):

```bash
.venv/bin/emc2 audio --device "<name>" --no-flash --gain 0.85
```

List names:

```bash
.venv/bin/python3 -c "import sounddevice as sd; print(sd.query_devices())"
```

## Device matrix (show Mac)

| Device | Use when |
| --- | --- |
| `rekordbox Aggregate Device` | Panel default; RB/FLX graph active (do not edit aggregate in Audio MIDI Setup) |
| `Aggregate Device Maschine` | Traktor on S8 + BlackHole 2ch in aggregate; KK/Maschine → BH **in 11–12** → Channel D |
| `Traktor S8 + BlackHole` | 16ch path; validate with `blackhole` `rig.py tone` before trusting cue/tap |
| `BlackHole 2ch` | Something must **write** master or tap into BH 1–2 (not automatic with Traktor Internal Master → S8 only) |

**2026-12-02 smoke:** `emc2 audio` starts on `BlackHole 2ch`, `Traktor S8 + BlackHole`, and `rekordbox Aggregate Device` (2s capture). `Aggregate Device Maschine` failed with PortAudio `-9986` on this snapshot (aggregate showed 2 in / 4 out — fix Audio MIDI Setup / quit Traktor before retry). Levels still depend on routing; silence means wrong tap, not a broken analyzer.

## Traktor (S8 + aggregate)

1. Traktor quit; Audio Setup → **Aggregate Device Maschine** (or 16ch only when RUNBOOK §4.1 says so).
2. Output: Internal; Master **1/2** → S8; **do not** send Master to BlackHole 5/6.
3. Input Deck **D** → **11/12** (Maschine/KK on BH) for S88 path tests — not for master tap.
4. For **master-driven lights**: temporarily route a known tap into **BlackHole 2ch** (Record or utility — match RUNBOOK; avoid legacy Record 5/6). Play a deck; watch panel `audio: peak=…` or OSC `/audio/rms`.
5. Run `emc2 audio --device "BlackHole 2ch"` (or aggregate if BH inputs are embedded).

## Maschine / KK (S88 → Channel D)

1. KK **Audio** → device that feeds **BlackHole 2ch** inputs (see blackhole §5).
2. Traktor **Live Input** on Deck D; S8 channel **D** up, A/B/C down.
3. Play S88 → Maschine/KK; `emc2 audio --device "BlackHole 2ch"` should show moving RMS.
4. Optional: `emc2 audio --device "Aggregate Device Maschine"` if aggregate inputs include the BH return.

## Pass criteria

- PARs track music with `--no-flash` and gain **0.85–1.0**.
- No twitching when HP filter thins bass (mapper already favors RMS when bass &lt; 0.04).
- **Blackout** / quit panel zeros DMX.

## Failures

| Symptom | Likely cause |
| --- | --- |
| `peak` stuck at 0 | Wrong `--device` or nothing routed into that device's **inputs** |
| Mic privacy warning (panel) | System Settings → Privacy → Microphone → Python + Emc2Panel |
| Port 9200 in use | Second `listen` or orphan process — panel Blackout or `pkill -f 'emc2 listen'` |