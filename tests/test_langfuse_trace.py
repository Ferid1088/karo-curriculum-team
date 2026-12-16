"""Langfuse-Beobachtung der Modellaufrufe: aus ohne Schlüssel, ein Trace je Auftrag."""
import json

from kcteam import langfuse_trace as lf


def _span(**kw):
    werte = dict(role="lektionsautor", provider="apimaster", model="deepseek-v4-pro",
                 system="SYS", prompt="Aufgabe", text='{"ok": true}', tokens_in=100,
                 tokens_out=20, dauer_ms=1500, ok=True, fehler=None,
                 entity_id="EXP-222", run_id=7, versuch=0, inhalte=True)
    werte.update(kw)
    return lf.span(**werte)


def _w(sp):
    return {a["key"]: next(iter(a["value"].values())) for a in sp["attributes"]}


def test_ohne_schluessel_ist_alles_aus(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    while not lf._QUEUE.empty():
        lf._QUEUE.get_nowait()
    lf.melden(role="x", provider="p", model="m", system="", prompt="", text="",
              tokens_in=0, tokens_out=0, dauer_ms=1, ok=True, fehler=None,
              entity_id="EXP-1", run_id=1, versuch=0)
    assert not lf.aktiv() and lf._QUEUE.empty()
    assert lf.senden([{}]) is False


def test_gleicher_auftrag_gleicher_trace_anderer_auftrag_anderer():
    a, b = _span(), _span(versuch=1)
    c = _span(entity_id="EXP-223")
    assert a["traceId"] == b["traceId"] != c["traceId"]
    assert len(a["traceId"]) == 32 and len(a["spanId"]) == 16
    assert a["spanId"] != b["spanId"]


def test_attribute_inhalt_und_fehler():
    w = _w(_span())
    assert w["langfuse.observation.type"] == "generation"
    assert w["langfuse.observation.model.name"] == "deepseek-v4-pro"
    assert json.loads(w["langfuse.observation.usage_details"]) == {"input": 100, "output": 20}
    assert w["langfuse.observation.output"] == '{"ok": true}'
    assert [m["role"] for m in json.loads(w["langfuse.observation.input"])] == ["system", "user"]
    assert w["langfuse.session.id"] == "lauf-7" and w["langfuse.trace.name"] == "EXP-222"
    ohne = _w(_span(inhalte=False))
    assert "langfuse.observation.input" not in ohne and "langfuse.observation.output" not in ohne
    fehler = _span(ok=False, fehler="APIMaster 403: Insufficient balance")
    assert fehler["status"]["code"] == 2
    assert _w(fehler)["langfuse.observation.level"] == "ERROR"


def test_aktiv_reiht_ein_und_unerreichbares_ziel_stoert_nicht(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    monkeypatch.setattr(lf, "_starten", lambda: None)
    while not lf._QUEUE.empty():
        lf._QUEUE.get_nowait()
    lf.melden(role="x", provider="p", model="m", system="s", prompt="p", text="t",
              tokens_in=1, tokens_out=1, dauer_ms=5, ok=True, fehler=None,
              entity_id="EXP-9", run_id=1, versuch=0)
    assert lf._QUEUE.qsize() == 1
    monkeypatch.setattr("urllib.request.urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    assert lf.senden([lf._QUEUE.get_nowait()]) is False
