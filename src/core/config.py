"""Configuration loader for 09-judicial-transparency."""

from pathlib import Path
from typing import Any, Dict
import yaml


PACKAGE_ROOT = Path(__file__).resolve().parents[2]


def load_yaml_config(relative_path: str) -> Dict[str, Any]:
    target = PACKAGE_ROOT / relative_path
    if not target.exists():
        raise FileNotFoundError(f"Configuration file not found: {target}")
    with target.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML configuration structure in {target}")
    return data


def get_all_configs() -> Dict[str, Dict[str, Any]]:
    return {
        "transparency": load_yaml_config("config/transparency.yaml"),
        "publication": load_yaml_config("config/publication.yaml"),
        "privacy": load_yaml_config("config/privacy.yaml"),
        "dashboard": load_yaml_config("config/dashboard.yaml"),
    }
