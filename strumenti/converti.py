#!/usr/bin/env python3
"""Converte documenti in markdown, divisi in frammenti numerati, con una coda.

Uso:
    python3 converti.py <sorgente> <destinazione> [--max 12000]
    python3 converti.py --fatto <numero> <destinazione>

<sorgente> è un file, una cartella o uno zip. Gli zip si aprono, anche uno
dentro l'altro. Ogni documento trovato entra nella coda e viene convertito:

    <destinazione>/
      coda.md                 la coda, da leggere: un documento per riga
      coda.json               la stessa coda, per il programma
      000-<nome>/             un documento
        index.md              elenco dei frammenti
        00-<titolo>.md        primo frammento
        01-<titolo>.md        ...

Rilanciato sulla stessa destinazione, salta i documenti già convertiti (stesso
nome e stesso contenuto). Un file con lo stesso nome ma cambiato entra in coda
come documento nuovo. I documenti non convertiti restano in coda con il motivo,
e si riprovano quando li ripassi.
«--fatto 3» segna il documento numero 3 come già portato nella wiki.

Formati: .md .txt .csv .html .docx .xlsx .pptx .odt .ods .odp con il solo
Python; .pdf con la libreria pypdf (python3 -m pip install pypdf).
I formati vecchi (.doc .xls .ppt) e gli altri vanno prima esportati in PDF:
restano in coda, marcati con il motivo.

Il programma legge e scrive solo nelle cartelle che gli indichi. Non si
collega a internet.
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

TESTO = {".md", ".markdown", ".txt", ".csv"}
DA_ESPORTARE = {".doc", ".xls", ".ppt", ".rtf", ".pages", ".numbers", ".key"}
IGNORA = {".ds_store", "thumbs.db"}
MAX_ZIP = 500 * 1024 * 1024  # non si scompatta più di così
MAX_RIGHE = 2000  # righe per foglio di calcolo
TITOLO = re.compile(r"^#{1,2}\s+(.+?)\s*#*\s*$")
RECINTO = re.compile(r"^\s*(```|~~~)")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
OT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
OTB = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
OD = "{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}"


class NonConvertibile(Exception):
    """Il documento resta in coda con questo motivo."""


# ---------- lettori, uno per formato ----------

def leggi_docx(percorso):
    with zipfile.ZipFile(percorso) as z:
        corpo = ET.fromstring(z.read("word/document.xml"))
        livelli = {}
        if "word/styles.xml" in z.namelist():
            for stile in ET.fromstring(z.read("word/styles.xml")).iter(W + "style"):
                nome = stile.find(W + "name")
                nome = (nome.get(W + "val") if nome is not None else "").lower()
                trovato = re.match(r"(heading|titolo)\s*(\d)", nome)
                if trovato:
                    livelli[stile.get(W + "styleId")] = int(trovato.group(2))
    righe = []
    for paragrafo in corpo.iter(W + "p"):
        testo = ""
        for nodo in paragrafo.iter():
            if nodo.tag == W + "t":
                testo += nodo.text or ""
            elif nodo.tag == W + "tab":
                testo += "\t"
            elif nodo.tag in (W + "br", W + "cr"):
                testo += "\n"
        testo = testo.strip()
        if not testo:
            continue
        stile = paragrafo.find(f"{W}pPr/{W}pStyle")
        livello = livelli.get(stile.get(W + "val")) if stile is not None else None
        righe.append(f"{'#' * min(livello, 6)} {testo}" if livello else testo)
    return "\n\n".join(righe)


def tabella(righe):
    """Righe di celle -> tabella markdown. La prima riga fa da intestazione."""
    righe = [r for r in righe if any(c.strip() for c in r)]
    if not righe:
        return ""
    larghezza = max(len(r) for r in righe)
    pulite = [[c.replace("|", "/").replace("\n", " ").strip() for c in r] + [""] * (larghezza - len(r)) for r in righe]
    uscita = ["| " + " | ".join(pulite[0]) + " |", "|" + "---|" * larghezza]
    uscita += ["| " + " | ".join(r) + " |" for r in pulite[1:]]
    return "\n".join(uscita)


def colonna(riferimento):
    numero = 0
    for lettera in re.match(r"[A-Z]+", riferimento).group(0):
        numero = numero * 26 + ord(lettera) - 64
    return numero - 1


def leggi_xlsx(percorso):
    with zipfile.ZipFile(percorso) as z:
        nomi = z.namelist()
        condivise = []
        if "xl/sharedStrings.xml" in nomi:
            for voce in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(S + "si"):
                condivise.append("".join(t.text or "" for t in voce.iter(S + "t")))
        legami = {}
        if "xl/_rels/workbook.xml.rels" in nomi:
            for legame in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
                legami[legame.get("Id")] = legame.get("Target").lstrip("/")
        blocchi = []
        for foglio in ET.fromstring(z.read("xl/workbook.xml")).iter(S + "sheet"):
            bersaglio = legami.get(foglio.get(R + "id"), "")
            file = bersaglio if bersaglio.startswith("xl/") else "xl/" + bersaglio
            if file not in nomi:
                continue
            righe, tagliato = [], False
            for riga in ET.fromstring(z.read(file)).iter(S + "row"):
                if len(righe) >= MAX_RIGHE:
                    tagliato = True
                    break
                celle = []
                for cella in riga.iter(S + "c"):
                    posto = colonna(cella.get("r")) if cella.get("r") else len(celle)
                    celle += [""] * (posto - len(celle))
                    valore = cella.find(S + "v")
                    if cella.get("t") == "s" and valore is not None:
                        testo = condivise[int(valore.text)]
                    elif cella.get("t") == "inlineStr":
                        testo = "".join(t.text or "" for t in cella.iter(S + "t"))
                    else:
                        testo = valore.text if valore is not None and valore.text else ""
                    celle.append(testo)
                righe.append(celle)
            corpo = tabella(righe)
            if corpo:
                nota = f"\n\n(Foglio tagliato alle prime {MAX_RIGHE} righe.)" if tagliato else ""
                blocchi.append(f"## Foglio: {foglio.get('name')}\n\n{corpo}{nota}")
    return "\n\n".join(blocchi)


def leggi_pptx(percorso):
    with zipfile.ZipFile(percorso) as z:
        diapositive = sorted(
            (n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
            key=lambda n: int(re.search(r"\d+", n.rsplit("/", 1)[1]).group(0)),
        )
        blocchi = []
        for numero, nome in enumerate(diapositive, 1):
            righe = []
            for paragrafo in ET.fromstring(z.read(nome)).iter(A + "p"):
                testo = "".join(t.text or "" for t in paragrafo.iter(A + "t")).strip()
                if testo:
                    righe.append(testo)
            if righe:
                blocchi.append(f"## Diapositiva {numero}: {righe[0][:80]}\n\n" + "\n\n".join(righe[1:]))
    return "\n\n".join(blocchi)


def testo_odf(nodo):
    testo = nodo.text or ""
    for figlio in nodo:
        if figlio.tag == OT + "tab":
            testo += "\t"
        elif figlio.tag == OT + "line-break":
            testo += "\n"
        elif figlio.tag == OT + "s":
            testo += " " * int(figlio.get(OT + "c", "1"))
        else:
            testo += testo_odf(figlio)
        testo += figlio.tail or ""
    return testo


def tabella_odf(tavola):
    righe = []
    for riga in tavola.iter(OTB + "table-row"):
        if len(righe) >= MAX_RIGHE:
            break
        celle = []
        for cella in riga:
            if cella.tag not in (OTB + "table-cell", OTB + "covered-table-cell"):
                continue
            testo = " ".join(testo_odf(p).strip() for p in cella.iter(OT + "p")).strip()
            ripeti = int(cella.get(OTB + "number-columns-repeated", "1"))
            celle += [testo] * (ripeti if testo else min(ripeti, 30))
        while celle and not celle[-1]:
            celle.pop()
        if celle:
            righe.append(celle)
    return tabella(righe)


def leggi_odf(percorso):
    with zipfile.ZipFile(percorso) as z:
        radice = ET.fromstring(z.read("content.xml"))
    blocchi, pagina = [], 0

    def visita(nodo):
        nonlocal pagina
        for figlio in nodo:
            if figlio.tag == OT + "h":
                livello = int(figlio.get(OT + "outline-level", "1"))
                testo = testo_odf(figlio).strip()
                if testo:
                    blocchi.append(f"{'#' * min(livello, 6)} {testo}")
            elif figlio.tag == OT + "p":
                testo = testo_odf(figlio).strip()
                if testo:
                    blocchi.append(testo)
            elif figlio.tag == OTB + "table":
                corpo = tabella_odf(figlio)
                if corpo:
                    nome = figlio.get(OTB + "name")
                    blocchi.append((f"## Foglio: {nome}\n\n" if percorso.suffix.lower() == ".ods" and nome else "") + corpo)
            elif figlio.tag == OD + "page":
                pagina += 1
                blocchi.append(f"## Diapositiva {pagina}")
                visita(figlio)
            else:
                visita(figlio)

    visita(radice)
    return "\n\n".join(blocchi)


class _Html(HTMLParser):
    BLOCCHI = {"p", "div", "li", "tr", "br", "table", "ul", "ol", "section", "article"}

    def __init__(self):
        super().__init__()
        self.pezzi, self.salta = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.salta += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self.pezzi.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag in self.BLOCCHI:
            self.pezzi.append("\n\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.salta = max(0, self.salta - 1)
        elif re.fullmatch(r"h[1-6]", tag) or tag in self.BLOCCHI:
            self.pezzi.append("\n\n")

    def handle_data(self, dati):
        if not self.salta:
            self.pezzi.append(re.sub(r"\s+", " ", dati))


def leggi_html(percorso):
    lettore = _Html()
    lettore.feed(percorso.read_text(encoding="utf-8", errors="replace"))
    return re.sub(r"\n{3,}", "\n\n", "".join(lettore.pezzi)).strip()


def leggi_pdf(percorso):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise NonConvertibile("manca la libreria pypdf: python3 -m pip install pypdf")
    pagine = [(pagina.extract_text() or "").strip() for pagina in PdfReader(str(percorso)).pages]
    testo = "\n\n".join(p for p in pagine if p)
    if len(testo) < 200 and percorso.stat().st_size > 20000:
        raise NonConvertibile("non esce testo: forse è un PDF fatto di immagini, serve un OCR")
    return testo


LETTORI = {
    ".docx": leggi_docx, ".xlsx": leggi_xlsx, ".pptx": leggi_pptx,
    ".odt": leggi_odf, ".ods": leggi_odf, ".odp": leggi_odf,
    ".html": leggi_html, ".htm": leggi_html, ".pdf": leggi_pdf,
}


def leggi(percorso):
    tipo = percorso.suffix.lower()
    if tipo in TESTO:
        return percorso.read_text(encoding="utf-8", errors="replace")
    if tipo in DA_ESPORTARE:
        raise NonConvertibile(f"formato {tipo}: esportalo in PDF o nel formato nuovo e riprova")
    if tipo not in LETTORI:
        raise NonConvertibile(f"formato {tipo or 'senza estensione'} non previsto")
    try:
        return LETTORI[tipo](percorso)
    except NonConvertibile:
        raise
    except Exception as errore:
        raise NonConvertibile(f"file rovinato o protetto ({type(errore).__name__})")


# ---------- divisione in frammenti ----------

def sezioni(testo):
    """Divide ai titoli di primo e secondo livello, fuori dai blocchi di codice."""
    risultato, titolo, righe, nel_codice = [], None, [], False
    for riga in testo.splitlines():
        if RECINTO.match(riga):
            nel_codice = not nel_codice
        trovato = None if nel_codice else TITOLO.match(riga)
        if trovato:
            if "".join(righe).strip():
                risultato.append((titolo, "\n".join(righe).strip()))
            titolo, righe = trovato.group(1), [riga]
        else:
            righe.append(riga)
    if "".join(righe).strip():
        risultato.append((titolo, "\n".join(righe).strip()))
    return risultato


def spezza(blocco, massimo):
    """Divide un blocco troppo lungo senza spezzare i paragrafi, se può."""
    if len(blocco) <= massimo:
        return [blocco]
    pezzi, corrente = [], ""
    for paragrafo in re.split(r"\n\s*\n", blocco):
        while len(paragrafo) > massimo:  # paragrafo enorme: a righe, poi a forza
            taglio = paragrafo.rfind("\n", 0, massimo)
            if taglio <= 0:
                taglio = paragrafo.rfind(" ", 0, massimo)
            if taglio <= 0:
                taglio = massimo
            if corrente:
                pezzi.append(corrente)
                corrente = ""
            pezzi.append(paragrafo[:taglio].strip())
            paragrafo = paragrafo[taglio:].strip()
        if corrente and len(corrente) + len(paragrafo) + 2 > massimo:
            pezzi.append(corrente)
            corrente = paragrafo
        else:
            corrente = f"{corrente}\n\n{paragrafo}" if corrente else paragrafo
    if corrente:
        pezzi.append(corrente)
    return pezzi


def frammenti(testo, massimo):
    """Mette insieme le sezioni piccole e divide quelle grandi."""
    risultato, titolo_corrente, corrente = [], None, ""
    for titolo, corpo in sezioni(testo):
        for i, pezzo in enumerate(spezza(corpo, massimo)):
            nome = titolo if i == 0 else (f"{titolo} (continua)" if titolo else None)
            if corrente and len(corrente) + len(pezzo) + 2 > massimo:
                risultato.append((titolo_corrente, corrente))
                titolo_corrente, corrente = nome, pezzo
            elif corrente:
                corrente = f"{corrente}\n\n{pezzo}"
            else:
                titolo_corrente, corrente = nome, pezzo
    if corrente:
        risultato.append((titolo_corrente, corrente))
    return risultato


def prima_riga(testo):
    for riga in testo.splitlines():
        riga = riga.strip(" #*_>-|\t")
        if riga:
            return riga[:60]
    return "senza titolo"


def nome_file(titolo):
    semplice = unicodedata.normalize("NFKD", titolo).encode("ascii", "ignore").decode()
    semplice = re.sub(r"[^a-zA-Z0-9]+", "-", semplice).strip("-").lower()
    return semplice[:50].strip("-") or "documento"


def scrivi_frammenti(nome, testo, cartella, massimo):
    pezzi = frammenti(testo, massimo)
    cifre = max(2, len(str(len(pezzi) - 1)))
    cartella.mkdir(parents=True, exist_ok=True)
    righe = [
        f"# {nome}", "",
        f"Convertito il {datetime.now():%d/%m/%Y alle %H:%M}.",
        f"Frammenti: {len(pezzi)}. Caratteri: {len(testo)}.", "",
        "| File | Titolo | Caratteri |", "|---|---|---|",
    ]
    for i, (titolo, corpo) in enumerate(pezzi):
        titolo = titolo or prima_riga(corpo)
        file = f"{i:0{cifre}d}-{nome_file(titolo)}.md"
        (cartella / file).write_text(corpo + "\n", encoding="utf-8")
        righe.append(f"| [{file}]({file}) | {titolo.replace('|', '/')} | {len(corpo)} |")
    (cartella / "index.md").write_text("\n".join(righe) + "\n", encoding="utf-8")
    return len(pezzi)


# ---------- la coda ----------

def apri_zip(percorso, dove, limite):
    """Scompatta in sicurezza: niente percorsi che escono dalla cartella."""
    dove.mkdir(parents=True, exist_ok=True)
    base = dove.resolve()
    with zipfile.ZipFile(percorso) as z:
        for voce in z.infolist():
            if voce.is_dir():
                continue
            limite[0] -= voce.file_size
            if limite[0] < 0:
                raise NonConvertibile("zip troppo grande: più di 500 MB una volta aperto")
            arrivo = (dove / voce.filename).resolve()
            if base not in arrivo.parents:
                continue
            arrivo.parent.mkdir(parents=True, exist_ok=True)
            arrivo.write_bytes(z.read(voce))


def elenca(sorgente, destinazione, etichetta="", livello=0, limite=None):
    """Restituisce (nome da mostrare, percorso vero, motivo se non si può)."""
    limite = limite if limite is not None else [MAX_ZIP]
    if sorgente.is_dir():
        trovati = []
        for figlio in sorted(sorgente.rglob("*")):
            relativo = figlio.relative_to(sorgente)
            if figlio.is_file() and not any(p.startswith((".", "__MACOSX")) for p in relativo.parts):
                trovati += elenca(figlio, destinazione, f"{etichetta}{relativo.parent.as_posix()}/".replace("./", ""), livello, limite)
        return trovati
    nome = etichetta + sorgente.name
    if sorgente.name.lower() in IGNORA:
        return []
    if sorgente.suffix.lower() == ".zip":
        if livello >= 5:
            return [(nome, sorgente, "troppi zip uno dentro l'altro")]
        dove = destinazione / "_zip" / nome_file(nome)
        try:
            apri_zip(sorgente, dove, limite)
        except NonConvertibile as motivo:
            return [(nome, sorgente, str(motivo))]
        except Exception as errore:
            return [(nome, sorgente, f"zip rovinato o protetto ({type(errore).__name__})")]
        return elenca(dove, destinazione, nome + " > ", livello + 1, limite)
    return [(nome, sorgente, None)]


def carica(destinazione):
    file = destinazione / "coda.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else []


def salva(destinazione, coda):
    (destinazione / "coda.json").write_text(json.dumps(coda, ensure_ascii=False, indent=1), encoding="utf-8")
    righe = [
        "# Coda dei documenti", "",
        f"Aggiornata il {datetime.now():%d/%m/%Y alle %H:%M}.", "",
        "| N | Documento | Stato | Frammenti | Cartella | Nella wiki |", "|---|---|---|---|---|---|",
    ]
    for voce in coda:
        righe.append(
            f"| {voce['n']} | {voce['nome'].replace('|', '/')} | {voce['stato']} | "
            f"{voce.get('frammenti', '')} | {voce.get('cartella', '')} | {'sì' if voce.get('wiki') else 'no'} |"
        )
    (destinazione / "coda.md").write_text("\n".join(righe) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="Converte documenti in frammenti markdown, con una coda.")
    p.add_argument("sorgente", nargs="?", type=Path)
    p.add_argument("destinazione", type=Path)
    p.add_argument("--max", type=int, default=12000, help="caratteri massimi per frammento (12000)")
    p.add_argument("--fatto", type=int, help="segna un documento della coda come portato nella wiki")
    a = p.parse_args()

    if a.fatto is not None:
        coda = carica(a.destinazione)
        voce = next((v for v in coda if v["n"] == a.fatto), None)
        if not voce:
            print(f"Nella coda non c'è il documento numero {a.fatto}.", file=sys.stderr)
            sys.exit(1)
        voce["wiki"] = True
        salva(a.destinazione, coda)
        print(f"Segnato: {voce['nome']}")
        return
    if a.sorgente is None or not a.sorgente.exists():
        print(f"Non trovo la sorgente: {a.sorgente}", file=sys.stderr)
        sys.exit(1)

    a.destinazione.mkdir(parents=True, exist_ok=True)
    coda = carica(a.destinazione)
    # Un documento è «già fatto» se ha lo stesso nome e lo stesso contenuto.
    fatti = {(v["nome"], v.get("impronta")) for v in coda if v["stato"] == "convertito"}
    prossimo = max((v["n"] for v in coda), default=-1) + 1
    nuovi = saltati = falliti = 0

    for nome, percorso, motivo in elenca(a.sorgente, a.destinazione):
        impronta = hashlib.sha1(percorso.read_bytes()).hexdigest() if percorso.is_file() else None
        if (nome, impronta) in fatti:
            saltati += 1
            continue
        # se prima era fallito lo riprovo: tolgo la riga vecchia, le altre restano
        coda = [v for v in coda if not (v["nome"] == nome and v["stato"] != "convertito")]
        voce = {"n": prossimo, "nome": nome, "wiki": False, "impronta": impronta}
        try:
            if motivo:
                raise NonConvertibile(motivo)
            testo = leggi(percorso)
            if not testo.strip():
                raise NonConvertibile("il documento è vuoto, o non contiene testo")
            cartella = f"{prossimo:03d}-{nome_file(Path(nome.split(' > ')[-1]).stem)}"
            voce["frammenti"] = scrivi_frammenti(nome, testo, a.destinazione / cartella, a.max)
            voce["cartella"], voce["stato"] = cartella, "convertito"
            nuovi += 1
        except NonConvertibile as errore:
            voce["stato"] = f"non convertito: {errore}"
            falliti += 1
        coda.append(voce)
        prossimo += 1
        salva(a.destinazione, coda)  # a ogni documento: se si interrompe, la coda resta

    salva(a.destinazione, coda)
    print(f"Convertiti: {nuovi}. Già fatti: {saltati}. Non convertiti: {falliti}. Coda: {a.destinazione / 'coda.md'}")
    sys.exit(0 if not falliti else 5)


if __name__ == "__main__":
    main()
