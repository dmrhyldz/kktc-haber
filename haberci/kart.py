"""Sosyal medya için başlıklı paylaşım görseli (1080x1350, Instagram dikey) üretir. KKTC Manşet tarzı."""
import io
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

from . import ayarlar
from .marka import KREM, LACIVERT, MERCAN, isaret
from .site import AYLAR, KKTC_SAAT

G, Y = 1080, 1350
FONTLAR = Path(__file__).parent / "fontlar"
SOLUK = (150, 170, 198)


def font(ad, boyut):
    return ImageFont.truetype(str(FONTLAR / ad), boyut)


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
    for boyut in range(96, 40, -4):
        fnt = font("InterDisplay-Black.otf", boyut)
        satirlar = sar(ciz, metin, fnt, genislik)
        aralik = int(boyut * 1.14)
        sigiyor = all(ciz.textlength(s, font=fnt) <= genislik for s in satirlar)
        if sigiyor and len(satirlar) * aralik <= maks_yukseklik:
            return fnt, satirlar, aralik
    fnt = font("InterDisplay-Black.otf", 44)
    aralik = 50
    satirlar = sar(ciz, metin, fnt, genislik)[: max(1, maks_yukseklik // aralik)]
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


def tr_buyuk(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def kart_uret(haber, hedef: Path):
    hedef.parent.mkdir(parents=True, exist_ok=True)
    foto = foto_indir(haber["gorsel"]) if (ayarlar.KARTTA_KAYNAK_FOTO and haber.get("gorsel")) else None
    kenar = 80

    img = Image.new("RGB", (G, Y), LACIVERT)
    if foto:
        img.paste(doldur(foto, G, 700), (0, 0))
        maske = Image.linear_gradient("L").resize((G, 260))
        img.paste(Image.new("RGB", (G, 260), LACIVERT), (0, 440), maske)
        metin_ust, metin_alt = 790, Y - 190
        ciz0 = ImageDraw.Draw(img)
        etiket = f"Foto: {haber['kaynak']}"
        ef = font("Inter-SemiBold.otf", 17)
        eg = ciz0.textlength(etiket, font=ef)
        ciz0.rounded_rectangle((G - 40 - eg - 22, 28, G - 40, 58), radius=15, fill=(0, 0, 0))
        ciz0.text((G - 40 - eg - 11, 34), etiket, font=ef, fill=KREM)
    else:
        # arka planda büyük, silik ada
        ada = isaret(1250, renk=(18, 50, 94), nokta_var=False)
        img.paste(ada, (G - 880, Y - ada.height - 150), ada)
        metin_ust, metin_alt = 300, Y - 230

    ciz = ImageDraw.Draw(img)

    # Üst: logo
    logo_y = 64 if not foto else 48
    if foto:
        ciz.rounded_rectangle((kenar - 26, logo_y - 18, kenar + 330, logo_y + 86), radius=52, fill=LACIVERT)
    mini = isaret(128, renk=KREM, hale=None)
    img.paste(mini, (kenar - 4, logo_y + 34 - mini.height // 2), mini)
    ciz.text((kenar + 140, logo_y - 2), "K K T C", font=font("InterDisplay-ExtraBold.otf", 20), fill=MERCAN)
    ciz.text((kenar + 138, logo_y + 18), "manşet", font=font("InterDisplay-Black.otf", 50), fill=KREM)

    # Başlık
    fnt, satirlar, aralik = baslik_sigdir(ciz, haber["baslik"], G - 2 * kenar, metin_alt - metin_ust - 20)
    blok = len(satirlar) * aralik
    y = metin_ust if foto else metin_ust + int((metin_alt - metin_ust - blok) * 0.35)

    kat = tr_buyuk(haber["kategori"])
    kf = font("InterDisplay-ExtraBold.otf", 30)
    kg = ciz.textlength(kat, font=kf)
    ky = y - 92
    ciz.rounded_rectangle((kenar, ky, kenar + kg + 48, ky + 58), radius=29, fill=MERCAN)
    ciz.text((kenar + 24, ky + 12), kat, font=kf, fill="white")

    for s in satirlar:
        ciz.text((kenar, y), s, font=fnt, fill="white")
        y += aralik

    # Alt bilgi
    ciz.rounded_rectangle((kenar, Y - 158, kenar + 80, Y - 150), radius=4, fill=MERCAN)
    d = datetime.fromtimestamp(haber["zaman"], KKTC_SAAT)
    ciz.text((kenar, Y - 116), f"Kaynak: {haber['kaynak']}", font=font("Inter-SemiBold.otf", 24), fill=SOLUK)
    ciz.text((kenar, Y - 80), f"{d.day} {AYLAR[d.month - 1]} {d.year}", font=font("Inter-SemiBold.otf", 24), fill=SOLUK)
    if ayarlar.SITE_URL:
        alan = ayarlar.SITE_URL.split("://", 1)[-1]
        nf = font("Inter-SemiBold.otf", 28)
        ciz.text((G - kenar - ciz.textlength(alan, font=nf), Y - 80), alan, font=nf, fill=SOLUK)

    img.save(hedef, "JPEG", quality=90, optimize=True)
    return hedef
