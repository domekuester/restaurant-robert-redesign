#!/usr/bin/env python3
"""Bild-Pipeline für ROBERT.

Erzeugt aus assets/photos/original/ responsive Bilder in
assets/photos/optimized/ – als WebP (modern, ~30 % kleiner) plus
JPEG-Fallback für alte Browser. Die Website bindet beides über
<picture> ein.

Aufruf über ./tools/optimize-images.sh (legt bei Bedarf die venv mit
Pillow an) oder direkt mit einem Python, das Pillow hat.

Neue Fotos: in original/ legen, unten in MAP eintragen, Skript laufen
lassen. Originale werden nie verändert – auch Entwicklungs-Anpassungen
(z. B. Aufhellen) passieren nur in den optimierten Kopien.
"""

import os
import sys

from PIL import Image, ImageEnhance, ImageOps

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(BASIS, "assets", "photos", "original")
OUT = os.path.join(BASIS, "assets", "photos", "optimized")

# Breite -> Qualität (JPEG, WebP). Große Stufen vertragen mehr
# Kompression, weil sie auf dem Schirm herunterskaliert werden.
# 480/960 reicht für alle Inhaltsbilder (auch Retina-Handys);
# nur der Hero bekommt zusätzlich 1600 und 2200 für große Screens.
STUFEN = {480: (72, 70), 960: (68, 66)}
HERO_STUFEN = {1600: (62, 60), 2200: (60, 58)}

# Bilder, die große Flächen füllen (Galerie-Hauptkachel, breite
# Querformat-Zuschnitte), bekommen zusätzlich eine 1600er-Stufe,
# damit sie auf Retina-Displays scharf bleiben.
GROSSE_FLAECHEN = {"teller-jakobsmuscheln", "team-an-der-bar",
                   "kueche-fleisch-sw", "kueche-koeche"}
GROSS_STUFEN = {1600: (62, 60)}

# Semantischer Name -> Original-Datei
MAP = {
    "tisch-bemalt": "Tisch .jpg",                      # Hero (Achtung: Leerzeichen im Dateinamen)
    "gastraum-stuck-kronleuchter": "P1310654-2.jpg",
    "gastraum-ecke-lampe": "P1310870.jpg",
    "kueche-feuer": "P1310993.jpg",
    "kueche-schwarzweiss": "P1360767.jpg",
    "kueche-spaetzle": "Spätzle.jpg",
    "kueche-sauce": "Sauce.jpg",
    "teller-jakobsmuscheln": "P1360599.jpg",
    "detail-weinflaschen": "P1310836.jpg",
    "gastraum-bar": "Bar.jpg",
    # Seit v7 zurück im Einsatz (Galerie auf 8 Kacheln erweitert):
    "detail-beaujolais-poster": "P1310660.jpg",
    "kueche-koeche": "P1310809-2.jpg",
    # Seit v8 im Instagram-Teaser (kleine quadratische Kacheln):
    "detail-cafe-de-flore": "Schild.jpg",
    "kueche-durchreiche": "P1310880-2.jpg",
    # Espresso war wegen des COSTA-Logos aussortiert – der Crop unten
    # schneidet beide Logos weg, übrig bleibt der goldene Moment.
    "detail-espresso": "P1310861.jpg",
    # Gemälde + Garderoben-Schild, eng beschnitten für die kleine Kachel.
    "detail-gemaelde": "P1360585.jpg",
    # Siehe docs/bildkonzept.md. Stadtbilder, Spiegel- und Gläser-S/W:
    # Originale im Juli 2026 aus dem Bestand genommen.
    "team-michael-geisner": "P1320294.jpg",
    "team-an-der-bar": "P1320322.jpg",
    # Seit 08/2026 das neue Porträt (Rene-new.jpg). Das alte Rene.jpg
    # (Blick über den Brillenrand am Spülbecken) bleibt im Archiv.
    "team-rene-lindemann": "Rene-new.jpg",
    "team-yukihiro-takahashi": "yuki.jpg",
    "team-ruzhdi": "Rushdi.jpg",
    "kueche-flambe-sw": "P1360623.jpg",
    "kueche-fleisch-sw": "P1360609.jpg",
}

HERO = "tisch-bemalt"

