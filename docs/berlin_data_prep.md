# Berlin-Vorverarbeitung: PKS + Atlas in eine JSON

**PKS** (Kalibrierung) und **Kriminalitätsatlas** (Validierung).

Aufruf:

```
python -m berlin_prep                    # -> data/processed/berlin_pks_atlas.json
python -m berlin_prep --out meine.json   # eigener Zielort
python -m berlin_prep --jahre 2024 2025  # andere Jahre (Vorgabe 2023-2025)
```


## 1. zwei Quellen, zwei Rollen


```
PKS (Delikt × Berlin, Gesamtzahl)  ──►  Kalibrierung   (Input:  "Wie viel")
          │
          ▼  Simulation
   Taten je Bezirksregion            (Output: "Wo wird eingebrochen")
          │
          ▼  Abgleich (NICHT eingefüttert)
Kriminalitätsatlas                 ──►  Validierung    (Prüfgröße: "Wo")
```

- **PKS** sagt, *wie viele* Taten je Delikt es in ganz Berlin gibt → Kalibrierungsziel.
- **Atlas** sagt, *wo* (in welcher Bezirksregion) die Taten real liegen → wird **bewusst** aus der
  Kalibrierung herausgehalten und dient nur zum Abgleich. Nur deshalb ist die räumliche
  Übereinstimmung ein echter Test und keine Tautologie.

`berlin_prep.py` sammelt **beide** Seiten in einer Datei, damit man den Input (PKS) und die
Prüfgröße (Atlas) nebeneinander sieht.

## 2. Welche Delikte — der Schnitt beider Quellen

Aufgenommen werden die Delikte, die in **beiden** Quellen vorkommen 

| Modell-Delikt | PKS-Schlüssel | Atlas-Spalte |
|---|---|---|
| `wohnungseinbruch` | `435*00` | `wohnraumeinbruch` |
| `fahrraddiebstahl` | `***300` | `fahrraddiebstahl` |
| `kfz_diebstahl` | `*50*00` | `diebstahlanauskfz` |
| `sachbeschaedigung` | `674000` | `sachbeschdigunginsgesamt` |

Ladendiebstahl und Taschendiebstahl fehlen im Atlas und bleiben deshalb hier außen vor.

## 4. Aufbau der erzeugten JSON

```jsonc
{
  "stadt": "Berlin",
  "kreis_schluessel": "11000",
  "jahre": [2023, 2024, 2025],
  "einwohner": 3700966,            // aus der PKS zurückgerechnet
  "n_bezirksregionen": 143,

  "delikte": {                     // ── PKS: "Wie viel" (Kalibrierung) ──
    "wohnungseinbruch": {
      "schluessel": "435*00",
      "straftat": "Wohnungseinbruchdiebstahl §§ 244 Abs. 1 Nr. 3 und Abs. 4,  244a StGB",
      "atlas_spalte": "wohnraumeinbruch",
      "hz_mittel": 247.5,          // Fälle pro 100.000 Einwohnern
      "faelle_jahr": 9161.6,       // Fälle pro Jahr
      "rate_tag": 25.1,            // Fälle pro Tag   
      "aq": 0.09,                  // Aufklärungsquote
      "versuch_anteil": 0.459,
      "atlas_faelle_summe": 9141.3 // Gegenprobe gegen faelle_jahr
    }
    // ... fahrraddiebstahl, kfz_diebstahl, sachbeschaedigung
  },

  "bezirksregionen": {             // ── Atlas: "Wo" (Validierung, Holdout) ──
    "011001": {
      "name": "Tiergarten Süd",
      "wohnungseinbruch": 34.33,
      "fahrraddiebstahl": 305.67,
      "kfz_diebstahl": 309.67,
      "sachbeschaedigung": 335.67
    }
    // ... 143 Regionen
  }
}
```


- **`delikte`** ist der Kalibrierungs-Input: die Berlin-Gesamtzahlen je Delikt.
- **`bezirksregionen`** ist die Prüfgröße: die reale räumliche Verteilung laut Atlas — die das Modell
  *reproduzieren* soll, ohne sie je als Eingabe gesehen zu haben.

## 5. Beispielergebnis (2023-2025)

| Delikt | PKS Fälle/Jahr | Atlas-Summe | AQ | Versuchsanteil |
|---|---:|---:|---:|---:|
| Wohnungseinbruch | 9.162 | 9.141 | 0,09 | 0,459 |
| Fahrraddiebstahl | 26.150 | 25.121 | 0,05 | 0,032 |
| Kfz-Diebstahl | 36.231 | 34.254 | 0,05 | 0,137 |
| Sachbeschädigung | 45.732 | 43.791 | 0,22 | 0,022 |

PKS-Fälle und Atlas-Summe stimmen je Delikt nahezu überein (die Atlas-Summe ist leicht kleiner, weil
sie nur die 143 Regionen zählt, ohne „nicht zuzuordnen") — die beiden unabhängigen Quellen sind also
konsistent.

