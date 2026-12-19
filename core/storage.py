"""Desar el perfil i les carteres de l'usuari.

* Executant l'app al teu ordinador, es desen en un fitxer JSON (dades_usuari/carteralab.json) i hi són la
  propera vegada que obris l'app.
* A la versió publicada al núvol (Streamlit Community Cloud) el disc és compartit entre tots els visitants i
  s'esborra quan l'app es reinicia: allà NO es desa res al servidor (seria visible per a altres persones).
  Les carteres viuen a la sessió i es poden descarregar i tornar a pujar com a fitxer.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "dades_usuari" / "carteralab.json"


def on_cloud() -> bool:
    return Path("/mount/src").exists() or os.environ.get("CARTERALAB_CLOUD") == "1"


def empty() -> dict:
    return {"profile": {}, "portfolios": []}


def load() -> dict:
    if on_cloud() or not FILE.exists():
        return empty()
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        return parse(data)
    except (OSError, ValueError):
        return empty()


def save(data: dict) -> bool:
    if on_cloud():
        return False
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(dumps(data), encoding="utf-8")
    return True


def dumps(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def parse(data) -> dict:
    """Valida un fitxer pujat per l'usuari."""
    if isinstance(data, (str, bytes)):
        data = json.loads(data)
    if not isinstance(data, dict):
        raise ValueError("El fitxer no té el format de CarteraLab")
    out = empty()
    out["profile"] = data.get("profile") if isinstance(data.get("profile"), dict) else {}
    for p in data.get("portfolios") or []:
        if isinstance(p, dict) and isinstance(p.get("weights"), dict) and p.get("name"):
            out["portfolios"].append(p)
    return out
