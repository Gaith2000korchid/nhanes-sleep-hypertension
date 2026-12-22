import json
from pathlib import Path

import pytest
import yaml

from nhanes_sleep.cli import main
from nhanes_sleep.config import ConfigError, load_config

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "analysis.yaml"


def test_valid_config():
    config = load_config(CONFIG)
    assert config["minimum_age"] == 20
    assert config["survey"]["weight"] == "WTMEC2YR"


@pytest.mark.parametrize(
    "key,value",
    [("cycle", "2015-2016"), ("minimum_age", 18), ("minimum_age", 20.0),
     ("minimum_age", True), ("sleep", {"short_below": 6, "long_above": 9}),
     ("survey", {"weight": "WTINT2YR", "stratum": "SDMVSTRA", "psu": "SDMVPSU"})],
)
def test_protocol_changes_rejected(tmp_path, key, value):
    config = load_config(CONFIG)
    config[key] = value
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ConfigError, match=key):
        load_config(path)


@pytest.mark.parametrize("text", ["", "[]", "cycle: [", "cycle: 1\ncycle: 2\n", "1: a",
                                  "!!python/object:builtins.object {}"])
def test_invalid_yaml(tmp_path, text):
    path = tmp_path / "bad.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="Cannot load"):
        load_config(tmp_path / "absent.yaml")


@pytest.mark.parametrize("extra", [False, True])
def test_missing_or_unknown_key(tmp_path, extra):
    config = load_config(CONFIG)
    if extra:
        config["extra"] = 1
    else:
        del config["sleep"]
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ConfigError, match="unknown|missing"):
        load_config(path)


def test_cli_success(capsys):
    assert main(["validate-config", "--config", str(CONFIG)]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "valid"


def test_cli_failure(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["validate-config", "--config", str(tmp_path / "absent.yaml")])
    assert exc.value.code == 2
    assert "Cannot load" in capsys.readouterr().err
