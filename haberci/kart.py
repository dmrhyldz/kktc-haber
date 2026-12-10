"""Sosyal medya için başlıklı paylaşım görseli (1080x1350, Instagram dikey) üretir."""
import io
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import ayarlar
from .site import KKTC_SAAT, AYLAR

G, Y = 1080, 1350
KIRMIZI = (211, 18, 42)
KOYU = (20, 22, 26)

FONT_ADAYLARI = {
    "kalin": ["fontlar/Montserrat-ExtraBold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"],
    "normal": ["fontlar/Montserrat-SemiBold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/System/Library/Fonts/Supplemental/Arial.ttf", "C:/Windows/Fonts/arial.ttf"],
}


def font(tur, boyut):
    for yol in FONT_ADAYLARI[tur]:
        p = Path(yol) if Path(yol).is_absolute() else ayarlar.KOK / yol
        if p.exists():
            return ImageFont.truetype(str(p), boyut)
    return ImageFont.load_default(boyut)


def sar(ciz, metin, fnt, genislik):
    satirlar, satir = [], ""
    for kelime in metin.split():
        dene = (satir + " " + kelime).strip()
        if ciz.textlength(dene, font=fnt) <= genislik:
            satir = dene
        else:
            if satir:
                satirlar.append(satir)
            satir = kelime
    if satir:
        satirlar.append(satir)
    return satirlar


def baslik_sigdir(ciz, metin, genislik, maks_yukseklik):
    for boyut in range(92, 40, -4):
        fnt = font("kalin", boyut)
        satirlar = sar(ciz, metin, fnt, genislik)
        aralik = int(boyut * 1.18)
        sigiyor = all(ciz.textlength(s, font=fnt) <= genislik for s in satirlar)
        if sigiyor and len(satirlar) * aralik <= maks_yukseklik:
            return fnt, satirlar, aralik
    fnt = font("kalin", 44)
    aralik = 52
    satirlar = sar(ciz, metin, fnt, genislik)[: maks_yukseklik // aralik]
    satirlar[-1] = satirlar[-1].rstrip(".,") + "…"
    return fnt, satirlar, aralik


def foto_indir(url):
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": ayarlar.USER_AGENT})
        r.raise_for_status()
        return Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception:
        return None


def doldur(img, g, y):
    oran = max(g / img.width, y / img.height)
    img = img.resize((int(img.width * oran) + 1, int(img.height * oran) + 1), Image.LANCZOS)
    sol, ust = (img.width - g) // 2, (img.height - y) // 2
    return img.crop((sol, ust, sol + g, ust + y))


def arkaplan():
    """Fotoğrafsız şık arka plan: koyu degrade + kırmızı ışık."""
    img = Image.new("RGB", (G, Y), KOYU)
    isik = Image.new("RGB", (G, Y), (0, 0, 0))
    d = ImageDraw.Draw(isik)
    d.ellipse((-300, -350, 900, 650), fill=(120, 10, 25))
    d.ellipse((600, 900, 1500, 1700), fill=(60, 64, 74))
    isik = isik.filter(ImageFilter.GaussianBlur(160))
    return Image.blend(img, isik, 0.85)


def kart_uret(haber, hedef: Path):
    hedef.parent.mkdir(parents=True, exist_ok=True)
    foto = foto_indir(haber["gorsel"]) if (ayarlar.KARTTA_KAYNAK_FOTO and haber.get("gorsel")) else None

    if foto:
        img = Image.new("RGB", (G, Y), KOYU)
        img.paste(doldur(foto, G, 760), (0, 0))
        # fotoğrafın altını koyuya doğru erit
        maske = Image.linear_gradient("L").resize((G, 300))
        img.paste(Image.new("RGB", (G, 300), KOYU), (0, 460), maske)
        metin_ust, metin_alt = 800, Y - 170
    else:
        img = arkaplan()
        metin_ust, metin_alt = 260, Y - 200

    ciz = ImageDraw.Draw(img)
    kenar = 80

    # Üst: site adı
    ust_y = 70 if not foto else 50
    if foto:
        ciz.rounded_rectangle((kenar - 24, ust_y - 14, kenar + 24 + ciz.textlength(ayarlar.SITE_ADI, font=font("kalin", 40)), ust_y + 58),
                              radius=36, fill=(0, 0, 0))
    ciz.text((kenar, ust_y), ayarlar.SITE_ADI, font=font("kalin", 40), fill="white")

    # Başlığı sığdır, kategori etiketiyle birlikte boş alana ortala
    fnt, satirlar, aralik = baslik_sigdir(ciz, haber["baslik"], G - 2 * kenar, metin_alt - metin_ust - 20)
    blok = len(satirlar) * aralik
    y = metin_ust if foto else metin_ust + int((metin_alt - metin_ust - blok) * 0.4)

    kat = haber["kategori"].replace("i", "İ").upper()
    kf = font("kalin", 30)
    kg = ciz.textlength(kat, font=kf)
    ky = y - 90
    ciz.rounded_rectangle((kenar, ky, kenar + kg + 44, ky + 56), radius=28, fill=KIRMIZI)
    ciz.text((kenar + 22, ky + 11), kat, font=kf, fill="white")

    for s in satirlar:
        ciz.text((kenar, y), s, font=fnt, fill="white")
        y += aralik

    # Alt bilgi
    ciz.rectangle((kenar, Y - 150, kenar + 90, Y - 144), fill=KIRMIZI)
    d = datetime.fromtimestamp(haber["zaman"], KKTC_SAAT)
    tarih = f"{d.day} {AYLAR[d.month - 1]} {d.year}"
    ciz.text((kenar, Y - 120), f"Kaynak: {haber['kaynak']}", font=font("normal", 34), fill=(230, 232, 236))
    ciz.text((kenar, Y - 75), tarih, font=font("normal", 28), fill=(160, 166, 175))
    if ayarlar.SITE_URL:
        alan = ayarlar.SITE_URL.split("://", 1)[-1]
        nf = font("normal", 28)
        ciz.text((G - kenar - ciz.textlength(alan, font=nf), Y - 75), alan, font=nf, fill=(160, 166, 175))

    img.save(hedef, "JPEG", quality=90, optimize=True)
    return hedef
