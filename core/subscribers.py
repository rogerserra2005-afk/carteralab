"""Llista de correus de les persones que volen rebre novetats de CarteraLab.

On es desen:
* A l'ordinador: dades_usuari/subscriptors.csv (aquesta carpeta no es puja mai a GitHub).
* Al núvol: el disc de Streamlit Cloud s'esborra i és compartit, per això els correus s'envien a un full de
  càlcul de Google del propietari de l'app a través d'un petit script (Google Apps Script). L'adreça de l'script
  va als «Secrets» de l'app (clau SUBSCRIBE_URL) i no es publica mai al codi.

Només es desa el correu si la persona marca la casella de consentiment (RGPD i LSSI: per enviar correus
promocionals cal un consentiment explícit, i s'ha de poder demanar la baixa).
"""
from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

FILE = Path(__file__).resolve().parent.parent / "dades_usuari" / "subscriptors.csv"
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def valid(email: str) -> bool:
    return bool(EMAIL_RE.match(email.strip()))


def subscribe(email: str, name: str = "", profile: str = "", url: str | None = None,
              local: bool = True) -> tuple[bool, str]:
    """Desa el correu. Retorna (ha anat bé, missatge)."""
    email = email.strip().lower()
    if not valid(email):
        return False, "Aquest correu no sembla vàlid."
    row = {"data": datetime.now(timezone.utc).isoformat(timespec="seconds"), "correu": email,
           "nom": name.strip(), "perfil": profile, "consentiment": "sí"}
    if url:
        try:
            r = requests.post(url, json=row, timeout=15)
            r.raise_for_status()
            if r.text.strip() != "ok":
                return False, "No s'ha pogut desar el correu. Revisa'l i torna-ho a provar."
            return True, "Fet! T'avisarem de les novetats."
        except requests.RequestException:
            return False, "Ara mateix no s'ha pogut desar. Torna-ho a provar d'aquí a una estona."
    if not local:
        return False, "La subscripció encara no està activada en aquesta versió."
    FILE.parent.mkdir(parents=True, exist_ok=True)
    known = set()
    if FILE.exists():
        with FILE.open(encoding="utf-8") as f:
            known = {r["correu"] for r in csv.DictReader(f)}
    if email in known:
        return True, "Ja hi eres! No cal fer res més."
    new = not FILE.exists()
    with FILE.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return True, "Fet! T'avisarem de les novetats."


PROFILES = FILE.parent / "perfils.csv"
PROFILE_COLS = ["data", "nom", "horitzo", "reaccio", "objectiu", "experiencia", "perfil", "broker", "import",
                "correu_deixat"]


def log_profile(p: dict, url: str | None = None, local: bool = True) -> bool:
    """Registra un perfil desat (per mesurar quants usuaris deixen el correu). No avisa l'usuari si falla."""
    row = {"tipus": "perfil", "data": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "nom": str(p.get("name") or "").strip()[:60], "horitzo": p.get("horizon"), "reaccio": p.get("reaction"),
           "objectiu": p.get("goal"), "experiencia": p.get("experience"), "perfil": p.get("risk"),
           "broker": p.get("broker"), "import": p.get("initial"),
           "correu_deixat": "sí" if p.get("newsletter") else "no"}
    if url:
        try:
            r = requests.post(url, json=row, timeout=15)
            return r.ok and r.text.strip() == "ok"
        except requests.RequestException:
            return False
    if not local:
        return False
    PROFILES.parent.mkdir(parents=True, exist_ok=True)
    new = not PROFILES.exists()
    with PROFILES.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PROFILE_COLS)
        if new:
            w.writeheader()
        w.writerow({k: row[k] for k in PROFILE_COLS})
    return True
