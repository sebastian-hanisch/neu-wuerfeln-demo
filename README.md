# Neu würfeln, bis es passt – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-neu-wuerfeln-demo.streamlit.app/)**

Demo der Reihe **Probabilistische Methode** (Themenfeld „Zufall als Verfahren“) im Portfolio „Sebastian Hanisch – Operations Research und Machine Learning“.
Gesucht ist eine Belegung, die lauter **Klauseln** erfüllt (jede verlangt: „wenigstens eine dieser Forderungen gilt“). Das Verfahren von Moser und
Tardos würfelt alle Werte und würfelt dann **nur die verletzten Klauseln neu**, bis alle erfüllt sind (Neuziehen, englisch Resampling). Unter der Bedingung
des **Lokalitätslemmas** (englisch Lovász Local Lemma) gibt es eine Lösung; Moser und Tardos sagen darunter auch zu, wie viele Neuziehungen ihr
Verfahren im Mittel höchstens braucht.

Auf der Seite „Ein Weg je Auftrag“ dieser Reihe zählen die Zusagen über alle Gassen zusammen. Hier betrifft die Voraussetzung nur jedes Ereignis und
seine Nachbarn; gezeigt wird das an anderen Aufgaben, nicht an den Gassen. Alle Formeln sind ausgedacht und zufällig erzeugt.

## Warum dieses Problem

**Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?**

Die Seite fragt: Wie viel verspricht die Zusage, ob es sie je nach Form der Bedingung überhaupt gibt, und wo sie endet.

## Kernbotschaft

„Neu würfeln, bis es passt“ hat unter der Bedingung des Lokalitätslemmas eine Zusage für die **mittlere** Zahl der Neuziehungen; die Voraussetzung
betrifft nur jedes Ereignis und seine Nachbarn. Wie viel die Zusage verspricht, und ob es sie überhaupt gibt, hängt an der Form der Bedingung: Auf
den gemessenen Formeln mit k = 5, 7 und 9 und genau 3, 7 bzw. 21 Vorkommen je Variable (m = 600, 1.000, 2.100; je 20 Formeln, je 40 000 Läufe,
zufällige Wahl) liegt sie beim 2,6- bis 2,8-Fachen (x-Form), beim 1,6- bis 1,8-Fachen (kleinstes x) oder beim rund 1,13-Fachen (Konfliktgraph,
kleinstes x) des gemessenen Mittels. **Die Faktoren gelten nur für diese Formeln:** Auf den viermal so großen Formeln mit k = 9 (m = 8.400) liegt
die Schranke mit kleinstem x beim 1,86-Fachen, und am Ring (m = 100) liegt die x-Form beim 2,4- bis 4,0-Fachen. Moser und Tardos sagen selbst (§7),
dass die Schranke von Satz 1.2 bei abhängigen Ereignissen nicht erreicht wird.

## Modell

* **Variablen** werden unabhängig und **fair** gewürfelt (fair heißt hier: beide Werte mit Wahrscheinlichkeit ½). **Klauseln** haben je k verschiedene
  Variablen. **Schlechtes Ereignis:** „Klausel verletzt“, P = p = 2^(−k).
* **Neuwürfeln** (Moser und Tardos, Algorithmus 1.1): alles würfeln; solange eine Klausel verletzt ist, eine verletzte wählen (zufällige Wahl, Liste
  vorwärts, Liste rückwärts) und ihre k Variablen neu würfeln. **Zufallslauf** (Kontrolle): von der gewählten Klausel eine zufällige Variable
  kippen. Ein Schritt ist nicht dieselbe Arbeit: Neuwürfeln zieht k Werte, der Zufallslauf ändert genau einen.
* **Gezogene Werte:** n beim Start plus k je Neuziehung (beim Verwerfen: n je Versuch).
* **Nachbarn:** gemeinsame Variable (Satz 1.2) oder Konfliktgraph (Satz 6.1; nur Klauseln, bei denen eine ein Literal und die andere dessen
  Gegenteil enthält). **Extremal** heißt: Beide Graphen sind gleich, je zwei Nachbarn schließen sich als verletzte aus.
* **Familien:** Ring (m Klauseln zu je 3 Variablen im Kreis; jede teilt eine Variable mit jeder Nachbarin, die dritte ist privat; Vorzeichen an den
  gemeinsamen Variablen entgegengesetzt, halb und halb oder gleich) · k = 3 mit genau 2 Vorkommen (n = 30) · k = 5 mit genau 3 Vorkommen
  (n = 200) · Zufalls-3-SAT · Block (g Klauseln auf denselben 3 Variablen). Die Formeln mit festen Vorkommen entstehen durch Mischen der Plätze
  und Tauschen doppelter Variablen; diese Verteilung ist nicht die Gleichverteilung über alle solchen Formeln.
* Die vollständige Formulierung steht im 📐-Expander der App.

### Drei Fassungen der symmetrischen Bedingung (größtes d bei k = 3 / 5 / 7)

