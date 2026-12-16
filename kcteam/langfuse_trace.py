"""Langfuse: jeden Modellaufruf des Curriculum-Dienstes beobachten.

Aus, solange `LANGFUSE_PUBLIC_KEY` und `LANGFUSE_SECRET_KEY` fehlen — dann
passiert nichts, auch kein Netzwerkzugriff. Jeder Aufruf wird zu einer
„Generation“ (OpenTelemetry-Span, `POST {host}/api/public/otel/v1/traces`).
Alle Aufrufe zu demselben Auftrag (`entity_id`, z. B. `EXP-222`) teilen einen
Trace — so sieht man pro Lektion, was sie an Aufrufen, Tokens und Fehlern
gekostet hat. Als Sitzung gilt der Lauf (`run_id`).

* Prompt und Antwort gehen nur mit, wenn `KCTEAM_LANGFUSE_CONTENT` nicht
  `false` ist. Dieser Dienst verarbeitet Lehrplaninhalte, keine Daten von
  Kindern; Karos Anfragen enthalten nur Fach, Klasse und Thema.
* Der Versand läuft in einem Hintergrund-Thread, blockiert nie einen Aufruf
  und wirft nie: ein nicht erreichbares Langfuse darf keinen Auftrag stören.
* Host: `LANGFUSE_HOST` (Standard EU: https://cloud.langfuse.com).
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import queue
import threading
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

log = logging.getLogger("kcteam.langfuse")

_QUEUE: "queue.Queue[dict]" = queue.Queue(maxsize=1000)
_thread: threading.Thread | None = None
_lock = threading.Lock()
_gewarnt = False


def _schluessel() -> tuple[str, str] | None:
    pub = os.environ.get("LANGFUSE_PUBLIC_KEY", "").strip()
    sec = os.environ.get("LANGFUSE_SECRET_KEY", "").strip()
    return (pub, sec) if pub and sec else None


def aktiv() -> bool:
    return _schluessel() is not None


def _mit_inhalt() -> bool:
    return os.environ.get("KCTEAM_LANGFUSE_CONTENT", "true").strip().lower() \
        not in ("0", "false", "nein", "no")


def _attr(key: str, wert) -> dict:
    if isinstance(wert, bool):
        return {"key": key, "value": {"boolValue": wert}}
    if isinstance(wert, int):
        return {"key": key, "value": {"intValue": str(wert)}}
    return {"key": key, "value": {"stringValue": str(wert)}}


def _trace_id(entity_id: str | None, run_id) -> str:
    """Gleicher Auftrag -> gleicher Trace (32 Hex-Zeichen)."""
    basis = f"kcteam:{entity_id or ''}" if entity_id else f"kcteam-run:{run_id}"
    return hashlib.md5(basis.encode()).hexdigest()


def span(*, role: str, provider: str, model: str, system: str, prompt: str,
         text: str, tokens_in: int, tokens_out: int, dauer_ms: int, ok: bool,
         fehler: str | None, entity_id: str | None, run_id, versuch: int | None,
         inhalte: bool) -> dict:
    ende = datetime.now(timezone.utc)
    start = ende - timedelta(milliseconds=max(0, int(dauer_ms)))
    attrs = [
        _attr("langfuse.observation.type", "generation"),
        _attr("langfuse.trace.name", entity_id or f"lauf-{run_id}"),
        _attr("langfuse.session.id", f"lauf-{run_id}"),
        _attr("langfuse.observation.model.name", model or ""),
        _attr("gen_ai.request.model", model or ""),
        _attr("langfuse.observation.level", "DEFAULT" if ok else "ERROR"),
        _attr("langfuse.observation.usage_details", json.dumps(
            {"input": int(tokens_in or 0), "output": int(tokens_out or 0)})),
        _attr("langfuse.observation.metadata.rolle", role),
        _attr("langfuse.observation.metadata.anbieter", provider),
        _attr("langfuse.trace.tags", json.dumps(["kcteam", provider, role])),
    ]
    if entity_id:
        attrs.append(_attr("langfuse.observation.metadata.entity_id", entity_id))
    if versuch is not None:
        attrs.append(_attr("langfuse.observation.metadata.versuch", int(versuch)))
    if fehler:
        attrs.append(_attr("langfuse.observation.status_message", fehler[:500]))
    if inhalte:
        attrs.append(_attr("langfuse.observation.input", json.dumps(
            [{"role": "system", "content": system},
             {"role": "user", "content": prompt}], ensure_ascii=False)))
        attrs.append(_attr("langfuse.observation.output", text or ""))
    return {
        "traceId": _trace_id(entity_id, run_id), "spanId": uuid.uuid4().hex[:16],
        "name": role, "kind": 1,
        "startTimeUnixNano": str(int(start.timestamp() * 1e9)),
        "endTimeUnixNano": str(int(ende.timestamp() * 1e9)),
        "attributes": attrs,
        "status": {"code": 1 if ok else 2, "message": (fehler or "")[:200]},
    }


def melden(**felder) -> None:
    """Reiht einen Modellaufruf ein. Wirft nie."""
    try:
        if not aktiv():
            return
        _QUEUE.put_nowait(span(inhalte=_mit_inhalt(), **felder))
        _starten()
    except queue.Full:       # lieber Daten verlieren als den Dienst bremsen
        return
    except Exception:        # noqa: BLE001 - Beobachtung darf nie stören
        log.debug("Langfuse-Meldung übersprungen", exc_info=True)


def _starten() -> None:
    global _thread
    with _lock:
        if _thread is None or not _thread.is_alive():
            _thread = threading.Thread(target=_schleife, name="langfuse", daemon=True)
            _thread.start()


def _schleife() -> None:
    while True:
        batch = [_QUEUE.get()]
        try:
            while len(batch) < 50:
                batch.append(_QUEUE.get(timeout=1.0))
        except queue.Empty:
            pass
        senden(batch)


def senden(batch: list[dict]) -> bool:
    global _gewarnt
    schluessel = _schluessel()
    if not schluessel:
        return False
    host = (os.environ.get("LANGFUSE_HOST") or "https://cloud.langfuse.com").rstrip("/")
    auth = base64.b64encode(f"{schluessel[0]}:{schluessel[1]}".encode()).decode()
    req = urllib.request.Request(
        f"{host}/api/public/otel/v1/traces",
        data=json.dumps({"resourceSpans": [{
            "resource": {"attributes": [_attr("service.name", "kcteam")]},
            "scopeSpans": [{"scope": {"name": "kcteam"}, "spans": batch}],
        }]}, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Basic {auth}",
                 "Content-Type": "application/json",
                 "x-langfuse-ingestion-version": "4"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:   # noqa: S310
            r.read()
        return True
    except Exception as exc:  # noqa: BLE001
        if not _gewarnt:
            _gewarnt = True
            log.warning("Langfuse nicht erreichbar (%s) — Beobachtung läuft still weiter",
                        type(exc).__name__)
        return False
