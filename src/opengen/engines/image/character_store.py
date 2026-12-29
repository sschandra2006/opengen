"""Local CharacterProfileStore (open-source Soul-ID parity for consistent character generation)."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

from opengen.config import settings


@dataclass
class CharacterProfile:
    id: str
    name: str
    trigger_tokens: str
    lora_name: Optional[str] = None
    lora_strength: float = 0.75
    ip_adapter_weight: float = 0.65
    reference_images: List[str] = field(default_factory=list)
    negative_tokens: str = ""


class CharacterProfileStore:
    """JSON-backed local store for reusable character identities, LoRAs, and reference images."""

    def __init__(self, store_dir: Optional[Path] = None) -> None:
        self.store_dir = Path(store_dir or (settings.DATA_DIR / "characters")).resolve()

    def _path(self, profile_id: str) -> Path:
        safe = "".join(ch for ch in profile_id if ch.isalnum() or ch in ("_", "-"))
        if not safe:
            raise ValueError("Invalid character profile id")
        return self.store_dir / f"{safe}.json"

    def save(self, profile: CharacterProfile) -> Path:
        self.store_dir.mkdir(parents=True, exist_ok=True)
        path = self._path(profile.id)
        path.write_text(json.dumps(asdict(profile), indent=2), encoding="utf-8")
        return path

    def get(self, profile_id: str) -> Optional[CharacterProfile]:
        path = self._path(profile_id)
        if not path.exists():
            return None
        return CharacterProfile(**json.loads(path.read_text(encoding="utf-8")))

    def list_all(self) -> List[CharacterProfile]:
        if not self.store_dir.exists():
            return []
        out: List[CharacterProfile] = []
        for fp in sorted(self.store_dir.glob("*.json")):
            try:
                out.append(CharacterProfile(**json.loads(fp.read_text(encoding="utf-8"))))
            except Exception:
                continue
        return out
