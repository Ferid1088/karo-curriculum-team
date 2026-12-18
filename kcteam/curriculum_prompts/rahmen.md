<!-- Rahmen jedes Modellaufrufs (kcteam/agents.py): Auftrag, Rückmeldung, ungültige Antwort, Kopfzeilen der Systemteile. -->

## AUFTRAG_RAHMEN
## Auftrag
{task}

## Daten
```json
{daten}
```

## RUECKMELDUNG
## Rückmeldung, die du vollständig umsetzen musst
{feedback}

Gib das vollständige, überarbeitete JSON-Objekt zurück.

## UNGUELTIG
## Deine letzte Antwort war ungültig
{fehler}
Antworte nur mit gültigem JSON nach Schema.

## ABGESCHNITTEN
Die Antwort wurde wegen Längenbegrenzung abgeschnitten. Antworte kompakter: weniger und kürzere Aufgaben, keine unnötigen Felder.

## KARO_SPEC_KOPF
## Kontext: Karo-Spezifikation (Auszug)
{spec}

## VISUAL_BEISPIELE
## Beispiele für Katalog-Darstellungen (Format-Orientierung)
```json
{beispiele}
```

## SCHEMA_ANTWORT
## JSON-Schema deiner Antwort
```json
{schema}
```