| Fassung | größtes d |
|---|---|
| e-Form | 1 / 10 / 46 |
| x-Form | 2 / 11 / 46 |
| Shearer symmetrisch | 3 / 12 / 47 |

Die e-Form ist e · p · (d+1) ≤ 1, die x-Form p ≤ d^d/(d+1)^(d+1) (dasselbe x = 1/(d+1), ohne e abzuschätzen), Shearer symmetrisch
p < (d−1)^(d−1)/d^d (Guo, Jerrum, Liu, Satz 14). Berechnet in `tests/test_claims.py::test_tabelle_groesstes_d`.

## Methodik

| Verfahren | Rolle |
|---|---|
| Neuwürfeln (Moser und Tardos) | das gezeigte Verfahren |
| alles neu würfeln (Verwerfen, englisch rejection sampling) | Gegenstück; exakt am Ring (2×2-Übertragungsmatrix) und für k = 3 mit 20 Klauseln (Einschluss und Ausschluss), für k = 5 genähert, für Zufalls-3-SAT je Formel nicht gezeigt |
| Zufallslauf (eine Variable kippen) | einfache Zufalls-Kontrolle |
| schrittweise festlegen (derandomisieren, bedingte Erwartung der Zahl verletzter Klauseln) | ohne Zufall; sagt höchstens ⌊m·p⌋ verletzte Klauseln zu. Reihenfolge nach Nummern, Gleichstand „wahr“ (App); gemessen auch Zufallsfolgen und Gleichstand „falsch“ |
| feste Zuordnung (Matching Klausel gegen Variable) | ohne Zufall; löst die Formel, sobald es sie gibt (bei höchstens k Vorkommen immer, Heiratssatz von Hall) |

Alle Zufallszahlen kommen aus SplitMix64 (`nwu_rng.py`, unveränderte Kopie der Portfolio-Vorlage); Startbelegungen werden blockweise mit numpy
gezogen (`nwu_rngvec.py`, Gleichheitstest). Die Messformeln haben die Zufalls-Seeds 5000 bis 5019, die Presets den Zufalls-Seed 1 (vor dem
Rechnen festgelegt, keine Auswahl nach dem Ergebnis). Familien und Größen der Presets sind nach den Messungen gewählt.

## Befunde (gemessen, keine Behauptungen)

„±“ ist ein Standardfehler. „Nicht trennbar“ heißt: Abstand höchstens 2 Standardfehler; das ist nicht „gleich“. Eingefrorene Messreihen stehen in
`data/` und werden mit `tools/nwu_make_data.py --check` neu gerechnet. Belege: `tests/test_claims.py`.

### Wie viel verspricht die Zusage? (zufällige Wahl, je 20 Formeln, je 40 000 Läufe)

| k / Vorkommen | m | d | gemessene Neuziehungen | x-Form (Faktor) | kleinstes x (Faktor) | Konfliktgraph (Faktor) |
|---|---:|---:|---:|---:|---:|---:|
| 5 / 3 | 600 | 10 | 21,190 ± 0,026 | 60,00 (2,83) | 34,71 (1,64) | 23,83 (1,125) |
| 7 / 7 | 1.000 | 42 | 8,575 ± 0,016 | 23,81 (2,78) | 14,20 (1,66) | 9,64 (1,125) |
| 9 / 21 | 2.100 | 180 | 4,493 ± 0,012 | 11,67 (2,60) | 7,94 (1,77) | 5,10 (1,134) |
| 9 / 21 | 8.400 | 180 | 18,045 ± 0,023 | 46,67 (2,59) | 33,56 (1,86) | 20,46 (1,134) |
| 5 / 3 | 120 | 10 | 4,222 ± 0,011 | 12,00 (2,84) | 6,75 (1,60) | 4,74 (1,123) |

* Die Zeile m = 8.400 und die Zeichengröße der Seite (m = 120) gehören nicht zu den Spannen der Kernbotschaft. Hier gilt überall auch die e-Form.
* **Innerhalb der Bedingung passiert wenig:** Die anfangs verletzten Klauseln (fester Erwartungswert m/2^k) sind 88 bis 91 % der gemessenen
  Neuziehungen (alle fünf Zeilen). Als Fehlerprüfung liegen die gemessenen Startzahlen innerhalb von 4 Standardfehlern um m/2^k.
* **Auswahlregel:** In diesen fünf Zeilen lagen alle gepaarten Unterschiede zwischen den drei Regeln bei höchstens 1,7 Standardfehlern.

### Ginge es auch ohne Zufall? (dieselben Formeln, vier Zeilen)

| Formeln | Zuordnung löst | ein Durchgang löst (Nummern; 5 Zufallsfolgen je Formel) | ihm zugesagt | Schritte Zufallslauf / Neuwürfeln |
|---|---|---|---|---|
| 5 / 3 (m = 600) | 20 von 20 | 20 von 20 und 100 von 100 | höchstens 18 | 19,69 / 21,19 |
| 7 / 7 (m = 1.000) | 20 von 20 | 20 von 20 und 100 von 100 | höchstens 7 | 8,05 / 8,57 |
| 9 / 21 (m = 2.100) | unmöglich (m > n) | 20 von 20 und 100 von 100 | höchstens 4 | 4,20 / 4,49 |
| 9 / 21 (m = 8.400) | unmöglich (m > n) | 20 von 20 und 100 von 100 | höchstens 16 | 16,84 / 18,05 |

