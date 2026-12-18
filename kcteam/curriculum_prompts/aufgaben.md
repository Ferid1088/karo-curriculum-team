<!-- Aufträge an die Rollen (kcteam/pipeline.py, ondemand.py, factory.py). Platzhalter in {geschweiften Klammern}. -->

## INSPEKTOR_PRUEFEN
Prüfe den folgenden Inhalt (Station: {stage}) für Kinder der Klassenstufe {grade_hint}. Prüfe jedes Feld. Entscheide approved oder rejected und begründe jeden Befund mit Fundstelle und Auflage. Fundstellen relativ zu 'inhalt' angeben (z. B. anchor_items[1].prompt).

## INSPEKTOR_TEIL
 (Teil {nummer} von {anzahl} derselben Prüfung)

## THEMENLANDKARTE
Erstelle die Themenlandkarte für das Fach „{subject}“, Klassen {von} bis {bis}. Verwende das Fachkürzel {code}.

## THEMENLANDKARTE_MIT_BLOECKEN
Erstelle die Themenlandkarte für das Fach „{subject}“, Klassen {von} bis {bis}. Verwende das Fachkürzel {code} und behalte die IDs bestehender Blöcke bei.

## KONZEPTE_ZERLEGEN
Zerlege den Themenblock {bid} „{titel}“ in Konzepte mit direkten Voraussetzungen.

## KONZEPTE_UEBERARBEITEN
Überarbeite die Struktur des Themenblocks {bid} gemäß Rückmeldung.

## KONZEPTE_BEHALTEN
 Bereits freigegebene Konzepte (status approved) behalten ID, Titel und Klassenstufen; ergänze oder korrigiere nur Kanten und nicht freigegebene Konzepte.

## KALIBRIEREN
Kalibriere das Konzept {id} für das Zielniveau Klasse {klasse}.

## DIAGNOSTIK
Erstelle Fehlvorstellungen, Diagnose- und Abschlussaufgaben für {id} (Zielniveau Klasse {klasse}).

## VISUALS
Entwirf die visuellen Erklärungen und visuellen Aufgaben für {id} (Zielniveau Klasse {klasse}).

## KRITIKER
Prüfe den Themenblock {bid} fachlich.

## KONZEPT_META
Überarbeite Titel, Beschreibung und Einordnung des Konzepts {cid}.

## ZUORDNEN
Ordne das Thema vom Arbeitsblatt zu (existing / new / out_of_scope).

## PRUEFAUFTRAG_KLASSE
Prüfe die typische curriculare Klasseneinordnung unabhängig von der Profilklasse; bei unklarer oder unplausibler Einordnung keine Freigabe.

## STUFE_BAUEN
Baue die Stufe '{stage}' fuer das Thema '{titel}' ({fach}, Klasse {klasse}).

## FACHKRAFT_HINWEIS
Hinweis einer pädagogischen Fachkraft (verbindlich): {text}
