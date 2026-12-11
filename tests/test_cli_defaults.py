from __future__ import annotations

import pytest

from emc2.audio_osc import DEFAULT_ATTACK, DEFAULT_BLOCK_MS, DEFAULT_RELEASE
from emc2.cli import main
from emc2.engine import DEFAULT_DMX_FPS
from emc2.fixtures import DEFAULT_FIXTURES
from emc2.osc_schema import OSC_CONTROL_PORT, OSC_HOST, OSC_PORT


def test_listen_and_audio_defaults_are_the_fast_path() -> None:
    assert DEFAULT_FIXTURES.name == "par4_rgb.json"
    assert DEFAULT_BLOCK_MS == 12.0
    assert DEFAULT_ATTACK == 0.65
    assert DEFAULT_RELEASE == 0.22
    assert DEFAULT_DMX_FPS == 40.0
    assert OSC_HOST == "127.0.0.1"
    assert OSC_PORT == 9200
    assert OSC_CONTROL_PORT == 9201


def test_listen_help_mentions_par4_default(capsys) -> None:
    with pytest.raises(SystemExit) as ei:
        main(["listen", "--help"])
    assert ei.value.code == 0
    out = capsys.readouterr().out
    assert "par4_rgb.json" in out
    assert "--dmx-fps" in out
    assert "--dim-attack-ms" in out
    assert "--dmx-size" in out
