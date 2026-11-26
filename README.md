# Vielfachheiten (Algorithmus M): wenn „genau einmal“ nicht reicht – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-ueberdeckung-vielfachheiten-demo.streamlit.app/)** -->

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Sie baut auf dem Modellieren mit Items und Optionen auf ([ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo)) und hebt dort eine Annahme auf: **jedes primäre Item wird genau einmal gedeckt.** Hier bekommt jedes primäre Item ein **Intervall** [u..v]. Farben ([ueberdeckung-farben-demo](https://github.com/sebastian-hanisch/ueberdeckung-farben-demo)) werden dafür nicht gebraucht. Die Suche selbst (Algorithmus X) erklärt [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo).

Das Beispiel wächst von einem Dienstplan mit drei Personen, der sich von Hand nachrechnen lässt, zu 0/1-Matrizen mit festen Randsummen und zu Dienstplänen mit bis zu sechs Personen und sieben Tagen. **Der Dienstplan ist ein ausgedachtes Modell.** Gesucht sind immer **alle** Lösungen.

## Warum dieses Problem

„Jede Person genau drei Dienste, jeden Tag zwei bis vier Personen“ ist keine exakte Überdeckung mehr. Man kann Knuths **Algorithmus M** nehmen, der die Vielfachheiten in der Suche mitzählt. Oder man hilft sich mit **Item-Kopien**: jedes Item vervielfachen und wieder Algorithmus X laufen lassen.

**Kernfrage:** Wie viel spart die Suche mit Vielfachheiten gegenüber Item-Kopien, und wie viel davon liegt nur am Gegner?

**Kurz gesagt:** Wie viel sie spart, hängt vor allem am Gegner. Der faire Gegner ist **K2**: Item-Kopien, deren Symmetrie **stärker gebrochen** ist (Ordnung aller Kopienpaare, unmögliche Ränge gestrichen), mit einer auf getrennten Zufalls-Seeds abgestimmten Item-Folge. Gegen K2 braucht die hier gebaute Fassung in allen 70 vorgerechneten Dienstplänen und allen sechs 0/1-Matrizen weniger Knoten und Zweige. **Bei genauem Bedarf ist der Abstand klein:** K2 braucht bei den Matrizen 1,09- bis 2,12-mal so viele Knoten, bei den beiden Dienstplan-Größen mit genauem Bedarf im Median das 1,25- und das 1,91-Fache. **Mit Intervallen** braucht K2 im Median je Größe 1,82- bis 6,85-mal so viele Zweige und 2,37- bis 8,12-mal so viele Knoten ohne Leer-Optionen. Die Matrix von K2 schlank (fast gleich viele Knoten wie K2) hat in den Dienstplan-Medianen 4,2- bis 11,8-mal so viele Matrixeinträge wie die Aufgabe mit Intervallen. Gegen die **ungebrochenen** Kopien (K0) sieht dasselbe ganz anders aus: beim 4×4 mit Summe 2 sind es 216-mal so viele Knoten, weil K0 jede Lösung 256-mal zählt. Gegen die nur **gebrochenen** Kopien (K1, Ordnung benachbarter Kopien) sind es bei den Matrizen das 1,90- bis 5,55-Fache. Dass K2 nie weniger braucht, gilt **nicht allgemein**: auf 3 000 kleinen Zufallsaufgaben mit Intervallen braucht es in 191 weniger Zweige. Gezählt sind Knoten und Zweige, keine Zeiten.

## Modell

* **Items** und **Optionen** (so nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix). Jedes **primäre** Item i hat ein Intervall [u_i..v_i]: Eine Lösung enthält mindestens u_i und höchstens v_i gewählte Optionen mit i. Jede Option wird höchstens einmal gewählt, **sekundäre** Items höchstens einmal. Mit u = v = 1 ist das die exakte Überdeckung. Knuth nennt das Problem MCC, sein Verfahren dafür Algorithmus M (Knuth, TAOCP, Vorabheft zu Dancing Links, 2019; nicht am Druck geprüft).
* **Handbeispiel:** Personen A, B, C mit genau 2 Diensten; Mo genau 2, Di 2 bis 3, Mi 1 bis 2 Personen; A kann Mo und Di, B Di und Mi, C Mo, Di und Mi. Sieben Optionen (Person, Tag).
* **0/1-Matrizen** n×n mit Zeilen- und Spaltensumme k: Items sind Zeilen und Spalten, je Zelle eine Option.
* **Dienstplan (ausgedacht):** P Personen, D Tage; jede Person genau k Dienste, jeder Tag zwischen u und v Personen. Verfügbar ist man je Person und Tag mit Wahrscheinlichkeit p; ein vorher gezogener gültiger Dienstplan ist immer erlaubt, die Aufgabe also lösbar. Auf Wunsch darf niemand an zwei Tagen in Folge arbeiten (je Person und Tagespaar ein sekundäres Item). Zufall nur über SplitMix64. Optionen in der Folge Person, Tag.

Formeln und die Ordnungsbedingung der Kopien stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

**Die Suche** ist eine **eigene Fassung nach Art von Algorithmus M** auf Bitmasken. Knuths Programm ist nicht nachgebaut und nicht mit seinen Beispielen verglichen. Je Zustand wird ein offenes Item gewählt; verzweigt wird nur über die **erste** weitere Option, die es bekommt (bei 5 Optionen und Bedarf 3 sind das 3 Zweige statt 10 Dreiermengen). Ist die Untergrenze erfüllt, kommt der Zweig „keine weitere“ (**Abschluss**) dazu. Wird die Obergrenze erreicht, fallen alle Optionen mit dem Item weg. Braucht ein offenes Item mehr Optionen, als seine Liste hergibt, endet der Zweig.

**Wahlregel „Grad“** (Standard): kleinster Wert (L + 1) ∸ b mit L = Länge der Liste, b = Restbedarf bis zur Untergrenze (∸ schneidet bei 0 ab); Gleichstand: kleinerer Spielraum v − u, dann **längere** Liste, dann kleinste Nummer. Nach dem Vorabheft, am Druck nicht geprüft. Für 0 ≤ b ≤ L ist das die Zahl der Zweige des Items; ist schon mehr als u gewählt, ist der Wert größer.

**Zähleinheiten:** **Knoten** = gesetzte Optionen. **Zweige** = Knoten + Abschlüsse. Bei den Kopien entsprechen einem Abschluss gesetzte **Leer-Optionen**, eine je ungenutzter Kopie (v − k Stück bei k gewählten Optionen, bei v − u = 1 höchstens eine). Deshalb gibt es zwei Vergleiche: **Zweige** (Kopien: Knoten mit Leer; jede ungenutzte Kopie zählt dort einzeln) und, in gleicher Einheit auf beiden Seiten, **Knoten ohne Leer-Optionen**. Bei genauem Bedarf gibt es weder Abschlüsse noch Leer-Optionen; beide sind dann dieselbe Zahl.

**Item-Kopien**, alle mit Algorithmus X gelöst (kürzeste Liste, Gleichstand kleinste Item-Nummer, Optionen in Nummernfolge):

| Gegner | Kodierung | Stärke |
|---|---|---|
| **K0, ungebrochen** | u Pflichtkopien und v − u freie Kopien je Item, jede Option einmal je Kopienwahl und ein sekundäres Item „Option benutzt“. Voraussetzung: jede Option enthält ein Item mit u = v ≥ 1 | zählt jede Lösung Π C(v − u, k − u)·k!-mal (k = gewählte Optionen am Item) |
| **K1, gebrochen** | alle v Kopien primär, Kopien über u dürfen leer bleiben; die Optionsnummern benachbarter Kopien wachsen streng, Leer steht hinten (sekundäre Ordnungs-Items) | jede Lösung genau einmal |
| **K2, stärker gebrochen (fair)** | die Ordnung für **alle** Kopienpaare und **Rangschnitt**: die j-te Option eines Items (ab 1) nie auf Kopie a > j, auf Pflichtkopie a ≤ u nur mit j ≤ L − u + a | jede Lösung genau einmal |
| **K2 schlank** | Rangschnitt, Ordnung nur für Nachbarpaare | in den gemessenen Reihen fast gleich viele Knoten wie K2; höchstens so viele Matrixeinträge (weniger kann es erst ab v ≥ 3 geben) |
| K2 nach Item nummeriert | wie K2, aber erst alle Kopien des ersten Items, dann die des zweiten | nicht abgestimmt, zum Vergleich |
| K2 mit Vorzugsregel | wie K2, aber je Item darf nur die erste offene Kopie gewählt werden | zum Vergleich, nur in den vorgerechneten Reihen |

**Abstimmung des Gegners.** Bei der Standardregel entscheidet beim Gleichstand die Item-Nummer, die Nummerierung der Kopien ist also eine Einstellung des Gegners. Auf den **getrennten** Zufalls-Seeds 101 bis 110 wurden zehn Varianten (fünf Item-Folgen, jede mit vorwärts und rückwärts laufender Kopienordnung) an allen sieben Dienstplan-Familien verglichen. Am stärksten war im geometrischen Mittel der Familien-Mediane (K2-Knoten je M-Zweig) **erst alle ersten Kopien, dann alle zweiten** (2,36; nach Item nummeriert 2,69). So rechnen K0, K1, K2 und K2 schlank; auch K1 braucht mit dieser Folge auf allen sechs Matrizen weniger Knoten, K0 auf den beiden dafür gerechneten (3×3 und 4×4 mit Summe 2). In einzelnen Familien ist auf den Abstimmungs-Seeds eine andere Variante stärker, am deutlichsten beim 5×7-Dienstplan ohne Folgetage (3,83 statt 4,30 Knoten je M-Zweig). Auf den Matrizen wurde nicht getrennt abgestimmt (je Größe gibt es nur eine). Für die M-Fassung gibt es hier keine Abstimmungsreihe; sie rechnet mit der Grad-Regel nach dem Vorabheft, andere Regeln vergleicht Experiment 4.

**Vorgerechnet** (`vfh_results.json`, Erzeuger `tools/vfh_make_results.py` mit `--check`, in der App so gekennzeichnet): die Reihen über sieben Dienstplan-Familien (Zufalls-Seeds 1 bis 10) und die sechs Matrizen mit allen Fassungen, die Abstimmung und die Gegenprobe. **Live** rechnet die App M, K2 und K2 nach Item; K0 nur beim Handbeispiel, bei 3×3 und 4×4 mit Summe 2 und beim 4×4-Dienstplan. Live-Budgets: 400 000 Zweige für M, 800 000 Knoten je Kopien-Lauf; wird eines erreicht, nennt die App Untergrenzen und vergleicht nicht. K1 und K2 schlank zeigt die App nur vorgerechnet. Auf dem Entwicklungsrechner (unter Last) brauchte ein ganzer Seitenlauf mit den Presets höchstens rund 2 Sekunden und mit der 6×6-Matrix in Experiment 2 rund 3,4 Sekunden. In einer Stichprobe von Eingaben zu Experiment 3 (reine Rechenzeit, Zufalls-Seed 1) brauchte die teuerste gefundene rund 5 Sekunden (6 Personen × 6 Tage, je 2 Dienste, je Tag 2 bis 3, 90 % verfügbar); dass es keine teurere gibt, ist nicht nachgewiesen. Ein Spinner weist auf die Wartezeit hin. Das ist keine Zusage und kein Verfahrensvergleich.

## Befunde (gemessen, keine Behauptungen)

Alle Werte sind ganzzahlige Zählungen an den genannten Aufgaben (vollständige Suche, alle Lösungen); die Tests stehen in `tests/test_claims.py`.

### 0/1-Matrizen (Knoten; ohne Abschlüsse und Leer-Optionen)

| Matrix | Lösungen | M | K0 ungebrochen | K1 gebrochen | K2 fair | K2 schlank | K2 nach Item | K2 ÷ M |
|---|---|---|---|---|---|---|---|---|
| 3×3, Summe 2 | 6 | 23 | 1 122 (je 64-fach gezählt) | 55 | 25 | 25 | 26 | 1,09 |
| 4×4, Summe 2 | 90 | 299 | 64 496 (256-fach) | 628 | 374 | 374 | 380 | 1,25 |
| 5×5, Summe 2 | 2 040 | 6 149 | nicht gerechnet | 12 404 | 9 915 | 9 915 | 10 633 | 1,61 |
| 4×4, Summe 3 | 24 | 113 | nicht gerechnet | 627 | 141 | 141 | 163 | 1,25 |
| 5×5, Summe 3 | 2 040 | 6 938 | nicht gerechnet | 30 621 | 14 729 | 14 750 | 15 774 | 2,12 |
| 6×6, Summe 2 | 67 950 | 198 657 | nicht gerechnet | 378 058 | 326 384 | 326 384 | 370 902 | 1,64 |

K0 beim 6×6 müsste 278 323 200 Lösungen zählen, jede mindestens ein Knoten.

### Dienstpläne (je zehn Zufalls-Seeds, Mediane der Verhältnisse je Instanz)

K2 ÷ M in **Zweigen** bzw. in **Knoten ohne Leer-Optionen**; in den Zeilen mit „genau“ ist beides dasselbe. „Beste K2-Fassung“ sucht nachträglich je Instanz die beste von vier Fassungen aus (abgestimmt, nach Item, schlank, Vorzugsregel) und begünstigt den Gegner also.

| Dienstplan (Personen × Tage, je Tag) | Lösungen (Median) | M Knoten + Abschlüsse (Median) | K2: Zweige / ohne Leer | beste K2-Fassung | K2 nach Item | K1 gebrochen | Einträge K2 schlank ÷ M |
|---|---|---|---|---|---|---|---|
| 4×4, genau 2 (je 2 Dienste) | 35 | 123 + 0 | 1,25 / 1,25 | 1,23 / 1,23 | 1,25 / 1,25 | 2,10 / 2,10 | 4,24 |
| 4×5, 2 bis 3 | 586,5 | 1 239 + 870 | 1,82 / 2,37 | 1,82 / 2,37 | 2,02 / 2,66 | 4,45 / 6,48 | 7,73 |
| 5×5, 2 bis 4 | 13 018,5 | 24 275,5 + 28 235 | 2,28 / 3,40 | 2,28 / 3,40 | 2,43 / 3,72 | 7,81 / 13,8 | 11,8 |
| 5×5, genau 3 | 263,5 | 972 + 0 | 1,91 / 1,91 | 1,91 / 1,91 | 1,98 / 1,98 | 7,66 / 7,66 | 5,88 |
| 5×7, 2 bis 3, 60 % verfügbar | 17 793,5 | 42 445,5 + 46 313,5 | 1,93 / 3,12 | 1,88 / 2,80 | 2,52 / 4,18 | 4,13 / 7,58 | 11,2 |
| 5×7, 2 bis 3, ohne Folgetage | 279,5 | 1 161 + 757 | 4,20 / 5,86 | 4,13 / 5,47 | 5,70 / 8,19 | 4,23 / 6,05 | 9,10 |
| 6×7, 2 bis 3, ohne Folgetage | 4 156,5 | 19 137 + 5 776 | 6,85 / 8,12 | 6,85 / 8,12 | 7,39 / 8,78 | 10,3 / 12,6 | 10,7 |

Ab 4×5 hat jede Person je 3 Dienste; verfügbar ist man zu 80 %, außer wo 60 % steht.

* **K2 braucht in keiner der 70 Instanzen weniger** als die M-Fassung, weder in Zweigen noch in Knoten ohne Leer; der kleinste Wert in einer Instanz ist 1,11 (Zweige, abgestimmtes K2). Auch die beste von vier K2-Fassungen je Instanz braucht nie weniger (kleinster Wert 1,10).
* **Matrixeinträge:** Gegen K2 schlank, die schlankste faire Fassung, braucht die M-Fassung im Median je Dienstplan-Größe 4,24- bis 11,8-mal weniger Einträge (Matrizen: 2,67- bis 8,33-mal). Gegen K2 mit allen Paaren wären es 4,24- bis 14,3-mal; der Vorteil fiele größer aus.
* **K2 schlank** braucht in den Dienstplan-Medianen höchstens 0,8 % mehr Zweige als K2. Vom Unterschied zwischen K1 und K2 bringt in sechs der sieben Dienstplan-Reihen der Rangschnitt den Hauptteil (beim 5×7 ohne Folgetage ändern beide Zusätze fast nichts). Mehr Ordnung hilft nicht immer: beim 4×4 mit Summe 3 braucht die Ordnung aller Paare **ohne** Rangschnitt 631 statt 627 Knoten, weil das zusätzliche Streichen die Listenlängen und damit die Wahl verschiebt (meist bei Gleichständen).
* **Vorzugsregel „erste offene Kopie“:** beim 5×7-Dienstplan mit 60 % ist sie in 8 von 10 Instanzen in Knoten ohne Leer besser als K2 (Median 2,80 statt 3,12; in Zweigen 1,94 statt 1,93). In den anderen sechs Familien ist ihr Median nicht besser. Bei den Matrizen ist sie nur beim 5×5 mit Summe 2 besser (9 784 statt 9 915 Knoten).

### Der naive Gegner

* **Ungebrochene Kopien (K0)** brauchen beim 3×3 mit Summe 2 das 48,8-Fache und beim 4×4 das 216-Fache der Knoten; jede Lösung zählen sie 64- bzw. 256-mal. Beim Dienstplan 4×4 sind es im Median das 210-Fache der M-Knoten (jede Lösung 256-mal). Beim 4×5 brechen alle 10 Läufe nach 3 000 000 Knoten ab.
* **Falle:** „Algorithmus M ist um Größenordnungen besser als Item-Kopien.“ Das gilt gegen die ungebrochenen Kopien. Gegen K2 sind es auf den Matrizen 1,09- bis 2,12-mal so viele Knoten (Dienstpläne mit genauem Bedarf: Mediane 1,25 und 1,91).

### Das Handbeispiel

7 Knoten und 2 Abschlüsse, zwei Lösungen: {1,2,3,4,5,6} (Besetzung Mo/Di/Mi 2/3/1) und {1,2,3,4,5,7} (2/2/2). K0 braucht 396 Knoten und zählt 160 Lösungen (die erste 96-, die zweite 64-mal). K2 braucht 9 Knoten, davon 2 Leer-Optionen: **gegen K2 spart die M-Fassung hier nichts** (9 Zweige und 7 Knoten auf beiden Seiten). K1 braucht 26 Knoten (nach Item nummeriert 21).

### Welches Item bei Vielfachheiten? (M gegen sich selbst, Verhältnis zur Grad-Regel)

| Regel | Matrizen (Knoten) | Dienstpläne, Knoten (Median je Größe) | Dienstpläne mit Intervallen, Zweige (Median je Größe) |
|---|---|---|---|
| kürzeste Liste (ohne Bedarf) | 1,25 bis 1,74 | 1,25 bis 2,74 | 1,46 bis 2,60 |
| Grad, Gleichstand kürzere Liste | 1,00 bis 1,06 | 1,03 bis 1,28 | 0,98 bis 1,19 |
| Bruch (Anteil Restbedarf je Liste) | 0,997 bis 1,01 | 0,90 bis 1,02 | 1,16 bis 1,65 |

* Bei u = v = 1 ist die Grad-Regel dieselbe wie die kürzeste Liste. Mit Vielfachheiten sparte in diesen Reihen die Regel, die den Bedarf einrechnet.
* **Einheitenfalle:** Die Bruch-Regel setzt beim 5×7-Dienstplan mit 60 % im Median weniger Optionen als die Grad-Regel (0,91), braucht aber 1,65-mal so viele Zweige: Sie macht mehr Abschluss-Zweige. In allen 50 Instanzen mit Intervallen braucht sie mehr Zweige als die Grad-Regel.
* Wer beim Gleichstand stattdessen die **kürzere** Liste nimmt, braucht in allen sieben Dienstplan-Reihen im Median mehr Knoten (das 1,03- bis 1,28-Fache). In Zweigen ist das nicht immer so: beim 5×5 mit 2 bis 4 braucht die kürzere Liste in 10 von 10 Instanzen etwas weniger Zweige (Median 0,98). Daraus folgt keine Regel.
* Die „Bruch“-Regel ist eine eigene Vergleichsregel dieser Demo (größter Anteil Restbedarf je Listenlänge, ganzzahlig verglichen).

### Gegenprobe

Auf 3 000 kleinen Zufallsaufgaben mit Intervallen (2 bis 4 primäre Items, 3 bis 11 Optionen) braucht K2 in **191** weniger Zweige als die M-Fassung und in **54** weniger Knoten ohne Leer-Optionen. Beim größten Abstand (Aufgabe 468: 10 Optionen, 360 Lösungen) sind es 643 gegen 794 Zweige, aber 453 gegen 464 Knoten ohne Leer. „K2 braucht nie weniger“ ist also eine Aussage über die Matrizen und Dienstpläne oben, keine über das Verfahren.

## Ehrliche Grenzen

* Es ist eine **eigene Fassung nach Art von Algorithmus M**. Knuths Programm kann anders zählen. Aushängungen und Speicherzugriffe auf Dancing Links sind nicht gemessen, **Zeiten werden nicht verglichen** (reines Python).
* Die Kodierungen hier sind nicht alle möglichen. Zählerketten, eine Ordnung über beide Seiten zugleich oder Vorverarbeitung sind nicht gemessen; **eine stärkere Kodierung oder Einstellung kann es geben**.
* Die Zahlen gelten für diese Aufgabenfamilien, diese Nummerierungen und diese Wahlregeln und für die Suche nach **allen** Lösungen.
* **Die Dienstpläne sind ausgedacht** (keine Schichtarten, Wünsche, Qualifikationen oder Kosten). Ohne die Ruheregel ist die Frage, ob es überhaupt einen Dienstplan gibt, ein Flussproblem mit Unter- und Obergrenzen (Lehrbuchwissen, hier nicht nachgerechnet); die [shift-demo](https://github.com/sebastian-hanisch/shift-demo) zeigt für einen verwandten Fall die totale Unimodularität. Die Demo handelt vom **Aufzählen**, nicht vom Finden.
* Die Kombination mit Farben (MCC mit Farben) ist nicht gebaut.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Die frühere Fassung liegt nicht in diesem Repo: Was sie rechnete und wann welche Fassung dazukam, lässt sich hier nicht nachprüfen. Die Zählungen der Folge „nach Item“ rechnet die Demo selbst.

* **Der faire Gegner ist stärker geworden.** Eine frühere Rechnung nummerierte die Kopien nach Item. Damit brauchte K2 bei den Matrizen das 1,13- bis 2,27-Fache der M-Knoten und bei den Intervall-Dienstplänen das 2,02- bis 7,39-Fache der Zweige (diese Werte stehen oben als „K2 nach Item“). Mit der abgestimmten Folge sind es 1,09 bis 2,12 und 1,82 bis 6,85. Auch K0 und K1 brauchen mit ihr bei den Matrizen weniger: beim 4×4 mit Summe 2 sind es 64 496 statt 68 792 (K0) und 628 statt 716 (K1).
* **Die Zahl „68 792 gegen 299“ taugt nur mit dem fairen Gegner daneben.** 68 792 ist der ungebrochene Gegner; selbst der faire Gegner in der alten Folge brauchte nur 380 Knoten.
* **Ein Verhältnis gemischter Einheiten wird nicht verwendet:** K2-Knoten mit Leer-Optionen gegen M-Knoten ohne Abschlüsse zählt auf der einen Seite die Entscheidung „keine weitere“ mit und auf der anderen nicht.
* **K2 schlank** (Rangschnitt, nur Nachbarpaare) kam beim Bau dazu: in Knoten fast gleich gut wie K2 (in den Dienstplan-Medianen höchstens 0,8 % mehr Zweige), mit höchstens so vielen Einträgen. Die Aussage über die Matrixeinträge nennt deshalb diese Fassung.
* **Eine Gegenprobe auf Zufallsaufgaben** zeigt, dass K2 nicht immer mehr braucht.

## Tests

581 Tests (einer davon wird immer übersprungen: die 6×6-Matrix ist für die Zeilenaufzählung zu groß; ohne die Quelle des Kerns neben dem Repo kommt der Kopier-Test dazu), Laufzeit seriell auf dem Entwicklungsrechner rund zwei Minuten:

* **Handrechnung je Einheit** am Handbeispiel (`test_core.py`, `test_kopien.py`): Prüfer, Verzweigungsgrad, die Wahlregeln mit allen Gleichstandsstufen, erste Optionen (jede Dreiermenge aus fünf genau einmal), Setzen und Zurücknehmen, Abschluss, Rangschnitt, Ordnungs-Items, K0-Zählformel; jeder Schalter der Kopien-Brechung ändert auf mindestens einer Aufgabe die Knotenzahl.
* **Orakel** (`test_oracle_ueberdeckung_vielfachheiten.py`): vier Wahlregeln, K1, K2, K2 schlank, die Schalter einzeln und die Vorzugsregel gegen die Aufzählung aller Teilmengen (200 Zufallsaufgaben mit Intervallen); K0 gegen Aufzählung und Zählformel (100 Aufgaben, beide Nummerierungen); Knoten und Abschlüsse gegen eine zweite Suche auf Python-Mengen; Dienstpläne ohne Ruheregel gegen eine dynamische Programmierung; Matrizen gegen Zeilenaufzählung; u = v = 1 gegen Algorithmus X.
* **Eigenschaften** (`test_eigenschaften_ueberdeckung_vielfachheiten.py`): Intervall erweitern oder eine Option hinzufügen verliert nie eine Lösung, Umnummerieren ändert die Lösungen nicht, alle Wahlregeln finden dieselben, eine unerfüllbare Untergrenze gibt keine.
* **Randfälle, Verdikte, Presets, Layout, AppTest** (jedes Preset, jede Aufgabe, beide Gegner, Eingabefehler, Budgetabbruch).
* **Claims** (`test_claims.py`): die Zahlen dieses README aus der vorgerechneten Datei; Handbeispiel, Matrizen und die kleinen Familien werden dabei live neu gerechnet, ebenso Stichproben der großen. Ausgenommen sind die gespeicherten K0-Läufe auf dem Handbeispiel, den Matrizen und dem Dienstplan 4×5; sie prüft nur `--check`.

Alle vorgerechneten Werte prüft `python tools/vfh_make_results.py --check` (einige Minuten).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit vier Experimenten |
| `vfh_modell.py` | Modell mit Intervallen und unabhängiger Prüfer |
| `vfh_suche.py` | Suche nach Art von Algorithmus M, vier Wahlregeln, Aufzeichnung |
| `vfh_kopien.py` | Item-Kopien K0, K1, K2 und die Suche darauf |
| `vfh_core.py` | Algorithmus X, Kopie aus algorithmus-x-demo (Kopier-Test) |
| `vfh_instanzen.py` | Handbeispiel, Matrizen, Dienstpläne, Zufallsaufgaben |
| `vfh_rng.py` | SplitMix64 |
| `vfh_aufgaben.py` | die Läufe für App, Tabellenwerkzeug und Tests |
| `vfh_evaluation.py` | Kennzahlen aus den Reihen, Verdikte als reine Funktionen |
| `vfh_visualization.py` | Plotly-Abbildungen und Tabellen |
| `vfh_pdf_export.py` | PDF zu Experiment 1 |
| `vfh_constants.py` | Familien, Regler-Grenzen, Budgets, Farben, Presets |
| `vfh_presets.py` | Permalink, Presets, Zufalls-Seed |
| `vfh_layout.py` | fester Kopf |
| `vfh_results.json` | vorgerechnete Zählungen |
| `tools/vfh_make_results.py` | Erzeuger der Datei mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Kein „bester Dienstplan“ und keine Kosten; zu Kosten siehe [gewichtete-ueberdeckung-demo](https://github.com/sebastian-hanisch/gewichtete-ueberdeckung-demo).
* Keine Farben; sie sind das Thema der [ueberdeckung-farben-demo](https://github.com/sebastian-hanisch/ueberdeckung-farben-demo).
* Algorithmus M auf Dancing Links und ein Vergleich in Aushängungen oder Zeiten.
* Eine DP oder CP als Zählverfahren (die DP dient nur als Orakel).
* Wer lernt welche Zusatzstation, steht in der [kreuzschulung-demo](https://github.com/sebastian-hanisch/kreuzschulung-demo); „höchstens k“ als Klauseln in der [kardinalitaet-kodieren-demo](https://github.com/sebastian-hanisch/kardinalitaet-kodieren-demo). Deren Konflikte werden nicht mit den Knoten hier verglichen.
* Die Vorzugsregel „erste offene Kopie“ ist kein eigener Regler; sie steht nur in den vorgerechneten Reihen.

## Lokal ausführen

Entwickelt und getestet mit Python 3.14; die CI läuft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).
