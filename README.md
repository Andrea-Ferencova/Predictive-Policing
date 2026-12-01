# Predictive-Policing

## Datenquellen

- **Kriminalitätsatlas** (Polizei Berlin): https://www.berlin.de/polizei/service/kriminalitaetsatlas/
- **PKS, Kreis-Falltabellen T01** (BKA):
  [2023](https://www.bka.de/DE/AktuelleInformationen/StatistikenLagebilder/PolizeilicheKriminalstatistik/PKS2023/PKSTabellen/KreisFalltabellen/kreisfalltabellen.html),
  [2024](https://www.bka.de/DE/AktuelleInformationen/StatistikenLagebilder/PolizeilicheKriminalstatistik/PKS2024/PKSTabellen/KreisFalltabellen/kreisfalltabellen.html),
  [2025](https://www.bka.de/DE/AktuelleInformationen/StatistikenLagebilder/PolizeilicheKriminalstatistik/PKS2025/pksTabellen_Interpretationshilfen/KreisFalltabellen/kreisfalltabellen.html) 
- **LOR-Bezirksregionen 2021** (Geoportal Berlin): https://daten.berlin.de/datensaetze/lebensweltlich-orientierte-raume-lor-01-01-2021-wfs-34c86848 (Liste der gültigen Bezirksregionen, dient dem Entfernen einiger Einträge im Atlas)

```
data/raw/
├── pks/
│   ├── 2023_KR-F-01-T01-Kreise-Faelle-HZ_xls.xlsx
│   ├── 2024_KR-F-01-T01-Kreise-Faelle-HZ_xls.xlsx
│   └── 2025_KR-F-01-T01-Kreise-Faelle-HZ_xls.xlsx
└── berlin/
    ├── kriminalitaetsatlas_2016_2025.xlsx
    └── lor_bezirksregionen.json
```

## Schnellstart

```bash
pip install -r requirements.txt
```
