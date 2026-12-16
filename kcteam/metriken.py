"""Metriken im Prometheus-Textformat (`GET /metrics` der API) — ohne Zusatzpaket.

Alles kommt beim Abruf aus der Datenbank, nicht aus Zählern im Speicher: die
API läuft mit mehreren Prozessen, der Agent in einem eigenen Container, und
nur die Datenbank sieht beide. Gelesen wird `curriculum.agent_calls` (jeder
Modellaufruf), `topic_requests` (Bestellungen), `runs` und `human_queue`.

Es stehen nur Zahlen und technische Bezeichner darin (Rolle, Modell, Status) —
keine Themen, keine Prompts, keine Antworten.
"""
from __future__ import annotations

import logging

log = logging.getLogger("kcteam.metriken")


def _l(wert) -> str:
    return (str(wert if wert is not None else "").replace("\\", "\\\\")
            .replace('"', '\\"').replace("\n", " "))


def _zeile(name: str, labels: dict, wert) -> str:
    teile = ",".join(f'{k}="{_l(v)}"' for k, v in labels.items())
    return f"{name}{{{teile}}} {wert}" if teile else f"{name} {wert}"


def _kopf(z: list, name: str, art: str, hilfe: str) -> None:
    z.append(f"# HELP {name} {hilfe}")
    z.append(f"# TYPE {name} {art}")


def render(db) -> str:
    z: list[str] = []
    _kopf(z, "kcteam_up", "gauge", "Die API läuft und erreicht die Datenbank")
    try:
        db.one("SELECT 1 AS ok")
        z.append("kcteam_up 1")
    except Exception:  # noqa: BLE001
        z.append("kcteam_up 0")
        return "\n".join(z) + "\n"

    try:
        _kopf(z, "kcteam_requests", "gauge", "Bestellungen je Status")
        for r in db.query("SELECT status, COUNT(*) AS n FROM curriculum.topic_requests GROUP BY status"):
            z.append(_zeile("kcteam_requests", {"status": r["status"]}, r["n"]))

        _kopf(z, "kcteam_requests_oldest_queued_seconds", "gauge",
              "Alter der ältesten wartenden Bestellung")
        r = db.one("""SELECT COALESCE(EXTRACT(EPOCH FROM now() - MIN(created_at)), 0)::bigint AS s
                      FROM curriculum.topic_requests WHERE status='queued'""")
        z.append(f"kcteam_requests_oldest_queued_seconds {int(r['s'] if r else 0)}")

        _kopf(z, "kcteam_runs", "gauge", "Läufe je Status")
        for r in db.query("SELECT status, COUNT(*) AS n FROM curriculum.runs GROUP BY status"):
            z.append(_zeile("kcteam_runs", {"status": r["status"]}, r["n"]))

        _kopf(z, "kcteam_human_queue", "gauge", "Aufgaben für Menschen je Status")
        for r in db.query("SELECT status, COUNT(*) AS n FROM curriculum.human_queue GROUP BY status"):
            z.append(_zeile("kcteam_human_queue", {"status": r["status"]}, r["n"]))

        aufrufe = db.query("""SELECT role, provider, COALESCE(model,'') AS model, ok,
                                     COUNT(*) AS n,
                                     COALESCE(SUM(input_tokens),0) AS tin,
                                     COALESCE(SUM(output_tokens),0) AS tout,
                                     COALESCE(SUM(duration_ms),0) AS ms
                              FROM curriculum.agent_calls
                              GROUP BY role, provider, model, ok""")
        for name, hilfe, feld, skal in (
                ("kcteam_llm_calls_total", "Modellaufrufe", "n", 1),
                ("kcteam_llm_tokens_in_total", "Eingabe-Tokens", "tin", 1),
                ("kcteam_llm_tokens_out_total", "Ausgabe-Tokens", "tout", 1),
                ("kcteam_llm_duration_seconds_total", "Summe der Aufrufdauer", "ms", 0.001)):
            _kopf(z, name, "counter", hilfe)
            for r in aufrufe:
                z.append(_zeile(name, {"role": r["role"], "provider": r["provider"],
                                       "model": r["model"],
                                       "ok": "true" if r["ok"] else "false"},
                                round(float(r[feld]) * skal, 6)))
    except Exception:  # noqa: BLE001 - Rest trotzdem ausliefern
        log.debug("Betriebsmetriken nicht lesbar", exc_info=True)
        _kopf(z, "kcteam_metrics_db_error", "gauge", "Abfrage für Metriken fehlgeschlagen")
        z.append("kcteam_metrics_db_error 1")
    return "\n".join(z) + "\n"