* Der eine Durchgang löste 80 von 80 dieser Formeln, in der Reihenfolge nach Nummern mit beiden Gleichstandsregeln („wahr“ und „falsch“), dazu
  in 400 Zufallsfolgen; eine Zuordnung löst 40 dieser 80. **Zugesagt ist dem Durchgang die Lösung nicht:** nur höchstens ⌊m·p⌋ verletzte Klauseln.
* **Auch die e-Form allein sagt dem Durchgang die Lösung nicht zu:** Auf einer gebauten Formel mit 243 Klauseln, 973 Variablen (höchstens 3
  Vorkommen, d = 10, e · p · (d+1) = 0,934, Schätzer 7,59) bleibt in einer dazu gebauten Reihenfolge **1 Klausel verletzt** (mit beiden
  Gleichstandsregeln); nach Nummern, in der umgekehrten Baufolge und in 1 000 Zufallsfolgen je Regel gelingt er, die Zuordnung löst sie, Neuwürfeln
  löste 2 000 von 2 000 Läufen mit im Mittel 8,25 ± 0,07 Neuziehungen. Widerlegt ist nicht „ohne Zufall findbar“, sondern „der eine Durchgang gelingt unter der Bedingung“ als allgemeine Aussage.
* **Zufallslauf gegen Neuwürfeln innerhalb der Bedingung:** Der Zufallslauf brauchte im Mittel 6,1 bis 7,1 % weniger Schritte (alle fünf Zeilen,
  gepaart, 48 bis 107 Standardfehler). Ein Schritt ist nicht dieselbe Arbeit: bei m = 600 im Mittel je Lauf 19,7 gegen 53,0 geänderte Werte.
  Allgemein ist das nicht so: Auf dem Block der Seite (die ersten g Muster) braucht der Zufallslauf bei g = 2 bis 7 Klauseln im Erwartungswert
  mehr Schritte als das Neuwürfeln, bei g = 2 exakt 3/8 gegen 1/3; bei g = 1 sind es weniger.
* Neben den n Werten vom Start zog das Neuwürfeln in den vier Zeilen im Mittel rund 40 bis 160 nachgezogene Werte. Laufzeiten gegen den
  Durchgang sind nicht verglichen.
* Am Ring löst ein Durchgang **beweisbar** in jeder Reihenfolge: Jede Klausel hat eine private Variable; ist die Klausel beim Festlegen dieser
  Variablen noch offen, ist der erfüllende Wert echt besser.

### Alles neu würfeln gegen Neuziehen (Ring, entgegengesetzte Vorzeichen, beide Spalten exakt)

| m | Union Bound m·p | P(ein Versuch erfüllt alles) | Versuche im Mittel | Neuziehungen im Mittel |
|---:|---:|---:|---:|---:|
| 8 | 1 | 0,28 | 3,55 | 1,66 |
| 25 | 3,125 | 0,0191 | 52,4 | 5,18 |
| 50 | 6,25 | 3,6 · 10⁻⁴ | 2.745 | 10,36 |
| 100 | 12,5 | 1,3 · 10⁻⁷ | 7.532.356 | 20,71 |

Bei m = 100 sind das 1,5 · 10⁹ gegen 262,1 gezogene Werte, bei m = 8 nur 56,8 gegen 21,0. Der eine Weg wächst exponentiell, der andere linear in
m. Mit gleichen Vorzeichen (m = 100) gelingt ein Versuch mit Wahrscheinlichkeit 9,1 · 10⁻⁶.

Für die anderen Familien ist (1 − p)^m nur eine Näherung. Bei k = 3 mit 2 Vorkommen zählt die App exakt; auf den 20 Messformeln lag der wahre
Anteil beim 0,65- bis 1,20-Fachen der Näherung. Bei k = 5 (n = 200, m = 120) lag der aus je rund einer Million Versuchen gemessene Anteil beim
0,95- bis 1,06-Fachen. Für eine einzelne Zufalls-3-SAT-Formel zeigt die Seite weder Faktor noch Wahrscheinlichkeit.

### Dieselbe Zusage in vier Härtegraden am Ring (m = 100; e-Form e · p · (d+1) = 1,019, also keine Zusage der Faustform)

