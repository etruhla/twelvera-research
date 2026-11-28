"""Výběr 200 největších měst z GeoNames cities15000 pro D4 (článek B).

Zdroj: GeoNames, https://download.geonames.org/export/dump/cities15000.zip,
licence CC BY 4.0 (uvést „GeoNames, geonames.org" v Data availability).

Bereme jen obydlená místa, ne části měst (feature code PPLX a historická
PPLH/PPLQ vyřazujeme), jinak by se jedno město počítalo víckrát přes své
obvody. Populace je populace sídla podle GeoNames, ne metropolitní oblasti;
váha je tedy hrubá, ale pochází z veřejného zdroje a je reprodukovatelná.

  python3 -I vyber_mest.py /cesta/cities15000.txt > mesta-200.csv
"""
import csv
import sys

EXCLUDE = {"PPLX", "PPLH", "PPLQ", "PPLW"}
rows = []
with open(sys.argv[1], encoding="utf-8") as f:
    for line in f:
        c = line.rstrip("\n").split("\t")
        if c[6] != "P" or c[7] in EXCLUDE:
            continue
        rows.append((int(c[14]), int(c[0]), c[2], c[8], float(c[4]), float(c[5]), c[7]))
# Pořadí při shodné populaci dorovná geonameid, aby výběr nezávisel na pořadí řádků.
rows.sort(key=lambda r: (-r[0], r[1]))
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["geonameid", "name", "country", "latitude_deg", "longitude_deg", "population", "feature_code"])
for pop, gid, name, cc, lat, lon, fc in rows[:200]:
    w.writerow([gid, name, cc, f"{lat:.5f}", f"{lon:.5f}", pop, fc])
