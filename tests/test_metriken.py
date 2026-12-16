"""Metriken: Prometheus-Text aus der Datenbank, nur Zahlen — kein Datenbankserver nötig."""
from kcteam import metriken


class FakeDB:
    def __init__(self, kaputt=False):
        self.kaputt = kaputt

    def one(self, sql, params=None):
        if self.kaputt:
            raise RuntimeError("down")
        return {"ok": 1, "s": 42}

    def query(self, sql, params=None):
        if "agent_calls" in sql:
            return [{"role": "lektionsautor", "provider": "apimaster",
                     "model": "deepseek-v4-pro", "ok": True, "n": 3,
                     "tin": 3000, "tout": 900, "ms": 4500}]
        if "topic_requests" in sql:
            return [{"status": "queued", "n": 2}]
        return [{"status": "open", "n": 1}]


def test_render_enthaelt_betriebszahlen():
    t = metriken.render(FakeDB())
    assert "kcteam_up 1" in t
    assert 'kcteam_requests{status="queued"} 2' in t
    assert "kcteam_requests_oldest_queued_seconds 42" in t
    assert ('kcteam_llm_tokens_in_total{role="lektionsautor",provider="apimaster",'
            'model="deepseek-v4-pro",ok="true"} 3000') in t
    assert 'kcteam_llm_duration_seconds_total{role="lektionsautor"' in t and "4.5" in t


def test_render_bei_toter_datenbank_meldet_down_statt_zu_werfen():
    assert metriken.render(FakeDB(kaputt=True)).strip().endswith("kcteam_up 0")