| Schranke / Messung | entgegengesetzt | halb und halb | gleich |
|---|---:|---:|---:|
| x-Form (x = 1/3) | 50,00 | 50,00 | 50,00 |
| kleinstes x (gemeinsame Variable) | 23,61 | 23,61 | 23,61 |
| kleinstes x, Konfliktgraph | 23,61 | 17,90 | 14,29 |
| Shearer-Summe (gemeinsame Variable) | 20,71 | 20,71 | 20,71 |
| **gemessen** (20 000 Läufe je Spalte) | **20,69 ± 0,04** | **15,81 ± 0,03** | **12,42 ± 0,03** |
| Zufallslauf (Vergleich) | 16,38 ± 0,03 | 13,62 ± 0,03 | 11,52 ± 0,02 |

* Gemessen sind 10 Zufalls-Seeds je 2 000 Läufe. Bei halb und halb sind das 10 Vorzeichen-Ziehungen; bei entgegengesetzten und bei gleichen
  Vorzeichen entsteht jedes Mal derselbe Ring, nur die Läufe unterscheiden sich (ebenso bei den 200.000 Läufen der Auswahlregel am Ring).
* Entgegengesetzt ist die Shearer-Summe **gleich** dem Erwartungswert (extremal, Satz 13); Messung und exakter Wert sind nicht trennbar.
* Zwischen Konfliktgraph und Shearer-Summe auf dem Graphen gemeinsamer Variablen gibt es keine feste Reihenfolge (gleich: Konfliktgraph
  kleiner; entgegengesetzt: gleich groß wie die x-Zahlen, Shearer kleiner). Die Shearer-Summe benutzt die Vorzeichen nicht.
* **Zusage je Lauf: nein.** Bei entgegengesetzten Vorzeichen lagen 29,6 % der 20 000 Läufe über 23,61, keiner über 50; der größte Lauf 49.
* Dreierring von Hand: 40 von 64 Belegungen erfüllen alles; exakter Erwartungswert 3/5 (gleiche Vorzeichen 129/343). Leiter dort:
  3/2 > 0,708 > 3/5.

### Ob es überhaupt eine Zusage gibt (k = 3, jede Variable in genau 2 Klauseln, n = 30, m = 20, 20 Formeln)

Zahl der Formeln mit Zusage:

| e-Form | x-Form | kleinstes x je Klausel | Konfliktgraph | Shearer |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 16 | 20 |

Die Shearer-Bedingung gilt hier für jede solche Formel ohne Messung (höchstens 3 Nachbarn, p = 1/8 < 4/27, Satz 14). Zu den Nullspalten: Die
x-Form erlaubt bei k = 3 nur 2 Nachbarn; derselbe Programmzweig liefert am Ring eine Zusage. Dass auch kleinstes x je Klausel scheitert, ist
gemessen, nicht bewiesen. Gemessenes Mittel je Formel 2,94 bis 4,42 (je 2 000 Läufe); Konfliktschranke 3,66 bis 5,56, Shearer-Summe 5,19 bis
6,05; jedes Mittel lag unter jeder vorhandenen Schranke derselben Formel. Ein Durchgang und die Zuordnung lösten alle 20.

### Wann die Auswahlregel etwas ändert (gepaart, gleiche Startbelegungen; zufällig / vorwärts / rückwärts)

| Formeln | Läufe je Regel | Mittel der Neuziehungen | Listen mit gemischten Nummern |
|---|---:|---|---|
| Ring m = 100, entgegengesetzt | 200.000 | 20,719 / 20,712 / 20,707 | 20,724 / 20,713 |
| Ring m = 100, halb und halb | 200.000 | 15,797 / 15,837 / 15,828 | 15,796 / 15,799 |
| Ring m = 100, gleich | 200.000 | 12,422 / 12,489 / 12,490 | 12,419 / 12,421 |
| k = 3, 2 Vorkommen | 80.000 | 3,407 / 3,390 / 3,412 | 3,393 / 3,409 |
| 3-SAT n = 100, m/n = 2,0 | 20.000 | 104,3 / 105,6 / 105,3 | 105,0 / 105,0 |
| 3-SAT n = 100, m/n = 2,4 | 20.000 | 268,2 / 272,6 / 276,4 | 283,7 / 264,9 |
| 3-SAT n = 400, m/n = 2,4 | 2.000 | 1.459,4 / 1.441,2 / 1.485,4 | nicht gemessen |

* **Der Ring-Unterschied ist ein Unterschied der Nummerierung:** Nummeriert man die Klauseln der Reihe nach um den Kreis, liegen beide Listen
  bei halb und halb und bei gleichen Vorzeichen bis zu 0,5 % über der zufälligen Wahl; mit gemischten Nummern ist nichts trennbar. Bei
  entgegengesetzten Vorzeichen (extremal) ist in beiden Nummerierungen nichts trennbar.
* **Zufalls-3-SAT ohne Zusage (n = 100):** In zwei gemessenen Nummerierungen lag eine Liste bis zu 5,8 % über der zufälligen Wahl; welche die
  teurere war, wechselte zwischen beiden (m/n = 2,4: der Erzeugungsfolge nach ist „rückwärts“ am teuersten, mit gemischten Nummern
  „vorwärts“). Für andere Nummerierungen ist das keine Obergrenze. Bei n = 400 ist nichts trennbar.
