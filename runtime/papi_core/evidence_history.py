"""Journal local append-only à chaîne de hachage pour observations commerciales.

Ce journal est un contrôle d'intégrité détectant les altérations ; il ne fournit
ni signature d'auteur, ni verrouillage multi-processus, ni stockage distant.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any

from papi_core.commercial_evidence import validate_evidence

GENESIS = "0" * 64


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _entry_hash(sequence: int, previous_hash: str, record: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical({
        "sequence": sequence,
        "previous_hash": previous_hash,
        "record": record,
    })).hexdigest()


def verify_history(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    """Lit et vérifie l'intégralité du journal ; refuse toute ligne altérée."""
    target = Path(path)
    if not target.exists():
        return []
    if target.is_symlink() or not target.is_file():
        raise ValueError("Le journal doit être un fichier régulier.")
    raw = target.read_bytes()
    if raw and not raw.endswith(b"\n"):
        raise ValueError("Journal incomplet : dernière entrée non terminée.")
    entries: list[dict[str, Any]] = []
    previous = GENESIS
    for expected_sequence, line in enumerate(raw.splitlines(), start=1):
        try:
            entry = json.loads(line)
            if not isinstance(entry, dict) or set(entry) != {"sequence", "previous_hash", "record", "entry_hash"}:
                raise ValueError
            record = entry["record"]
            if not isinstance(record, dict) or validate_evidence(record):
                raise ValueError
            if entry["sequence"] != expected_sequence or entry["previous_hash"] != previous:
                raise ValueError
            calculated = _entry_hash(expected_sequence, previous, record)
            if not isinstance(entry["entry_hash"], str) or entry["entry_hash"] != calculated:
                raise ValueError
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            raise ValueError("Journal invalide ou altéré.") from exc
        entries.append(entry)
        previous = calculated
    return entries


def append_observation(path: str | os.PathLike[str], record: dict[str, Any]) -> dict[str, Any]:
    """Ajoute une observation validée. Usage mono-rédacteur uniquement."""
    errors = validate_evidence(record)
    if errors:
        raise ValueError("Observation commerciale invalide.")
    target = Path(path)
    if target.exists() and (target.is_symlink() or not target.is_file()):
        raise ValueError("Le journal doit être un fichier régulier.")
    entries = verify_history(target)
    if any(item["record"]["evidence_id"] == record["evidence_id"] for item in entries):
        raise ValueError("Identifiant d'observation déjà utilisé.")
    sequence = len(entries) + 1
    previous = entries[-1]["entry_hash"] if entries else GENESIS
    entry = {
        "sequence": sequence,
        "previous_hash": previous,
        "record": record,
        "entry_hash": _entry_hash(sequence, previous, record),
    }
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(target, flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("Le journal doit être un fichier régulier.")
        payload = _canonical(entry) + b"\n"
        written = os.write(descriptor, payload)
        if written != len(payload):
            raise OSError("Écriture partielle du journal.")
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return entry
