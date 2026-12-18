"""Alle Prompt-Texte des Dienstes liegen in `kcteam/curriculum_prompts/*.md`, nicht im Code.

* Rollen-Prompts: `<rolle>.md` und `_common.md` (ganze Dateien, vom Agenten beim Start gelesen).
* Aufträge, Rahmen und Rückmeldungen: `aufgaben.md`, `rahmen.md`, `lektion.md` — Abschnitte
  `## NAME` mit `{platzhaltern}`. Der Code ruft `p("aufgaben.md", "NAME", platzhalter=wert)`.
  Nur angegebene Platzhalter werden ersetzt; alles andere (auch JSON-Klammern) bleibt stehen.

Überschreiben ohne Codeänderung: liegt unter `$KCTEAM_PROMPTS_DIR` eine Datei gleichen Namens,
ersetzen ihre Abschnitte die mitgelieferten (der Rest kommt aus der mitgelieferten Datei). Die
Dateien werden nach Änderungszeit neu gelesen.
"""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path

log = logging.getLogger("kcteam.prompttexte")

PROMPT_DIR = Path(__file__).parent / "curriculum_prompts"
_cache: dict[str, tuple[int, dict[str, str]]] = {}
_PLATZHALTER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _eigene_dir() -> Path | None:
    roh = os.environ.get("KCTEAM_PROMPTS_DIR", "").strip()
    return Path(roh) if roh else None


def _lesen(datei: Path) -> dict[str, str]:
    text = re.sub(r"<!--.*?-->", "", datei.read_text(encoding="utf-8"), flags=re.S)
    aus: dict[str, str] = {}
    name, zeilen = None, []
    for zeile in text.splitlines():
        if zeile.startswith("## ") and zeile[3:].strip().replace("_", "").isalnum() \
                and zeile[3:].strip().upper() == zeile[3:].strip():
            if name:
                aus[name] = "\n".join(zeilen).strip("\n")
            name, zeilen = zeile[3:].strip(), []
        elif name is not None:
            zeilen.append(zeile)
    if name:
        aus[name] = "\n".join(zeilen).strip("\n")
    return aus


def _datei(pfad: Path) -> dict[str, str]:
    try:
        stand = pfad.stat().st_mtime_ns
    except OSError:
        return {}
    gemerkt = _cache.get(str(pfad))
    if gemerkt and gemerkt[0] == stand:
        return gemerkt[1]
    try:
        inhalt = _lesen(pfad)
    except (OSError, UnicodeDecodeError) as exc:
        log.warning("Prompt-Datei %s nicht lesbar (%s)", pfad, type(exc).__name__)
        return {}
    _cache[str(pfad)] = (stand, inhalt)
    return inhalt


def abschnitte(datei: str) -> dict[str, str]:
    aus = dict(_datei(PROMPT_DIR / datei))
    eigene = _eigene_dir()
    if eigene:
        aus.update(_datei(eigene / datei))
    return aus


def p(datei: str, name: str, **werte) -> str:
    """Abschnitt `name` aus `datei` mit gefüllten Platzhaltern. Fehlt er: KeyError."""
    vorlage = abschnitte(datei)[name]
    return _PLATZHALTER.sub(
        lambda m: str(werte[m.group(1)]) if m.group(1) in werte else m.group(0), vorlage)


def ganze_datei(name: str) -> str:
    """Eine Rollen-Datei im Ganzen (mit Überschreibung aus `$KCTEAM_PROMPTS_DIR`)."""
    eigene = _eigene_dir()
    if eigene and (eigene / name).is_file():
        return (eigene / name).read_text(encoding="utf-8")
    return (PROMPT_DIR / name).read_text(encoding="utf-8")