* Bei k = 3 liegen die Regeln höchstens 0,7 % (3,3 Standardfehler) auseinander; bei so vielen Vergleichen kann das Zufall sein. Die Zusage gilt
  für jede Regel; sie wird davon nicht berührt.
* 39 gepaarte Vergleiche (21 in der Erzeugungsfolge, 18 mit gemischten Nummern) ohne Mehrfachkorrektur; gemessen sind nur diese Zellen.

### Jenseits der Bedingung (Zufalls-3-SAT, je 20 Formeln, ein Lauf je Formel)

Budget = Vielfaches von m Schritten. Ob die ungelösten Formeln erfüllbar sind, ist nicht geprüft.

Je Formel läuft jedes Verfahren einmal bis zum größten Budget; ein kleineres Budget zählt denselben Lauf (mehr Budget kann deshalb per Bauart
nie weniger lösen). „1 / bis 100“: gelöst von 20 durch einen Durchgang bedingter Erwartungswerte (Reihenfolge nach Nummern) bzw. durch ihn und
bis zu 99 weitere Durchgänge in Zufallsreihenfolge, Gleichstand „wahr“.

| n | m/n | Neuwürfeln: gelöst von 20 bei 10·m / 100·m / 1000·m | Zufallslauf: dasselbe | Durchgänge 1 / bis 100 |
|---:|---:|---|---|---|
| 100 | 2,0 | 20 / 20 / 20 | 20 / 20 / 20 | 7 / 20 |
| 100 | 2,4 | 20 / 20 / 20 | 20 / 20 / 20 | 2 / 20 |
| 100 | 2,7 | 19 / 20 / 20 | 20 / 20 / 20 | 0 / 15 |
| 100 | 3,0 | 12 / 19 / 20 | 20 / 20 / 20 | 0 / 7 |
| 100 | 3,3 | 2 / 8 / 17 | 13 / 19 / 20 | 0 / 1 |
| 100 | 3,6 | 0 / 0 / 7 | 5 / 16 / 19 | 0 / 0 |
| 400 | 2,0 | 20 / 20 / 20 | 20 / 20 / 20 | 0 / 13 |
| 400 | 2,4 | 20 / 20 / 20 | 20 / 20 / 20 | 0 / 0 |
| 400 | 2,7 | 9 / 15 / 20 | 20 / 20 / 20 | 0 / 0 |
| 400 | 3,0 | 0 / 1 / 3 | 13 / 20 / 20 | 0 / 0 |
| 400 | 3,3 | 0 / 0 / 0 | 0 / 2 / 6 | 0 / 0 |
| 1600 | 2,0 | 20 / 20 / nicht gemessen | 20 / 20 / nicht gemessen | 0 / 0 |
| 1600 | 2,4 | 20 / 20 / nicht gemessen | 20 / 20 / nicht gemessen | 0 / 0 |
| 1600 | 2,7 | 0 / 0 / nicht gemessen | 20 / 20 / nicht gemessen | 0 / 0 |
| 1600 | 3,0 | 0 / 0 / nicht gemessen | 0 / 0 / nicht gemessen | 0 / 0 |

* **Keine Zusage im ganzen Raster:** Auf denselben Formeln lag die größte Dichte m/n, bis zu der die Bedingung mit kleinsten Hilfszahlen auf dem
  Konfliktgraphen noch erfüllbar ist, je Formel höchstens bei 0,37 (n = 100), 0,27 (n = 400) und 0,22 (n = 1600); Median 0,31 / 0,21 / 0,18, auf
  dem Graphen gemeinsamer Variablen 0,17 / 0,10 / 0,07. Shearer ist bei diesen Größen nicht gerechnet.
* **Der Zufallslauf** löste in allen 41 Kombinationen aus n, m/n und Budget mindestens so viele Formeln wie das Neuwürfeln (in 18 mehr). In allen
  12 Zellen, in denen beide etwas lösten, war sein Median der Schritte je Klausel (nur gelöste, größtes Budget) kleiner, z. B. n = 400,
  m/n = 2,4: 0,61 gegen 1,23. **In diesem Raster ist der Erfolg jenseits der Bedingung keine Besonderheit des Neuwürfelns.**
* **Die Wand:** In diesem Raster lag sie bei größerem n weiter links (mit größerem n wurden in keiner Zelle mit gleichem Budget mehr Formeln
  gelöst) und bei größerem Budget weiter rechts. Wohin sie für noch größere n läuft, ist hier nicht gemessen. Budgetbeispiele für das
  Neuwürfeln: n = 100, m/n = 3,3: 2 / 8 / 17; n = 400, m/n = 2,7: 9 / 15 / 20.
* **Die Zellzahlen gelten für diese 20 Formeln.** Auf 40 anderen (n = 400, m/n = 2,7, Budget 100·m) löste das Neuwürfeln 35, der Zufallslauf 40;
  auf allen 35, die beide lösten, brauchte der Zufallslauf weniger Schritte. Eine Schwelle „größtes m/n mit mindestens 19 von 20“ wird nicht
  gezeigt.
