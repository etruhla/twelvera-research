"""Třetí nezávislý výpočet poloh pro studii A: Swiss Ephemeris (Astrodienst).

Proč: Swiss Ephemeris je knihovna, kterou počítá většina astrologického
softwaru, takže astrologický recenzent zná její čísla. Skyfield
(vypocet_a.py) je astronomická kontrola, tohle je kontrola proti „běžnému
astrologickému programu“. Přiřazení aspektů a tabulky O/E se počítají stejným
kódem jako u Skyfieldu (vypocet_a.py), ne kódem studie A.

Použití:
    python3 vypocet_a_swisseph.py ADRESAR_EFEMERID D1.bin VYSTUPNI_ADRESAR OE_STUDIE_A.csv [moshier]

ADRESAR_EFEMERID obsahuje sepl_18.se1 a semo_18.se1 (github.com/aloistr/swisseph,
adresář ephe). S argumentem moshier se soubory nepoužijí a počítá se vestavěnou
analytickou teorií (přesnost kolem 1″, Luna několik ″).
Licence Swiss Ephemeris: AGPL nebo komerční; skript ji jen volá.
"""
import sys

import numpy as np
import swisseph as swe

import vypocet_a as va

SWE_BODIES = [swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS, swe.JUPITER,
              swe.SATURN, swe.URANUS, swe.NEPTUNE, swe.PLUTO]


def longitudes(unix, moshier):
    flag = swe.FLG_MOSEPH if moshier else swe.FLG_SWIEPH
    out = np.zeros((len(unix), 10))
    for n, u in enumerate(unix):
        sec = np.floor(u)
        t = np.datetime64(int(sec), 's').astype(object)
        # utc_to_jd převádí UTC na UT1 i se skokem přestupných sekund.
        _, jd_ut = swe.utc_to_jd(t.year, t.month, t.day, t.hour, t.minute,
                                 t.second + (u - sec), swe.GREG_CAL)
        for j, body in enumerate(SWE_BODIES):
            xx, ret = swe.calc_ut(jd_ut, body, flag)
            if moshier is False and ret & swe.FLG_MOSEPH:
                raise SystemExit('Swiss Ephemeris nenašla soubory efemerid, počítala by Moshierem')
            out[n, j] = xx[0]
    return out


def main():
    ephe, d1_path, out_dir, oe_path = sys.argv[1:5]
    moshier = len(sys.argv) > 5 and sys.argv[5] == 'moshier'
    swe.set_ephe_path(ephe)
    unix = np.fromfile(d1_path, '<f8').reshape(-1, 21)[:, 0]
    lon = longitudes(unix, moshier)
    tag = 'moshier' if moshier else 'swisseph'
    np.save('%s/polohy_%s.npy' % (out_dir, tag), lon)
    rows = va.oe_rows(lon)
    va.write_rows(rows, '%s/oe_%s.csv' % (out_dir, tag))
    va.compare(lon, d1_path, rows, oe_path, out_dir, tag)


if __name__ == '__main__':
    main()
