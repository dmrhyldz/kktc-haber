"""KKTC Manşet marka öğeleri: haber satırlarından oluşan Kıbrıs adası işareti."""
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

LACIVERT = (10, 37, 72)
MERCAN = (255, 90, 60)
KREM = (255, 246, 234)
ACIK_MERCAN = (255, 214, 204)

_ADA = json.loads((Path(__file__).parent / "kibris.json").read_text())
LEFKOSA = (33.36, 35.17)


def _projeksiyon(genislik):
    xs = [p[0] for p in _ADA]
    ys = [p[1] for p in _ADA]
    k = math.cos(math.radians(sum(ys) / len(ys)))
    olcek = genislik / ((max(xs) - min(xs)) * k)
    yukseklik = (max(ys) - min(ys)) * olcek

    def donustur(x, y):
        return ((x - min(xs)) * k * olcek, (max(ys) - y) * olcek)
    return donustur, yukseklik


def ada_olcu(genislik):
    return _projeksiyon(genislik)[1]


def isaret(genislik, renk=LACIVERT, nokta=MERCAN, hale=ACIK_MERCAN, cizgili=True, nokta_var=True):
    """Şeffaf zeminli ada işareti (RGBA). 4 kat büyük çizip küçültür, kenarlar pürüzsüz olur."""
    K = 4
    G = genislik * K
    donustur, Y = _projeksiyon(G)
    Y = int(Y) + 2
    P = [donustur(x, y) for x, y in _ADA]
    maske = Image.new("L", (G, Y), 0)
    ImageDraw.Draw(maske).polygon(P, fill=255)
    if cizgili:
        serit = Image.new("L", (G, Y), 0)
        sd = ImageDraw.Draw(serit)
        adim = max(4, Y / 10.6)         # adada ~11 satır
        kalin = adim * 0.62
        y = 0.0
        while y < Y:
            sd.rounded_rectangle((0, y, G, y + kalin), radius=kalin / 2, fill=255)
            y += adim
        maske = ImageChops.multiply(maske, serit)
    img = Image.new("RGBA", (G, Y), renk + (0,))
    img.paste(Image.new("RGBA", (G, Y), renk + (255,)), (0, 0), maske)
    if nokta_var:
        d = ImageDraw.Draw(img)
        lx, ly = donustur(*LEFKOSA)
        r1, r2 = Y * 0.115, Y * 0.068
        if hale:
            d.ellipse((lx - r1, ly - r1, lx + r1, ly + r1), fill=hale + (255,))
        d.ellipse((lx - r2, ly - r2, lx + r2, ly + r2), fill=nokta + (255,))
    return img.resize((genislik, max(1, Y // K)), Image.LANCZOS)


def isaret_svg(renk="#0a2548", nokta="#ff5a3c", hale="#ffd6cc", genislik=200, satir=11):
    """Site için vektör (SVG) ada işareti."""
    donustur, Y = _projeksiyon(genislik)
    yol = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in (donustur(a, b) for a, b in _ADA)) + "Z"
    adim = Y / (satir - 0.4)
    kalin = adim * 0.62
    seritler = "".join(f'<rect x="0" y="{i * adim:.1f}" width="{genislik}" height="{kalin:.1f}" rx="{kalin / 2:.1f}"/>'
                       for i in range(satir))
    lx, ly = donustur(*LEFKOSA)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {genislik} {Y:.1f}" role="img" aria-label="KKTC Manşet">'
            f'<defs><clipPath id="ada"><path d="{yol}"/></clipPath></defs>'
            f'<g clip-path="url(#ada)" fill="{renk}">{seritler}</g>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{Y * 0.115:.1f}" fill="{hale}"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{Y * 0.068:.1f}" fill="{nokta}"/></svg>')
