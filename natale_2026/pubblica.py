#!/usr/bin/env python3
"""Prepara le email di Natale 2026 per il gestionale: immagini online, HTML pronto da incollare.

Nei file di lavoro (natale_2026_NN.html) le illustrazioni hanno un indirizzo locale, src="img/...":
va bene per lavorarci, ma nel gestionale e nella posta non si vedono. Questo script:

  python3 pubblica.py elenco      mostra quali immagini usa ogni email e l'indirizzo che avranno online
  python3 pubblica.py prepara     copia quelle immagini nella cartella del sito (public/email/natale-2026/)
                                  Poi il sito va pubblicato (./deploy.sh nel progetto mobilitas-sito-web).
  python3 pubblica.py esporta     controlla che ogni immagine risponda online e scrive in da_incollare/
                                  una copia di ogni email con gli indirizzi pubblici: è quella da incollare.

Ogni immagine online ha nel nome un pezzo della sua impronta (testata_00-1a2b3c4d.jpg): se un disegno
cambia, cambia anche l'indirizzo, così la posta non mostra la versione vecchia tenuta in memoria.
"""
import glob
import hashlib
import os
import re
import shutil
import sys
import urllib.request

QUI = os.path.dirname(os.path.abspath(__file__))
SITO = os.path.normpath(os.path.join(QUI, "..", "..", "mobilitas-sito-web", "public", "email", "natale-2026"))
BASE = "https://www.studiomobilitas.it/email/natale-2026/"
USCITA = os.path.join(QUI, "da_incollare")
SRC = re.compile(r'src="(img/[^"]+)"')


def email():
    return sorted(glob.glob(os.path.join(QUI, "natale_2026_*.html")))


def senza_commenti(html):
    return re.sub(r"<!--(?!\[if).*?-->", "", html, flags=re.S)


def nome_online(rel):
    """img/testata_00.jpg -> testata_00-1a2b3c4d.jpg (8 cifre dell'impronta del file)."""
    with open(os.path.join(QUI, rel), "rb") as fh:
        impronta = hashlib.sha256(fh.read()).hexdigest()[:8]
    base, ext = os.path.splitext(os.path.basename(rel))
    return f"{base}-{impronta}{ext}"


def usate(percorso):
    return sorted(set(SRC.findall(senza_commenti(open(percorso, encoding="utf-8").read()))))


def elenco():
    for p in email():
        print(os.path.basename(p))
        for rel in usate(p):
            print(f"   {rel:28s} -> {BASE}{nome_online(rel)}")


def prepara():
    os.makedirs(SITO, exist_ok=True)
    tutte = sorted({rel for p in email() for rel in usate(p)})
    for rel in tutte:
        dest = os.path.join(SITO, nome_online(rel))
        if not os.path.exists(dest):
            shutil.copyfile(os.path.join(QUI, rel), dest)
            print("copiata  ", os.path.relpath(dest, os.path.dirname(SITO)))
    print(f"{len(tutte)} immagini in {SITO}")


def online(url, attesi):
    """Vero solo se l'indirizzo restituisce proprio quell'immagine (il sito risponde 200 anche ai file che non esistono)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "controllo-immagini"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.headers.get("Content-Type", "").startswith("image/") and len(r.read()) == attesi
    except Exception:
        return False


def esporta(solo=None):
    os.makedirs(USCITA, exist_ok=True)
    visti, errori = {}, 0
    for p in email():
        nome = os.path.basename(p)
        if solo and not any(s in nome for s in solo):
            continue
        html = open(p, encoding="utf-8").read()
        mancanti = []
        for rel in usate(p):
            url = BASE + nome_online(rel)
            if url not in visti:
                visti[url] = online(url, os.path.getsize(os.path.join(QUI, rel)))
            if not visti[url]:
                mancanti.append(rel)
        if mancanti:
            errori += 1
            vecchio = os.path.join(USCITA, nome)
            if os.path.exists(vecchio):
                os.remove(vecchio)  # mai lasciare in giro una copia che punta a immagini non online
            print(f"NON PRONTA  {nome}: non ancora online {', '.join(mancanti)}")
            continue
        fuori = SRC.sub(lambda m: f'src="{BASE}{nome_online(m.group(1))}"', html)
        assert 'src="img/' not in senza_commenti(fuori)
        open(os.path.join(USCITA, nome), "w", encoding="utf-8").write(fuori)
        print(f"pronta      da_incollare/{nome}  ({len(usate(p))} immagini online, {len(fuori.encode()) / 1024:.0f} KB)")
    return errori


if __name__ == "__main__":
    cosa = sys.argv[1] if len(sys.argv) > 1 else "elenco"
    if cosa == "elenco":
        elenco()
    elif cosa == "prepara":
        prepara()
    elif cosa == "esporta":
        sys.exit(1 if esporta(sys.argv[2:]) else 0)
    else:
        sys.exit(__doc__)