* **Ein einzelner Durchgang** löste bei n = 400 und 1600 keine Formel. Bei 10·m und bei 100·m löste das Neuwürfeln in keiner Zelle weniger
  Formeln als bis zu 100 Durchgänge. Mit Gleichstand „falsch“ statt „wahr“ ändern sich einzelne Zellen um höchstens 1.

## Ehrliche Grenzen

* Die Zusage gilt für den **Mittelwert** über die Würfe bei fester Formel, **nicht je Lauf**.
* Außerhalb der benutzten Bedingung sagt der Satz nichts. Ein Abbruch heißt nicht „unlösbar“.
* Die Faktoren gelten nur für die gemessenen Formeln. Schärfere Bedingungen (Cluster-Entwicklung, Harris) sind nicht gemessen; die
  Shearer-Summe nur am Ring, am Block und für k = 3 mit 20 Klauseln.
* **Auf den gemessenen Formeln unter der Bedingung brauchte man den Zufall zum Finden nicht:** Ein Durchgang bedingter Erwartungswerte löste
  80 von 80 (zugesagt ist ihm das nicht), eine Zuordnung 40 davon. Der noch einfachere Zufallslauf brauchte dort im Mittel weniger Schritte
  (allgemein ist das nicht so, siehe Block in den Befunden) und löste jenseits der Bedingung in keiner gemessenen Kombination weniger Formeln als
  das Neuwürfeln. Was das Lemma hier liefert, ist eine **Zusage ohne Blick auf die Gesamtstruktur**, nicht eine sonst unerreichbare Lösung.
* Andere einfache Verfahren (Einheitspropagation, reines Literal, WalkSAT) sind nicht gemessen; eine andere lokale Suche für SAT (probSAT)
  zeigt die Demo „Lokale Suche gegen CDCL“ des Portfolios.
* Die Rechenzeit auf Streamlit Cloud ist nicht gemessen.

## Befunde und Korrekturen

Erwartet war aus einer ersten Rechnung mit anderem Zufallsgenerator und anderen Formeln; die Zahlen oben sind neu gemessen.

**Aussagen, die sich nicht gehalten haben**

| Erwartet | Gemessen | Folge auf der Seite |
|---|---|---|
| Auswahlregel: am Ring mit halb und halb gemischten Vorzeichen nicht trennbar (40 000 Läufe) | mit 200 000 Läufen trennbar (Listen bis 0,3 % darüber), solange der Kreis der Reihe nach nummeriert ist | Satz zur Auswahlregel geändert |
| Auswahlregel: Unterschiede am Ring und auf Zufalls-3-SAT als Eigenschaft der Regel beschrieben | am Ring sind sie mit gemischten Nummern nicht mehr trennbar; sie hängen an der Nummerierung | Satz zur Auswahlregel nennt die Nummerierung |
| Zufalls-3-SAT n = 100: „vorwärts“ 4 bis 5 % über der zufälligen Wahl | 1,2 % (m/n = 2,0) und 1,7 % (2,4), „rückwärts“ bei 2,4 sogar 3,1 %; mit gemischten Nummern „vorwärts“ 5,8 % | keine feste Aussage, welche Liste teurer ist |
| k = 3: Regeln nicht trennbar | bis 3,3 Standardfehler (0,7 %) | in der Tabelle genannt |
| Verwerfen bei k = 3 nur genähert zeigbar | bei 20 Klauseln exakt zählbar (Einschluss und Ausschluss) | die App zeigt den exakten Wert statt der Näherung |
| Verwerfen bei k = 5: Näherung ungeprüft | gemessen 0,95- bis 1,06-fach | Zusatz unter den Kennzahlen |
| „Im Mittel der Messungen war es umgekehrt“ als Satz zum Einzellauf | der Satz müsste für jede Reglerstellung gelten; Messreihen gibt es nur für einige Formeln | die App rechnet 2 000 Läufe je Verfahren auf derselben Formel und nennt beide Mittel |

**Verschobene Zahlen** (erwartet → gemessen)

* Neuziehungen: m = 600: 21,139 → 21,190; 1.000: 8,576 → 8,575; 2.100: 4,526 → 4,493; 8.400: 18,020 → 18,045 (jetzt mit 40 000 statt 10 000
  Läufen); m = 120: 4,239 → 4,222.
* Faktoren: x-Form 2,84 / 2,78 / 2,58 / 2,59 / 2,83 → 2,83 / 2,78 / 2,60 / 2,59 / 2,84; kleinstes x 1,64 / 1,66 / 1,75 / 1,86 / 1,60 → 1,64 / 1,66
  / 1,77 / 1,86 / 1,60; Konfliktgraph 1,125 / 1,125 / 1,126 / 1,136 / 1,12 → 1,125 / 1,125 / 1,134 / 1,134 / 1,123.
