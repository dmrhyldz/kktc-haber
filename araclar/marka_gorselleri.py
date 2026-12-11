"""Logo, profil fotoğrafı, kapak görseli ve site simgelerini üretir.
Kullanım: python araclar/marka_gorselleri.py [çıktı_klasörü]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from haberci.marka import KREM, LACIVERT, MERCAN, isaret, isaret_svg  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
FONT = KOK / "haberci" / "fontlar"


def f(ad, boyut):
    return ImageFont.truetype(str(FONT / ad), boyut)


def aralikli(d, x, y, metin, fnt, renk, aralik=0, ortala=False):
    w = sum(d.textlength(c, font=fnt) for c in metin) + aralik * (len(metin) - 1)
    if ortala:
        x = x - w / 2
    for c in metin:
        d.text((x, y), c, font=fnt, fill=renk)
        x += d.textlength(c, font=fnt) + aralik
    return w


def profil(S=1080):
    K = 2
    im = Image.new("RGB", (S * K, S * K), KREM)
    d = ImageDraw.Draw(im)
    m = isaret(1260)
    im.paste(m, ((S * K - m.width) // 2 - 20, 850 - m.height // 2), m)
    aralikli(d, S, 1300, "KKTC", f("InterDisplay-ExtraBold.otf", 130), MERCAN, 50, ortala=True)
    aralikli(d, S, 1450, "manşet", f("InterDisplay-Black.otf", 300), LACIVERT, 0, ortala=True)
    return im.resize((S, S), Image.LANCZOS)


def kapak():
    G, Y, K = 1640, 624, 2
    im = Image.new("RGB", (G * K, Y * K), KREM)
    d = ImageDraw.Draw(im)
    m = isaret(1060)
    im.paste(m, (420, (Y * K - m.height) // 2), m)
    x = 1600
    aralikli(d, x + 6, 330, "KKTC", f("InterDisplay-ExtraBold.otf", 84), MERCAN, 34)
    d.text((x, 410), "manşet", font=f("InterDisplay-Black.otf", 250), fill=LACIVERT)
    slogan = "Kuzey Kıbrıs'tan son dakika haberleri"
    fn = f("Inter-Bold.otf", 50)
    w = d.textlength(slogan, font=fn)
    d.rounded_rectangle((x + 6, 735, x + 6 + w + 80, 835), radius=50, fill=MERCAN)
    d.text((x + 46, 756), slogan, font=fn, fill="white")
    return im.resize((G, Y), Image.LANCZOS)


def paylasim_gorseli():
    """Site linki paylaşılınca çıkan 1200x630 görsel (og:image)."""
    G, Y, K = 1200, 630, 2
    im = Image.new("RGB", (G * K, Y * K), KREM)
    d = ImageDraw.Draw(im)
    m = isaret(900)
    im.paste(m, (150, (Y * K - m.height) // 2 - 40), m)
    x = 1180
    aralikli(d, x + 6, 380, "KKTC", f("InterDisplay-ExtraBold.otf", 76), MERCAN, 30)
    d.text((x, 450), "manşet", font=f("InterDisplay-Black.otf", 220), fill=LACIVERT)
    slogan = "Kuzey Kıbrıs'tan son dakika haberleri"
    fn = f("Inter-Bold.otf", 40)
    w = d.textlength(slogan, font=fn)
    d.rounded_rectangle((x + 6, 735, x + 6 + w + 64, 815), radius=40, fill=MERCAN)
    d.text((x + 38, 752), slogan, font=fn, fill="white")
    return im.resize((G, Y), Image.LANCZOS)


def favicon_svg():
    # Küçük boyutta çizgiler kaybolur: düz ada + nokta, krem zemin
    from haberci.marka import _projeksiyon, _ADA, LEFKOSA
    donustur, Y = _projeksiyon(56)
    yol = "M" + " L".join(f"{x + 4:.1f},{y + 32 - Y / 2:.1f}" for x, y in (donustur(a, b) for a, b in _ADA)) + "Z"
    lx, ly = donustur(*LEFKOSA)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<rect width="64" height="64" rx="14" fill="#fff6ea"/>'
            f'<path d="{yol}" fill="#0a2548"/>'
            f'<circle cx="{lx + 4:.1f}" cy="{ly + 32 - Y / 2:.1f}" r="4.6" fill="#ff5a3c" stroke="#fff6ea" stroke-width="1.6"/></svg>')


if __name__ == "__main__":
    cikti = Path(sys.argv[1]) if len(sys.argv) > 1 else KOK / "marka"
    cikti.mkdir(parents=True, exist_ok=True)
    profil().save(cikti / "profil-fotografi.png")
    kapak().save(cikti / "kapak-gorseli.png")
    isaret(1600).save(cikti / "logo-isaret.png")
    (KOK / "statik" / "logo.svg").write_text(isaret_svg(renk="#fff6ea", hale="#5b3a4a"), encoding="utf-8")
    (KOK / "statik" / "favicon.svg").write_text(favicon_svg(), encoding="utf-8")
    profil(512).save(KOK / "statik" / "apple-touch-icon.png")
    paylasim_gorseli().save(KOK / "statik" / "paylasim.png", optimize=True)
    print("Üretildi:", cikti)
