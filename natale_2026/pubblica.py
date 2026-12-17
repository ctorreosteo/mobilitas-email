#!/usr/bin/env python3
"""Prepara le email di Natale 2026 per il gestionale: immagini online, HTML pronto da incollare.

Nei file di lavoro (natale_2026_NN.html) le illustrazioni hanno un indirizzo locale, src="img/...":
va bene per lavorarci, ma nel gestionale e nella posta non si vedono. Questo script:

  python3 pubblica.py elenco      mostra quali immagini usa ogni email e l'indirizzo che avranno online
  python3 pubblica.py prepara     copia quelle immagini nella cartella del sito (public/email/natale-2026/)
                                  Poi il sito va pubblicato (./deploy.sh nel progetto mobilitas-sito-web).
  python3 pubblica.py esporta     controlla che ogni immagine risponda online e scrive in da_incollare/
                                  una copia di ogni email con gli indirizzi pubblici: è quella da incollare.
  python3 pubblica.py controlla   controlla che il codice di ogni email vada bene per tutti i programmi di posta
                                  (Gmail, Yahoo, Outlook, Libero...): peso, righe troppo lunghe, cose non ammesse.

La copia di da_incollare/ è anche «messa in sicurezza» per la posta: senza le note di lavoro, con le lettere
accentate scritte come codici (così non dipende dalla codifica di chi spedisce) e con righe corte.
I server di posta accettano righe di 998 caratteri al massimo: una riga più lunga può essere spezzata a metà
di un comando e l'email arriva rotta o incompleta (era successo con le email del Black Friday).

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


# ---------------------------------------------------------------- codice sicuro per la posta

PESO_MAX_KB = 90      # Gmail taglia i messaggi oltre 102 KB («Messaggio troncato»): si resta sotto con margine
RIGA_MAX = 600        # i server di posta accettano righe di 998 byte al massimo: si resta molto sotto
RIGA_IDEALE = 300
STYLE_MAX = 8000      # Gmail scarta un blocco <style> più lungo di 8192 caratteri

PEZZI = re.compile(r"(<!--\[if[^\]]*\]>(?:<!-->)?|<!--<!\[endif\]-->|<!\[endif\]-->|<!--.*?-->|<[^<>]+>)", re.S)
# prima di questi comandi si può andare a capo senza cambiare niente di quello che si vede
A_CAPO_PRIMA = {"table", "tr", "td", "th", "tbody", "thead", "p", "div", "center", "html", "head", "body", "meta", "link",
                "title", "style", "xml", "noscript", "v:roundrect", "w:anchorlock", "o:officedocumentsettings"}


def _nome(pezzo):
    m = re.match(r"</?([a-zA-Z0-9:]+)", pezzo)
    return m.group(1).lower() if m else ""


def _a_capo_sicuro(pezzo, prima):
    if pezzo.startswith("<!--") or pezzo.startswith("<![endif]"):
        return True
    if not pezzo.startswith("<"):
        return False
    if _nome(pezzo) in A_CAPO_PRIMA:
        return True
    if _nome(prima) == "br":
        return True  # dopo un a capo scritto, lo spazio non si vede
    return _nome(pezzo) in ("img", "a", "span") and _nome(prima) == "td" and not prima.startswith("</")


def _a_pezzi(testo, limite):
    """Un comando o un testo troppo lungo, spezzato in punti che non cambiano quello che si vede."""
    if len(testo.encode()) <= limite:
        return [testo]
    if testo.startswith("<") and ' style="' in testo:
        testa, coda = testo.split(' style="', 1)
        return [testa, ' style="' + coda]
    if not testo.startswith("<"):
        if " " in testo.strip():
            # si cambia uno spazio con un a capo: per chi legge è la stessa cosa (gli spazi in testa e in coda restano)
            parole = testo.split(" ")
            fuori, lungo = parole[0], len(parole[0].encode())
            for parola in parole[1:]:
                n = len(parola.encode())
                if lungo and parola and lungo + 1 + n > limite:
                    fuori += "\n" + parola
                    lungo = n
                else:
                    fuori += " " + parola
                    lungo += 1 + n
            return [x for r in fuori.split("\n") for x in (_a_pezzi(r, limite) if " " not in r.strip() else [r])]
        coppia = "&zwnj;&nbsp;"  # il riempitivo dell'anteprima nascosta
        if coppia in testo:
            n = max(1, limite // len(coppia))
            parti = testo.split(coppia)
            return [coppia.join(parti[i:i + n]) + (coppia if i + n < len(parti) else "") for i in range(0, len(parti), n)]
    return [testo]


def accorcia_righe(html, limite=RIGA_IDEALE):
    """Va a capo nelle righe troppo lunghe, solo dove non cambia niente di quello che si vede."""
    fuori = []
    for riga in html.split("\n"):
        if len(riga.encode()) <= limite:
            fuori.append(riga)
            continue
        rientro = riga[:len(riga) - len(riga.lstrip(" "))]
        attuale, prima = "", ""
        for pezzo in PEZZI.split(riga.strip(" ")):
            if not pezzo:
                continue
            if attuale and len((attuale + pezzo).encode()) > limite and _a_capo_sicuro(pezzo, prima):
                fuori.append(rientro + attuale)
                attuale = ""
            parti = _a_pezzi(pezzo, limite) if len(pezzo.encode()) > limite else [pezzo]
            if len(parti) > 1:
                if attuale:
                    parti[0] = attuale + parti[0]
                fuori.extend(rientro + x for x in parti[:-1])
                attuale = parti[-1]
            else:
                attuale += pezzo
            prima = pezzo
        if attuale:
            fuori.append(rientro + attuale)
    return "\n".join(fuori)


def via_le_note(html):
    """Toglie le note di lavoro (i commenti), ma non i comandi per Outlook, che sono scritti come commenti."""
    def tieni(m):
        c = m.group(0)
        return c if c.startswith(("<!--[if", "<!--<![endif]")) else ""
    html = re.sub(r"<!--.*?-->", tieni, html, flags=re.S)
    return re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", html)


def in_ascii(html):
    """Lettere accentate e segni speciali scritti come codici (è -> &#232;): si leggono con qualunque codifica."""
    def codici(testo):
        return "".join(c if ord(c) < 128 else f"&#{ord(c)};" for c in testo)
    pezzi = re.split(r"(<style[^>]*>.*?</style>)", html, flags=re.S)
    return "".join(x if x.startswith("<style") else codici(x) for x in pezzi)


def per_la_posta(html):
    return accorcia_righe(in_ascii(via_le_note(html)))


def problemi(html, da_spedire=False):
    """Quello che può far arrivare l'email rotta, tagliata o diversa in qualche programma di posta."""
    guai = []
    peso = len(html.encode()) / 1024
    if peso > PESO_MAX_KB:
        guai.append(f"pesa {peso:.0f} KB: oltre 102 KB Gmail la taglia")
    lunghe = [i + 1 for i, r in enumerate(html.split("\n")) if len(r.encode()) > RIGA_MAX]
    if lunghe:
        guai.append(f"{len(lunghe)} righe più lunghe di {RIGA_MAX} byte (la prima è la {lunghe[0]}): i server di posta possono spezzarle")
    if any(r.startswith(".") for r in html.split("\n")):
        guai.append("una riga comincia con un punto: alcuni server la tagliano")
    for st in re.findall(r"<style[^>]*>(.*?)</style>", html, flags=re.S):
        if len(st) > STYLE_MAX:
            guai.append(f"un blocco <style> è di {len(st)} caratteri: oltre 8192 Gmail lo scarta")
        if any(ord(c) > 127 for c in st):
            guai.append("lettere accentate dentro <style>")
    vietati = re.findall(r"<script|<form|<iframe|<video|<audio|<object|<embed|<input|<button|base64,|javascript:|mcusercontent", html, flags=re.I)
    if vietati:
        guai.append("contiene cose non ammesse nella posta: " + ", ".join(sorted(set(vietati))))
    for st in re.findall(r'style="([^"]*)"', html):
        m = re.search(r"(?<![-a-z])position\s*:|(?<![-a-z])float\s*:|display\s*:\s*(?:flex|grid)|calc\(|var\(|@import", st)
        if m:
            guai.append(f"stile che molti programmi di posta ignorano: {m.group(0)}")
            break
    aperti, sbagli = [], 0
    for m in re.finditer(r"<(/?)([a-zA-Z0-9:]+)[^<>]*?(/?)>", via_le_note(re.sub(r"<!--\[if.*?<!\[endif\]-->", "", html, flags=re.S))):
        chiude, nome = m.group(1), m.group(2).lower()
        if nome in ("br", "img", "meta", "link", "hr") or m.group(3):
            continue
        if not chiude:
            aperti.append(nome)
        elif aperti and aperti[-1] == nome:
            aperti.pop()
        else:
            sbagli += 1
    if aperti or sbagli:
        guai.append(f"comandi non chiusi bene ({len(aperti)} aperti, {sbagli} fuori posto)")
    for img in re.findall(r"<img[^>]*>", via_le_note(html)):
        if 'width="' not in img or 'alt="' not in img:
            guai.append("un'immagine senza larghezza o senza testo alternativo: " + img[:60])
        src = re.search(r'src="([^"]*)"', img).group(1)
        if da_spedire and not src.startswith("https://www.studiomobilitas.it/"):
            guai.append("un'immagine non è sul sito dello studio: " + src[:60])
    for href in re.findall(r'<a[^>]*href="([^"]*)"', html):
        if not href.startswith(("https://", "mailto:", "tel:", "*|UNSUB|*")):
            guai.append("un collegamento non comincia con https://: " + href[:60])
    if da_spedire and any(ord(c) > 127 for c in html):
        guai.append("lettere accentate non scritte come codici")
    for serve in ("{{nome|Ciao}}", "*|UNSUB|*"):
        if serve not in html:
            guai.append(f"manca {serve}")
    return guai


def controlla():
    errori = 0
    for p in email():
        nome = os.path.basename(p)
        html = open(p, encoding="utf-8").read()
        pronta = per_la_posta(html)
        guai = problemi(pronta, da_spedire=False)
        righe = max(len(r.encode()) for r in pronta.split("\n"))
        if guai:
            errori += 1
            print(f"DA SISTEMARE  {nome}")
            for g in guai:
                print("     -", g)
        else:
            print(f"a posto       {nome}  ({len(pronta.encode()) / 1024:.0f} KB da spedire, riga più lunga {righe} byte)")
    return errori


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
        # prima via le note di lavoro (una contiene l'esempio src="img/..."), poi gli indirizzi pubblici
        fuori = per_la_posta(SRC.sub(lambda m: f'src="{BASE}{nome_online(m.group(1))}"', via_le_note(html)))
        assert 'src="img/' not in fuori
        guai = problemi(fuori, da_spedire=True)
        if guai:
            errori += 1
            print(f"NON PRONTA  {nome}: " + "; ".join(guai))
            continue
        open(os.path.join(USCITA, nome), "w", encoding="ascii").write(fuori)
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
    elif cosa == "controlla":
        sys.exit(1 if controlla() else 0)
    else:
        sys.exit(__doc__)