# Zuschnitte (nur in den Kopien): Anteile von links/oben/rechts/unten.
# Der bemalte Tisch ist von oben fotografiert – unterhalb der Tischkante
# stehen Pflaster und die Beine des Fotografen, die kommen weg.
# 0.70 statt 0.68: das unterste "R" des gemalten ROBERT-Schriftzugs
# reicht bis an die schwarze Tischkante – die bleibt als Abschluss drin.
CROPS = {
    "tisch-bemalt": (0.0, 0.0, 1.0, 0.70),
    # Espresso: unten die COSTA-Tasse weg, rechts die zweite Logo-Tasse –
    # bleibt Siebträger + laufender Espresso im Goldlicht.
    "detail-espresso": (0.0, 0.0, 0.72, 0.55),
    # Gemälde: eng auf Bild + Garderoben-Schild, das Bokeh-Umfeld weg.
    "detail-gemaelde": (0.15, 0.0, 0.78, 0.58),
    # René: Original ist 2:3, die Teamkarte zeigt 3:4. Statt den Beschnitt
    # dem Browser zu überlassen (der mittig schneidet und den Kopf oben
    # anschneidet), schneiden wir hier passgenau: oben bleiben ~8 % Luft
    # über dem Kopf, unten endet das Bild im Ringelshirt.
    "team-rene-lindemann": (0.0, 0.024, 1.0, 0.913),
}

# Sanfte "Entwicklung" einzelner Bilder (nur in den Kopien).
# Yukis Porträt ist im Original sehr dunkel – fürs Team-Raster
# heben wir es an, die Abendstimmung bleibt.
# Renés Porträt hat einen kräftigen Orangestich vom Küchenlicht
# (die neutrale Wand misst im Original 215/180/140). "weissabgleich"
# nimmt ihn zur Hälfte zurück: warm bleibt es – das passt zur Seite –,
# aber die Haut wirkt nicht mehr orange. Kein Retuschieren, nur
# Weissabgleich und ein Hauch Kontrast.
ANPASSUNGEN = {
    "team-yukihiro-takahashi": {"brightness": 1.35, "contrast": 1.05},
    "team-rene-lindemann": {"weissabgleich": (0.97, 1.0, 1.07), "contrast": 1.05},
}


def entwickle(im, name):
    box = CROPS.get(name)
    if box:
        l, o, r, u = box
        im = im.crop((int(im.width * l), int(im.height * o),
                      int(im.width * r), int(im.height * u)))
    werte = ANPASSUNGEN.get(name)
    if not werte:
        return im
    if "weissabgleich" in werte:
        faktoren = werte["weissabgleich"]
        kanaele = [k.point(lambda v, f=f: min(255, int(v * f)))
                   for k, f in zip(im.split(), faktoren)]
        im = Image.merge("RGB", kanaele)
    if "brightness" in werte:
        im = ImageEnhance.Brightness(im).enhance(werte["brightness"])
    if "contrast" in werte:
        im = ImageEnhance.Contrast(im).enhance(werte["contrast"])
    return im


def erzeuge(im, breite, q_jpg, q_webp, basisname):
    hoehe = round(im.height * breite / im.width)
    kopie = im.resize((breite, hoehe), Image.LANCZOS)
    for endung, kwargs in (
        ("jpg", dict(format="JPEG", quality=q_jpg, optimize=True, progressive=True)),
        ("webp", dict(format="WEBP", quality=q_webp, method=6)),
    ):
        ziel = os.path.join(OUT, f"{basisname}-{breite}.{endung}")
        kopie.save(ziel, **kwargs)
        print(f"✓  {os.path.relpath(ziel, BASIS)}  ({os.path.getsize(ziel) // 1024} KB)")


def main():
    os.makedirs(OUT, exist_ok=True)
    fehlend = []
    for name, datei in MAP.items():
        quelle = os.path.join(ORIG, datei)
        if not os.path.isfile(quelle):
            fehlend.append(datei)
            continue
        stufen = dict(STUFEN)
        if name == HERO:
            stufen.update(HERO_STUFEN)
        elif name in GROSSE_FLAECHEN:
            stufen.update(GROSS_STUFEN)
        # nur neu erzeugen, wenn Original neuer ist als die erste Zielstufe
        erste = os.path.join(OUT, f"{name}-{min(stufen)}.jpg")
        if os.path.exists(erste) and os.path.getmtime(quelle) <= os.path.getmtime(erste):
            continue
        with Image.open(quelle) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im = entwickle(im, name)
            for breite, (q_jpg, q_webp) in stufen.items():
                erzeuge(im, breite, q_jpg, q_webp, name)
    for datei in fehlend:
        print(f"⚠︎  fehlt in original/: {datei}")
    anzahl = len([f for f in os.listdir(OUT) if f.endswith((".jpg", ".webp"))])
    print(f"Fertig. {anzahl} Dateien in assets/photos/optimized/")


if __name__ == "__main__":
    sys.exit(main())
