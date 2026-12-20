#!/usr/bin/env python3
"""
Loto 6/49 – generator, calculator de șanse și simulator.

ATENȚIE: niciun program nu poate prezice extragerile. Fiecare combinație
are exact aceeași șansă (1 la 13.983.816 pentru 6 numere). Ce face acest
program:
  1. generează combinații cu adevărat aleatoare și le evită pe cele pe care
     le joacă mulți oameni (nu crește șansa de câștig, dar dacă câștigi,
     împarți premiul cu mai puțini);
  2. calculează exact probabilitățile pe fiecare categorie de câștig;
  3. simulează mulți ani de jucat, ca să vezi cât cheltui și cât câștigi.

Nu are nevoie de biblioteci externe. Exemple:
  python3 loto649.py genereaza --variante 5
  python3 loto649.py sanse
  python3 loto649.py simulare --ani 10 --variante 2
  python3 loto649.py verifica 3 11 24 35 40 47
"""

import argparse
import random
import secrets
from math import comb

NUMERE = 49
EXTRASE = 6
TOTAL_COMBINATII = comb(NUMERE, EXTRASE)  # 13.983.816

# Valori ESTIMATIVE – modifică-le după tariful și premiile reale ale loteriei.
# Categoriile I și II sunt reportate/variabile; valorile de aici sunt doar
# ordine de mărime folosite în simulare.
PRET_VARIANTA = 7.5  # lei / variantă (verifică prețul actual)
PREMII_ESTIMATE = {
    6: 5_000_000.0,  # Categoria I (6 numere) – în realitate depinde de report
    5: 10_000.0,     # Categoria II (5 numere)
    4: 150.0,        # Categoria III (4 numere)
    3: 30.0,         # Categoria IV (3 numere)
}
EXTRAGERI_PE_AN = 104  # 2 extrageri pe săptămână (joi și duminică)

NUMERE_NOROCOASE = {3, 7, 9, 11, 13, 17, 21}
COLOANE_BILET = 7  # biletul este o grilă 7 x 7


def fmt(x: float, zecimale: int = 0) -> str:
    """Format românesc: 13.983.816 sau 1.032,4."""
    t = f"{x:,.{zecimale}f}"
    return t.replace(",", "_").replace(".", ",").replace("_", ".")


# ---------------------------------------------------------------------------
# Probabilități
# ---------------------------------------------------------------------------

def probabilitate_potriviri(k: int) -> float:
    """Probabilitatea de a nimeri exact k numere cu o variantă (hipergeometric)."""
    return comb(EXTRASE, k) * comb(NUMERE - EXTRASE, EXTRASE - k) / TOTAL_COMBINATII


def afiseaza_sanse(pret: float) -> None:
    print(f"Loto 6/49 – {fmt(TOTAL_COMBINATII)} combinații posibile\n")
    print(f"{'Numere':>7} | {'Categorie':>9} | {'Șansă: 1 la':>14} | {'Probabilitate':>13}")
    print("-" * 54)
    categorii = {6: "I", 5: "II", 4: "III", 3: "IV"}
    sansa_vreun_premiu = 0.0
    for k in range(6, -1, -1):
        p = probabilitate_potriviri(k)
        if k >= 3:
            sansa_vreun_premiu += p
        cat = categorii.get(k, "-")
        print(f"{k:>7} | {cat:>9} | {fmt(1 / p, 1):>14} | {fmt(p * 100, 8) + '%':>13}")
    print("-" * 54)
    print(f"Șansa de a câștiga orice premiu (3+): 1 la {fmt(1 / sansa_vreun_premiu, 1)}")

    valoare = sum(probabilitate_potriviri(k) * v for k, v in PREMII_ESTIMATE.items())
    print(f"\nValoarea așteptată a unei variante (cu premiile estimate): "
          f"{fmt(valoare, 2)} lei, la un preț de {fmt(pret, 2)} lei")
    print(f"=> în medie pierzi {fmt(pret - valoare, 2)} lei "
          f"({(pret - valoare) / pret:.0%}) la fiecare variantă jucată.")


# ---------------------------------------------------------------------------
# Generare de combinații mai puțin populare
# ---------------------------------------------------------------------------

