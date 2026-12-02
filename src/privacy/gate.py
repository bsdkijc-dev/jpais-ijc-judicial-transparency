"""Automated Privacy & Neutrality Gate (preliminary control; human review mandatory)."""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List

from src.core.config import load_yaml_config


NIK_RE = re.compile(r"\b\d{16}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+62|62|0)8[1-9][0-9]{6,10}\b")


@dataclass
class PrivacyScanResult:
    passed: bool
    findings: List[str] = field(default_factory=list)
    preliminary_notice: str = "Automated privacy screening is preliminary and does not replace human review."


class PrivacyGate:
    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        cfg = (config or load_yaml_config("config/privacy.yaml")).get("privacy", {})
        self.restricted_fields = {f.lower() for f in cfg.get("restricted_field_names", [])}
        self.minor_keywords = [k.lower() for k in cfg.get("minor_protection_keywords", [])]
        self.neutrality_phrases = [p.lower() for p in cfg.get("neutrality_prohibited_phrases", [])]

    def scan_record(self, payload: Dict[str, Any]) -> PrivacyScanResult:
        findings: List[str] = []

        def _walk(obj: Any, path: str = "") -> None:
            if isinstance(obj, dict):
                for k, v in obj.items():
                    key_lower = str(k).lower()
                    if key_lower in self.restricted_fields and v not in (None, "", []):
                        findings.append(f"Restricted field leakage at '{path}{k}'")
                    _walk(v, f"{path}{k}.")
            elif isinstance(obj, list):
                for idx, item in enumerate(obj):
                    _walk(item, f"{path}[{idx}].")
            elif isinstance(obj, str):
                text_lower = obj.lower()
                if NIK_RE.search(obj):
                    findings.append(f"Potential 16-digit NIK detected at '{path.rstrip('.')}'")
                if EMAIL_RE.search(obj):
                    findings.append(f"Potential email address detected at '{path.rstrip('.')}'")
                if PHONE_RE.search(obj):
                    findings.append(f"Potential phone number detected at '{path.rstrip('.')}'")
                for kw in self.minor_keywords:
                    if kw in text_lower:
                        findings.append(f"Minor/vulnerable-person protection keyword '{kw}' at '{path.rstrip('.')}'")
                for phrase in self.neutrality_phrases:
                    if phrase in text_lower:
                        findings.append(f"Neutrality violation phrase '{phrase}' at '{path.rstrip('.')}'")

        _walk(payload)
        return PrivacyScanResult(passed=len(findings) == 0, findings=findings)