* Anteil m/2^k an den Neuziehungen: 89 bis 91 % → 88 bis 91 %. Zufallslauf: 6 bis 7 % weniger Schritte (46 bis 106 SE) → 6,1 bis 7,1 %
  (48 bis 107 SE).
* Ring-Leiter: gemessen 20,75 / 15,73 / 12,43 → 20,69 / 15,81 / 12,42; Konfliktgraph halb und halb 17,84 → 17,90 (andere Vorzeichen-Ziehungen);
  Läufe über 23,61: 30,3 % → 29,6 %, größter Lauf 47 → 49.
* k = 3: Konfliktgraph vorhanden in 15 → 16 von 20; gemessenes Mittel 2,89 bis 3,90 → 2,94 bis 4,42; Konfliktschranke 3,45 bis 5,02 → 3,66 bis
  5,56; Shearer-Summe 5,17 bis 6,02 → 5,19 bis 6,05. Wahrer Anteil durch Näherung 0,79 bis 1,26 (Stichprobe) → 0,65 bis 1,20 (exakt, andere
  Formeln).
* Wand, Neuwürfeln: n = 400, m/n = 2,7 bei 100·m 19 → 15 von 20; 40 andere Formeln 32 → 35; n = 400, m/n = 3,0 bei 1000·m weiter 3; der Zufallslauf
  bei n = 400, m/n = 3,3: 1 / 4 / 12 → 0 / 2 / 6; „Zufallslauf mindestens so viele“: 39 von 39 → 41 von 41 Kombinationen; Median der
  Schritte kleiner in 12 von 12 Zellen (unverändert).
* Durchgänge gegen Neuwürfeln: bei 10·m lag das Neuwürfeln vorher in einer Zelle zurück (n = 100, m/n = 3,6: 0 gegen 1), jetzt in keiner.
* Grenze der Zusage bei n = 100: höchstens 0,38 → 0,37 (jetzt auf den Formeln der Wand selbst).
* Preset „Ring mit Konflikten“ (Zufalls-Seed 1, nicht nach dem Ergebnis gewählt): Die 2 000 Läufe liegen mit 20,36 ± 0,13 2,7 Standardfehler unter
  dem exakten Wert 20,71, die Seite sagt das. Das ist Zufallsstreuung: 200 000 Läufe je Regel auf demselben Ring lagen bei 20,707 bis 20,719
  (± 0,013).

## Tests

357 Tests, lokal mit zwei Prozessen rund anderthalb Minuten (`pytest tests/ -n 2`; die CI läuft ohne Parallelisierung).

| Datei | Inhalt |
|---|---|
| `test_formulas.py`, `test_rng.py` | Erzeuger (Handformel Dreierring, Eigenschaften, Wiederholbarkeit in zwei Prozessen), Referenzwerte von SplitMix64, numpy-Baustein gleich Vorlage |
| `test_algorithm.py` | jede Einheit an der Mini-Instanz, Handlauf mit vorgegebenen Würfen, Zähler gegen Nachrechnen, Auswahlregeln, Randfälle, Reglermaximum |
| `test_graph_bounds.py`, `test_baselines.py` | Nachbarschaften, Fassungen der Bedingung, kleinste Hilfszahlen, Shearer-Summe, Eigenschaftstests; Festlegen und Zuordnung samt Gegenfällen |
| `test_oracle_neu_wuerfeln.py` | anderer Rechenweg: exakte Markov-Kette mit Brüchen gegen Simulation (4 Standardfehler), Aufzählung aller Belegungen und Teilmengen, naive Bruchfassung, `networkx` |
| `test_verdicts.py` | jeder Zweig der Verdikte an handgesetzten Werten, Raster über Ringgrößen, Familien, Block und alle Wandzellen |
| `test_presets.py` | Zufalls-Seed 1 je Preset und die erscheinenden Verdikt-Zeilen |
| `test_claims.py` | die Zahlen dieser README (Tabelle unten), Teile der Messreihen neu gerechnet |
| `test_app.py`, `test_layout.py`, `test_hidden_widget_state.py`, `test_footer.py` | AppTest über alle Presets, Familien, Reglerränder, Block, Knöpfe, PDF, Permalink; Layout; ausgeblendete Regler; Footer |
| `test_pdf_and_views.py`, `test_runtime_imports.py`, `test_modul_frisch.py` | PDF und Abbildungen, Laufzeit-Importe, Neuladen der Hilfsmodule |

**Zahl → Test.** Eingefrorene Zahlen werden aus `data/` gelesen und als Zeile in der README gesucht; „neu gerechnet“ heißt, dass der Test die
Messung wiederholt (Gleitkomma relativ 1e-9, ganze Zahlen exakt). Die übrigen eingefrorenen Messungen prüft nur `tools/nwu_make_data.py --check`.

