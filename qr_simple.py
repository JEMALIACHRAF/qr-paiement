#!/usr/bin/env python3
"""QR "Scanne pour payer" (format EMV marchand) au style Simple.

Entrees : prenom, nom, RIB (24 chiffres, commence par 007).
Sortie  : PNG avec carte sombre, coins violets, logo au centre, legende.

Usage CLI :
    python3 qr_simple.py                       # saisie interactive
    python3 qr_simple.py "Tarik" "Irrou" 007780000663230040276076
    python3 qr_simple.py ... --logo logo_simple.png   # vrai logo (PNG)

Utilise aussi comme backend par app.py (Streamlit).
Dependances : pip install "qrcode[pil]"
"""
import argparse
import io
import re
import sys
import unicodedata

import qrcode
from PIL import Image, ImageDraw, ImageFont

# ---------- Payload EMV (reconstitue a partir d'un QR existant) ----------
SCHEME_ID = "D5040100001001"   # sous-champ 27>00, repris de l'exemple
SUB_03 = "01"                  # sous-champ 27>03, repris de l'exemple


def tlv(tag, value):
    return f"{tag}{len(value):02d}{value}"


def crc16_ccitt(data):
    crc = 0xFFFF
    for b in data.encode("ascii"):
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return f"{crc:04X}"


def clean_rib(raw):
    rib = re.sub(r"[\s.\-]", "", raw)
    if not re.fullmatch(r"\d{24}", rib):
        raise ValueError("Le RIB doit comporter 24 chiffres.")
    if not rib.startswith("007"):
        raise ValueError("Le RIB doit commencer par 007.")
    if int(rib[22:]) != 97 - ((int(rib[:22]) * 100) % 97):
        raise ValueError("Cle RIB invalide : verifiez la saisie.")
    return rib


def clean_name(prenom, nom):
    full = unicodedata.normalize("NFKD", f"{prenom} {nom}").encode("ascii", "ignore").decode()
    full = re.sub(r"[^A-Za-z '\-]", "", full).upper()
    full = re.sub(r"\s+", " ", full).strip()
    if not full:
        raise ValueError("Nom et prenom requis.")
    return full[:25]


def build_payload(prenom, nom, rib):
    rib = clean_rib(rib)
    account = tlv("00", SCHEME_ID) + tlv("01", rib[:3]) + tlv("03", SUB_03) + tlv("04", rib[3:])
    body = (tlv("00", "01") + tlv("01", "12") + tlv("27", account) + tlv("53", "504")
            + tlv("58", "MA") + tlv("59", clean_name(prenom, nom)) + "6304")
    return body + crc16_ccitt(body)


# ---------- Rendu visuel ----------
PURPLE = (124, 10, 234)
DARK = (17, 21, 28)
GREY = (110, 118, 135)
LIGHT = (226, 229, 236)


def _font(size, bold=False):
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold
             else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def render(payload, out=None, logo_path=None, module=14, quiet=4, label=None):
    """Dessine la carte QR. Renvoie l'image PIL ; l'enregistre si `out` est donne.

    logo_path : chemin ou objet fichier (PNG). label : texte optionnel sous la legende.
    """
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(payload)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)

    side = (n + 2 * quiet) * module
    qr_img = Image.new("RGB", (side, side), "white")
    d = ImageDraw.Draw(qr_img)

    def in_finder(r, c):
        return (r < 7 and c < 7) or (r < 7 and c >= n - 7) or (r >= n - 7 and c < 7)

    for r in range(n):
        for c in range(n):
            if m[r][c]:
                x, y = (c + quiet) * module, (r + quiet) * module
                d.rectangle([x, y, x + module - 1, y + module - 1],
                            fill=PURPLE if in_finder(r, c) else "black")

    # Logo central (~20 % de la largeur, correction d'erreur H = 30 %)
    box = int(n * 0.22) * module
    cx = cy = side // 2
    x0, y0 = cx - box // 2, cy - box // 2
    d.rectangle([x0, y0, x0 + box, y0 + box], fill=DARK)
    logo = None
    if logo_path:
        try:
            logo = Image.open(logo_path).convert("RGBA")
        except Exception:
            logo = None  # logo illisible : on retombe sur le "S"
    if logo is not None:
        logo.thumbnail((int(box * 0.7), int(box * 0.7)))
        qr_img.paste(logo, (cx - logo.width // 2, cy - logo.height // 2), logo)
    else:  # repli : un "S" violet
        f = _font(int(box * 0.75), bold=True)
        d.text((cx, cy), "S", font=f, fill=PURPLE, anchor="mm")

    # Carte sombre arrondie + legende (tout est proportionnel a `module`)
    k = module / 14
    pad = int(56 * k)
    foot = int((140 if label else 90) * k)
    W, H = side + 2 * pad, side + pad + foot
    card = Image.new("RGB", (W, H), "white")
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, W - 1, H - 1], radius=int(40 * k), fill=DARK)
    card.paste(qr_img, (pad, pad))
    if label:
        cd.text((W // 2, side + pad + int(foot * 0.32)), "Scanne pour payer !",
                font=_font(int(28 * k)), fill=GREY, anchor="mm")
        cd.text((W // 2, side + pad + int(foot * 0.70)), label,
                font=_font(int(26 * k), bold=True), fill=LIGHT, anchor="mm")
    else:
        cd.text((W // 2, side + pad + foot // 2), "Scanne pour payer !",
                font=_font(int(28 * k)), fill=GREY, anchor="mm")
    if out:
        card.save(out)
    return card


# ---------- Exports pour l'interface ----------
def card_to_png_bytes(card):
    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()


def payload_to_print_pdf(payload, logo_path=None, label=None):
    """PDF A5 portrait (300 dpi), carte centree, nette a l'impression."""
    card = render(payload, logo_path=logo_path, module=22, label=label)
    page_w, page_h = 1748, 2480          # A5 a 300 dpi
    max_w = page_w - 160
    if card.width > max_w:
        ratio = max_w / card.width
        card = card.resize((max_w, int(card.height * ratio)), Image.LANCZOS)
    page = Image.new("RGB", (page_w, page_h), "white")
    page.paste(card, ((page_w - card.width) // 2, (page_h - card.height) // 2))
    buf = io.BytesIO()
    page.save(buf, format="PDF", resolution=300.0)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prenom", nargs="?")
    ap.add_argument("nom", nargs="?")
    ap.add_argument("rib", nargs="?")
    ap.add_argument("--logo", help="PNG du logo a placer au centre")
    ap.add_argument("--out", help="fichier de sortie (PNG)")
    a = ap.parse_args()

    prenom = a.prenom or input("Prenom : ").strip()
    nom = a.nom or input("Nom : ").strip()
    rib = a.rib or input("RIB (24 chiffres, commence par 007) : ")
    try:
        payload = build_payload(prenom, nom, rib)
    except ValueError as e:
        sys.exit(f"Erreur : {e}")
    out = a.out or f"qr_{clean_name(prenom, nom).replace(' ', '_')}.png"
    render(payload, out, a.logo)
    print("Payload :", payload)
    print("QR enregistre :", out)


if __name__ == "__main__":
    main()
