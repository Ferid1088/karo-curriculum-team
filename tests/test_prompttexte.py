"""Prompts liegen in kcteam/curriculum_prompts/*.md — jeder Verweis im Code muss dort ankommen."""
import ast
import pathlib
import re

PKG = pathlib.Path(__file__).resolve().parent.parent / "kcteam"
DIR = PKG / "curriculum_prompts"


def _abschnitte(datei):
    text = re.sub(r"<!--.*?-->", "", datei.read_text(encoding="utf-8"), flags=re.S)
    return {z[3:].strip() for z in text.splitlines()
            if z.startswith("## ") and z[3:].strip().upper() == z[3:].strip()}


def _verweise():
    for py in PKG.rglob("*.py"):
        for n in ast.walk(ast.parse(py.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_p" and len(n.args) >= 2
                    and all(isinstance(a, ast.Constant) for a in n.args[:2])):
                yield py.name, n.args[0].value, n.args[1].value


def test_jeder_verweis_hat_einen_abschnitt():
    fehlt = [f"{py}: {d}#{n}" for py, d, n in _verweise()
             if not (DIR / d).is_file() or n not in _abschnitte(DIR / d)]
    assert not fehlt, "\n".join(fehlt)
    assert len(list(_verweise())) >= 25


def test_kein_auftragsrahmen_mehr_im_code():
    for py in PKG.glob("*.py"):
        text = py.read_text(encoding="utf-8")
        assert "## Rückmeldung, die du" not in text, py.name
        assert "Gib das vollständige, überarbeitete" not in text, py.name


def test_eigene_fassung_ueberschreibt_einen_abschnitt(tmp_path, monkeypatch):
    from kcteam import prompttexte
    original = prompttexte.p("aufgaben.md", "KRITIKER", bid="B1")
    (tmp_path / "aufgaben.md").write_text("## KRITIKER\nEigen {bid}\n", encoding="utf-8")
    monkeypatch.setenv("KCTEAM_PROMPTS_DIR", str(tmp_path))
    assert prompttexte.p("aufgaben.md", "KRITIKER", bid="B1") == "Eigen B1"
    assert prompttexte.p("aufgaben.md", "ZUORDNEN").startswith("Ordne")     # Rest aus der Mitgelieferten
    monkeypatch.delenv("KCTEAM_PROMPTS_DIR")
    assert prompttexte.p("aufgaben.md", "KRITIKER", bid="B1") == original


def test_auftragsrahmen_ist_wie_vorher():
    from kcteam import prompttexte as t
    assert t.p("rahmen.md", "AUFTRAG_RAHMEN", task="T", daten="{}") == "## Auftrag\nT\n\n## Daten\n```json\n{}\n```"
    assert t.p("rahmen.md", "RUECKMELDUNG", feedback="F").startswith("## Rückmeldung, die du vollständig umsetzen musst\nF")
    assert t.p("aufgaben.md", "THEMENLANDKARTE", subject="Mathe", von=1, bis=4, code="MA") == \
        "Erstelle die Themenlandkarte für das Fach „Mathe“, Klassen 1 bis 4. Verwende das Fachkürzel MA."
