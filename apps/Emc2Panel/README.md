# Emc2Panel (macOS)

SwiftUI booth utility: start **`emc2 listen`** and **`emc2 audio`**, live **gain** over `127.0.0.1:9201` (`/emc2/gain`).

## Open in Xcode

```text
open ~/github/ixamal/emc2/apps/Emc2Panel/Emc2Panel.xcodeproj
```

Run (⌘R). Pick your **Development Team** in Signing if needed (adhoc `-` signing works locally).

## Defaults

| Setting | Value |
| --- | --- |
| emc2 binary | `~/github/ixamal/emc2/.venv/bin/emc2` |
| DMX | `/dev/cu.usbmodem001A19380E301` |
| Audio | `rekordbox Aggregate Device` |
| Gain slider | 0–1 live while audio runs |
| Fixtures | `emc2 listen` default (`par4_rgb.json`, 3ch at 1/8/15/22) |

Override repo root: `defaults write org.alkalurops.Emc2Panel emc2RepoRoot /path/to/emc2`

## Roadmap

See `docs/ROADMAP.md` in the repo root.

- **Blackout** — stop listen/audio, `emc2 blackout`, quit hook via `AppDelegate`
- Next: RGB + intensity from OSC only (`/vibe/*` + dim path; panel sliders)
- Audio taps: `docs/audio-routing-tests.md` (Traktor aggregate, Maschine → Channel D, S88)
- Shared logic → iOS once local loop is stable