def scor_popularitate(comb_: list[int]) -> tuple[int, list[str]]:
    """Cât de „populară” pare o combinație. 0 = nimic suspect. Mai mare = mai rău."""
    motive = []
    scor = 0
    s = sorted(comb_)

    if all(n <= 31 for n in s):
        scor += 3
        motive.append("toate numerele ≤ 31 (arată ca date de naștere)")
    elif sum(n <= 12 for n in s) >= 4:
        scor += 1
        motive.append("multe numere ≤ 12 (luni din an)")

    # numere consecutive
    cel_mai_lung = cur = 1
    for a, b in zip(s, s[1:]):
        cur = cur + 1 if b == a + 1 else 1
        cel_mai_lung = max(cel_mai_lung, cur)
    if cel_mai_lung >= 3:
        scor += cel_mai_lung - 2
        motive.append(f"{cel_mai_lung} numere consecutive")

    # progresie aritmetică (ex. 5-10-15-20-25-30)
    pasi = {b - a for a, b in zip(s, s[1:])}
    if len(pasi) == 1:
        scor += 5
        motive.append("progresie aritmetică")

    # tipare pe bilet: aceeași linie sau aceeași coloană din grila 7x7
    linii = [(n - 1) // COLOANE_BILET for n in s]
    coloane = [(n - 1) % COLOANE_BILET for n in s]
    if max(linii.count(x) for x in linii) >= 4:
        scor += 2
        motive.append("4+ numere pe aceeași linie a biletului")
    if max(coloane.count(x) for x in coloane) >= 4:
        scor += 2
        motive.append("4+ numere pe aceeași coloană a biletului")

    # aceeași ultimă cifră
    cifre = [n % 10 for n in s]
    if max(cifre.count(c) for c in cifre) >= 4:
        scor += 1
        motive.append("4+ numere cu aceeași ultimă cifră")

    # numere „norocoase”
    norocoase = sum(n in NUMERE_NOROCOASE for n in s)
    if norocoase >= 3:
        scor += 1
        motive.append(f"{norocoase} numere „norocoase” (3, 7, 13 ...)")

    return scor, motive


def combinatie_aleatoare(rng) -> list[int]:
    return sorted(rng.sample(range(1, NUMERE + 1), EXTRASE))


def genereaza(variante: int, evita_populare: bool = True) -> list[list[int]]:
    """Generează variante cu sursa de aleatoriu a sistemului de operare."""
    rng = secrets.SystemRandom()
    rezultat: list[list[int]] = []
    while len(rezultat) < variante:
        c = combinatie_aleatoare(rng)
        if evita_populare and scor_popularitate(c)[0] > 0:
            continue
        if c not in rezultat:
            rezultat.append(c)
    return rezultat


# ---------------------------------------------------------------------------
# Simulare
# ---------------------------------------------------------------------------

def simulare(ani: int, variante: int, pret: float, seed: int | None) -> None:
    rng = random.Random(seed)
    extrageri = ani * EXTRAGERI_PE_AN
    bilete = [set(c) for c in genereaza(variante)]  # aceleași numere mereu

    contor = {k: 0 for k in range(EXTRASE + 1)}
    cheltuit = castigat = 0.0
    for _ in range(extrageri):
        extras = set(rng.sample(range(1, NUMERE + 1), EXTRASE))
        for b in bilete:
            k = len(b & extras)
            contor[k] += 1
            castigat += PREMII_ESTIMATE.get(k, 0.0)
            cheltuit += pret

    total_variante = extrageri * variante
    print(f"Simulare: {ani} ani × {EXTRAGERI_PE_AN} extrageri × {variante} variante "
          f"= {fmt(total_variante)} variante jucate\n")
    print("Variantele jucate la fiecare extragere:")
    for b in bilete:
        print("   ", " - ".join(f"{n:2d}" for n in sorted(b)))
    print(f"\n{'Numere':>7} | {'De câte ori':>11} | {'Așteptat în medie':>18}")
    print("-" * 44)
    for k in range(6, 2, -1):
        asteptat = total_variante * probabilitate_potriviri(k)
        print(f"{k:>7} | {contor[k]:>11} | {fmt(asteptat, 2):>18}")
    print("-" * 44)
    print(f"Cheltuit: {fmt(cheltuit, 2)} lei")
    print(f"Câștigat: {fmt(castigat, 2)} lei")
    bilant = castigat - cheltuit
    print(f"Bilanț:   {'+' if bilant >= 0 else '-'}{fmt(abs(bilant), 2)} lei")
    if contor[6] == 0:
        ani_medii = TOTAL_COMBINATII / (variante * EXTRAGERI_PE_AN)
        print(f"\nCu {variante} variante pe extragere, ai avea nevoie în medie de "
              f"~{fmt(ani_medii)} ani pentru un 6.")


# ---------------------------------------------------------------------------
# Interfață în linia de comandă
# ---------------------------------------------------------------------------

def numar_valid(text: str) -> int:
    n = int(text)
    if not 1 <= n <= NUMERE:
        raise argparse.ArgumentTypeError(f"numărul trebuie să fie între 1 și {NUMERE}")
    return n


def main() -> None:
    p = argparse.ArgumentParser(description="Loto 6/49: generator, șanse, simulare.")
    p.add_argument("--pret", type=float, default=PRET_VARIANTA,
                   help=f"prețul unei variante, în lei (implicit {PRET_VARIANTA})")
    sub = p.add_subparsers(dest="comanda", required=True)

    g = sub.add_parser("genereaza", help="generează variante aleatoare")
    g.add_argument("--variante", type=int, default=1)
    g.add_argument("--fara-filtru", action="store_true",
                   help="nu evita combinațiile populare")

    sub.add_parser("sanse", help="afișează probabilitățile și valoarea așteptată")

    s = sub.add_parser("simulare", help="simulează mulți ani de jucat")
    s.add_argument("--ani", type=int, default=10)
    s.add_argument("--variante", type=int, default=1, help="variante pe extragere")
    s.add_argument("--seed", type=int, default=None,
                   help="pentru rezultate reproductibile")

    v = sub.add_parser("verifica", help="cât de „populară” e o combinație a ta")
    v.add_argument("numere", type=numar_valid, nargs=EXTRASE)

    a = p.parse_args()

    if a.comanda == "genereaza":
        for i, c in enumerate(genereaza(a.variante, not a.fara_filtru), 1):
            print(f"Varianta {i}: " + " - ".join(f"{n:2d}" for n in c))
        print("\nȘansa la 6 numere rămâne 1 la 13.983.816 pentru fiecare variantă.")
    elif a.comanda == "sanse":
        afiseaza_sanse(a.pret)
    elif a.comanda == "simulare":
        simulare(a.ani, a.variante, a.pret, a.seed)
    elif a.comanda == "verifica":
        if len(set(a.numere)) != EXTRASE:
            p.error("cele 6 numere trebuie să fie diferite")
        scor, motive = scor_popularitate(a.numere)
        if scor == 0:
            print("Combinație fără tipare evidente: puțini oameni ar alege-o.")
        else:
            print(f"Scor de popularitate: {scor} (mai mare = jucată de mai mulți)")
            for m in motive:
                print("  -", m)
        print("Indiferent de scor, șansa de câștig este aceeași.")


if __name__ == "__main__":
    main()