| Abschnitt | Test in `test_claims.py` | neu gerechnet im Test |
|---|---|---|
| Faktoren, m/2^k, Zufallslauf, ohne Zufall | `test_faktortabelle_und_readmezeilen`, `test_faktor_spannen_der_kernaussage`, `test_anfangs_verletzte_*`, `test_zufallslauf_*`, `test_ohne_zufall_unter_der_bedingung` | nur die Zeile m = 120 |
| Zufallslauf auf dem Block, Ringe je Zufalls-Seed | `test_block_zufallslauf_braucht_ab_zwei_klauseln_mehr_schritte`, `test_ring_formeln_je_zufalls_seed` | ja (exakte Ketten, Formeln) |
| gebaute Formel mit 243 Klauseln | `test_gegenbeispiel_243_klauseln` | die Baufolge mit Gleichstand „falsch“ (mit „wahr“ in `test_baselines.py`) |
| Verwerfen am Ring, Leiter am Ring | `test_tabelle_alles_neu_wuerfeln_am_ring` (live), `test_leiter_am_ring_100`, `test_ring_leiter_halb_neu_gerechnet` | ja |
| k = 3, Näherung bei k = 5 | `test_k3_familie_neu_gerechnet_und_readme`, `test_k5_naeherung_readme` | k = 3 ja, k = 5 nein (der Zähler ist gegen Aufzählung geprüft) |
| Auswahlregel | `test_regeltabelle_readme`, `test_regel_aussagen`, `test_regelzelle_k3_neu_gerechnet` | nur die Zelle k = 3 |
| Wand, Grenzen der Zusage, 40 andere Formeln | `test_wandtabelle_in_der_readme`, `test_wand_aussagen_*`, `test_grenzen_*`, `test_andere_formeln`, `test_wandzellen_neu_gerechnet` | drei Zellen und die Grenzen bei n = 100 |
| größtes d, Dreierring | `test_tabelle_groesstes_d`, `test_handbeispiel_dreierring` (129/343 im Orakel) | ja |
| „Befunde und Korrekturen“ (alte Werte) | keiner | die alten Werte sind keine Messungen dieser Demo |

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-App: Hauptbild, Kernfrage, Tafel „Ginge es auch ohne Zufall?“, Zusage-Leiter, Wand, Grenzen, Formeln |
| `nwu_formulas.py` | Formeln (Ring, feste Vorkommen, Zufalls-k-SAT, Block, gebaute Formel) und die Nachzählung „welche Klauseln sind verletzt“ |
| `nwu_algorithm.py` | Neuwürfeln und Zufallslauf in kleinen Einheiten, viele Läufe |
| `nwu_bounds.py` | Nachbarschaften, e- und x-Form, kleinste Hilfszahlen, Shearer-Summe |
| `nwu_exact.py` | Verwerfen: Übertragungsmatrix, Einschluss und Ausschluss, Näherung |
| `nwu_baselines.py` | schrittweise festlegen, Zuordnung (Hopcroft und Karp) |
| `nwu_evaluation.py` | Rechnungen je Abschnitt und die Verdikte als reine Funktionen |
| `nwu_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `nwu_pdf_export.py` | PDF (fpdf2) |
| `nwu_presets.py`, `nwu_constants.py`, `nwu_layout.py` | Presets, Permalink, Reglergrenzen, fester Kopf |
| `nwu_rng.py`, `nwu_rngvec.py` | SplitMix64 (Vorlage) und numpy-Baustein |
| `nwu_daten.py`, `data/` | eingefrorene Messreihen (Quelle und Stand in jeder Datei) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/nwu_make_data.py` | rechnet `data/` (`--teil`, `--check`) |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

* Gewichte, geneigtes Würfeln und die Verteilungsaussage von Haeupler, Saha und Srinivasan; die Seite hat kein Optimierungsziel.
* WalkSAT, probSAT, CDCL, DPLL; die Erfüllbarkeitsschwelle; die parallele und die deterministische Fassung (Sätze 1.3 und 1.4).
* Häufigkeiten der Lösungen (das ist die Frage der Seite „Welche Lösung bekommt man?“).
* Der Beweis über Zeugenbäume; eine Anwendung oder Logistik-Kulisse; ein Regler für die Zahl der Läufe.

## Quellen

* Moser, Tardos: *A constructive proof of the general Lovász Local Lemma*, arXiv 0903.0544. Gelesen: Algorithmus 1.1, Sätze 1.2 und 6.1 samt
  Definition der Lopsidependency, §7 (HTML-Fassung, Auszug); Beweise nicht geprüft.
* Guo, Jerrum, Liu: *Uniform sampling through the Lovász local lemma*, arXiv 1611.01647. Gelesen: Sätze 2, 4, 13 und 14 mit den Definitionen
  (HTML-Fassung, Auszug); Beweise nicht geprüft. Shearer 1985 sowie Kolipaka und Szegedy 2011 nicht gelesen, nur wie dort zitiert.

## Lokal ausführen

```bash
python -m venv venv
venv\Scripts\activate           # Linux und macOS: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Gedacht für Python 3.14 in Streamlit Cloud; die CI prüft mit 3.12. Tests: `pip install -r requirements-dev.txt`, dann `pytest tests/ -v`.

Gebaut mit Streamlit, NumPy, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
