"""Read and validate the versioned analysis configuration."""

from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Invalid analysis configuration."""


# Phase 0 protocol v0.2: changes require an explicit protocol revision.
EXPECTED = {
    "cycle": "2017-2018",
    "minimum_age": 20,
    "sleep": {"short_below": 7, "long_above": 9},
    "blood_pressure": {
        "systolic": 130,
        "diastolic": 80,
        "sensitivity_systolic": 140,
        "sensitivity_diastolic": 90,
    },
    "survey": {"weight": "WTMEC2YR", "stratum": "SDMVSTRA", "psu": "SDMVPSU"},
}


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate and non-string keys."""


def _mapping(loader: UniqueKeyLoader, node: yaml.MappingNode) -> dict[str, Any]:
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ConfigError("Configuration keys must be strings")
        if key in result:
            raise ConfigError(f"Duplicate configuration key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def _validate(actual: Any, expected: Any, path: str = "config") -> None:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            raise ConfigError(f"{path} must be a mapping")
        missing = expected.keys() - actual.keys()
        extra = actual.keys() - expected.keys()
        if missing or extra:
            raise ConfigError(f"{path}: missing={sorted(missing)}, unknown={sorted(extra)}")
        for key, value in expected.items():
            _validate(actual[key], value, f"{path}.{key}")
    elif type(actual) is not type(expected) or actual != expected:
        raise ConfigError(f"{path} must equal {expected!r} (protocol v0.2)")


def load_config(path: str | Path) -> dict[str, Any]:
    """Load a YAML file; reject values that diverge from protocol v0.2."""
    try:
        data = yaml.load(Path(path).read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ConfigError(f"Cannot load configuration: {exc}") from exc
    _validate(data, EXPECTED)
    return data
