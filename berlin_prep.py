"""
Aufruf:
  python berlin_prep.py
  python berlin_prep.py --out meine.json --jahre 2024 2025
  python berlin_prep.py --pks-dir PFAD --berlin-dir PFAD
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

# --- Pfade (Vorgaben, per CLI überschreibbar) --------------------------------
BASE = Path(__file__).resolve().parent
PKS_DIR = BASE / "data" / "raw" / "pks"
BERLIN_DIR = BASE / "data" / "raw" / "berlin"
OUT_STANDARD = BASE / "data" / "processed" / "berlin_pks_atlas.json"

KREIS_BERLIN = "11000"  # Berlin, kreisfreie Stadt: PKS-Fallzahlen gelten direkt
JAHRE = (2023, 2024, 2025)

# Modell-Delikt -> (PKS-Schlüssel, Atlas-Spalte normalisiert). Nur diese vier stehen in beiden Quellen.
DELIKTE = {
    "wohnungseinbruch":  ("435*00", "wohnraumeinbruch"),
    "fahrraddiebstahl":  ("***300", "fahrraddiebstahl"),
    "kfz_diebstahl":     ("*50*00", "diebstahlanauskfz"),
    "sachbeschaedigung": ("674000", "sachbeschdigunginsgesamt"),
}


def _norm(text: str) -> str:
    """Spaltentitel vereinheitlichen: klein, nur Buchstaben (Umlaute/Zeichen fallen weg)."""
    return re.sub(r"[^a-z/]", "", str(text).lower()).replace("/", "")


# --- PKS: "Wie viel" je Delikt in ganz Berlin --------------------------------
def lese_kreistabelle(jahr: int, pks_dir: Path) -> pd.DataFrame:
    pfad = pks_dir / f"{jahr}_KR-F-01-T01-Kreise-Faelle-HZ_xls.xlsx"
    df = pd.read_excel(pfad, header=None, skiprows=9, dtype={0: str, 2: str})
    df = df.rename(columns={0: "schluessel", 1: "straftat", 2: "kreis_schluessel", 3: "kreis",
                            5: "faelle", 6: "hz", 8: "versuch_pct", 12: "aq"})
    df["schluessel"] = df["schluessel"].str.strip()
    df["kreis_schluessel"] = df["kreis_schluessel"].str.strip()
    df["jahr"] = jahr
    return df


def pks_berlin(jahre, pks_dir: Path):
    vorhanden = [j for j in jahre if (pks_dir / f"{j}_KR-F-01-T01-Kreise-Faelle-HZ_xls.xlsx").exists()]
    if not vorhanden:
        raise FileNotFoundError(f"Keine PKS-Kreistabelle in {pks_dir}")
    kreis = pd.concat([lese_kreistabelle(j, pks_dir) for j in vorhanden], ignore_index=True)
    ms = kreis[kreis["kreis_schluessel"] == KREIS_BERLIN]
    if ms.empty:
        raise ValueError(f"Kreis {KREIS_BERLIN} (Berlin) fehlt in der Kreistabelle")
    # Einwohner, mit denen die PKS rechnet: Fälle / HZ * 100.000 (Zeile "Straftaten insgesamt")
    z0 = ms[ms["schluessel"] == "------"]
    einwohner = int(round(float((z0["faelle"].astype(float) / z0["hz"].astype(float)).mean()) * 100_000))

    delikte: dict[str, dict] = {}
    for name, (schluessel, atlas_sp) in DELIKTE.items():
        z = ms[ms["schluessel"] == schluessel]
        if z.empty:
            raise ValueError(f"Schlüssel {schluessel} ({name}) fehlt in der Berliner Kreistabelle")
        hz = float(z["hz"].mean())
        faelle = hz * einwohner / 100_000
        delikte[name] = dict(
            schluessel=schluessel, straftat=str(z["straftat"].iloc[-1]), atlas_spalte=atlas_sp,
            hz_mittel=round(hz, 3), faelle_jahr=round(faelle, 3), rate_tag=round(faelle / 365, 5),
            aq=round(float(z["aq"].mean()) / 100, 4),
            versuch_anteil=round(float(pd.to_numeric(z["versuch_pct"], errors="coerce").mean()) / 100, 4),
        )
    return einwohner, delikte, sorted(int(j) for j in ms["jahr"].unique())


# --- Atlas: "Wo" je Bezirksregion --------------------------------------------
def lade_atlas(jahre, berlin_dir: Path):
    lor = json.loads((berlin_dir / "lor_bezirksregionen.json").read_text(encoding="utf-8"))
    namen = {f["properties"]["bzr_id"].strip(): f["properties"]["bzr_name"] for f in lor["features"]}
    gueltig = set(namen)  # nur die 143 Bezirksregionen (ohne Bezirkssummen / "nicht zuzuordnen")
    auswahl = {atlas_sp: name for name, (sch, atlas_sp) in DELIKTE.items()}
    spalten = list(DELIKTE)

    tabellen = []
    for jahr in jahre:
        df = pd.read_excel(berlin_dir / "kriminalitaetsatlas_2016_2025.xlsx",
                           f"Fallzahlen_{jahr}", header=None, dtype={0: str})
        kopf = [_norm(c) for c in df.iloc[4]]
        df = df.iloc[5:].copy()
        df.columns = kopf
        df = df.rename(columns={kopf[0]: "bzr_id"})
        df["bzr_id"] = df["bzr_id"].str.strip()
        fehlt = set(auswahl) - set(df.columns)
        if fehlt:
            raise ValueError(f"Spalten {fehlt} fehlen im Atlas {jahr}")
        df = df[["bzr_id"] + list(auswahl)].rename(columns=auswahl)
        tabellen.append(df)

    atlas = pd.concat(tabellen)
    atlas[spalten] = atlas[spalten].astype(float)
    atlas = atlas[atlas["bzr_id"].isin(gueltig)]
    mittel = atlas.groupby("bzr_id")[spalten].mean()

    regionen = {bzr: dict(name=namen.get(bzr, ""), **{d: round(float(v[d]), 2) for d in spalten})
                for bzr, v in mittel.iterrows()}
    summen = {d: round(float(mittel[d].sum()), 1) for d in spalten}
    return regionen, summen


def baue(jahre=JAHRE, pks_dir=PKS_DIR, berlin_dir=BERLIN_DIR) -> dict:
    einwohner, delikte, jahre_da = pks_berlin(jahre, pks_dir)
    regionen, atlas_summen = lade_atlas(jahre, berlin_dir)
    for name in DELIKTE:
        delikte[name]["atlas_faelle_summe"] = atlas_summen[name]  # Gegenprobe zur PKS-Fallzahl
    return dict(
        stadt="Berlin", kreis_schluessel=KREIS_BERLIN, jahre=jahre_da, einwohner=einwohner,
        n_bezirksregionen=len(regionen),
        delikte=delikte, bezirksregionen=regionen,
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=OUT_STANDARD)
    p.add_argument("--jahre", type=int, nargs="+", default=list(JAHRE))
    p.add_argument("--pks-dir", type=Path, default=PKS_DIR)
    p.add_argument("--berlin-dir", type=Path, default=BERLIN_DIR)
    args = p.parse_args()

    daten = baue(tuple(args.jahre), args.pks_dir, args.berlin_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(daten, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"{args.out} geschrieben - Berlin, {daten['einwohner']} EW, "
          f"{daten['n_bezirksregionen']} Bezirksregionen, Jahre {daten['jahre']}")
    print(f"{'Delikt':18s} {'Schluessel':10s} {'PKS Faelle/J':>12s} {'Atlas sum':>10s} "
          f"{'AQ':>5s} {'Versuch':>8s}")
    for name, d in daten["delikte"].items():
        print(f"{name:18s} {d['schluessel']:10s} {d['faelle_jahr']:12.1f} {d['atlas_faelle_summe']:10.1f} "
              f"{d['aq']:5.2f} {d['versuch_anteil']:8.3f}")


if __name__ == "__main__":
    main()
