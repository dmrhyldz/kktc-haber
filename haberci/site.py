"""Arşivdeki haberlerden statik web sitesini (docs/ klasörü) üretir."""
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import ayarlar
from .topla import KATEGORILER, ascii_kucuk

from zoneinfo import ZoneInfo

KKTC_SAAT = ZoneInfo("Asia/Famagusta")  # kışın UTC+2, yazın UTC+3
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in ascii_kucuk(s)).strip("-")


def haber_yolu(h):
    """Haberin sitemizdeki kendi sayfasının yolu (kökten itibaren)."""
    parca = re.sub(r"-+", "-", slug(h["baslik"]))[:70].strip("-")
    return f"haber/{h['id']}-{parca}.html"


def tarih_yazi(ts):
    d = datetime.fromtimestamp(ts, KKTC_SAAT)
    return f"{d.day} {AYLAR[d.month - 1]} {d.year}, {d:%H:%M}"


def _surum():
    """CSS/JS değişince tarayıcı önbelleği yenilensin diye kısa içerik özeti."""
    ozet = hashlib.md5()
    for ad in ("stil.css", "site.js"):
        ozet.update((ayarlar.STATIK / ad).read_bytes())
    return ozet.hexdigest()[:8]


def sitemi_uret(haberler):
    env = Environment(loader=FileSystemLoader(ayarlar.SABLONLAR), autoescape=select_autoescape(["html"]))
    env.filters["tarih"] = tarih_yazi
    env.filters["slug"] = slug
    env.filters["saat"] = lambda ts: datetime.fromtimestamp(ts, KKTC_SAAT).strftime("%H:%M")
    env.filters["iso"] = lambda ts: datetime.fromtimestamp(ts, KKTC_SAAT).isoformat()

    cikti = ayarlar.CIKTI
    (cikti / "kategori").mkdir(parents=True, exist_ok=True)
    # Eski haber sayfaları silinmez: Google'da dizinlenmiş adresler kırılmasın
    (cikti / "haber").mkdir(parents=True, exist_ok=True)
    (cikti / "gunun-mansetleri").mkdir(parents=True, exist_ok=True)
    for h in haberler:
        h["yol"] = haber_yolu(h)
    for dosya in ayarlar.STATIK.iterdir():
        shutil.copy(dosya, cikti / dosya.name)

    mevcut_kat = [k for k in KATEGORILER if any(h["kategori"] == k for h in haberler)]
    kaynaklar = sorted({h["kaynak"] for h in haberler})
    simdi = datetime.now(KKTC_SAAT)
    ortak = dict(
        site_adi=ayarlar.SITE_ADI, slogan=ayarlar.SITE_SLOGAN, site_url=ayarlar.SITE_URL, ga_kimlik=ayarlar.GA_KIMLIK, surum=_surum(),
        kategoriler=mevcut_kat, kaynaklar=kaynaklar,
        guncelleme=tarih_yazi(simdi.timestamp()), yil=simdi.year,
    )

    # Ana sayfa
    son = haberler[: ayarlar.SAYFA_BASINA]
    manset = [h for h in son if h.get("gorsel")][:5]
    manset_id = {h["id"] for h in manset}
    akis = [h for h in son if h["id"] not in manset_id]
    kat_bloklari = []
    for k in mevcut_kat:
        liste = [h for h in haberler if h["kategori"] == k][:4]
        if liste:
            kat_bloklari.append((k, liste))
    (cikti / "index.html").write_text(env.get_template("index.html").render(
        kok="", aktif="", baslik_ek="", kanonik="", manset=manset, akis=akis, son_dakika=haberler[:10],
        kat_bloklari=kat_bloklari, **ortak), encoding="utf-8")

    # Kategori sayfaları
    for k in mevcut_kat:
        liste = [h for h in haberler if h["kategori"] == k][:120]
        (cikti / "kategori" / f"{slug(k)}.html").write_text(env.get_template("kategori.html").render(
            kok="../", aktif=k, baslik_ek=k, kanonik=f"kategori/{slug(k)}.html", kategori=k, haberler=liste, **ortak), encoding="utf-8")

    # Her haber için kendi sayfası
    # (sayfa içeriği sabit kalsın diye: "son güncelleme" yok, ilgili haberler bu haberden eskiler)
    sablon = env.get_template("haber.html")
    sabit = dict(ortak, guncelleme="")
    kat_sirali = {}
    for h in haberler:  # haberler yeniden eskiye sıralı
        kat_sirali.setdefault(h["kategori"], []).append(h)
    for h in haberler:
        liste = kat_sirali[h["kategori"]]
        i = liste.index(h)
        ilgili = liste[i + 1:i + 7]
        hedef = cikti / h["yol"]
        icerik = sablon.render(
            kok="../", aktif=h["kategori"], h=h, ilgili=ilgili, kanonik=h["yol"],
            sayfa_baslik=h["baslik"], aciklama=(h.get("ozet") or h["baslik"])[:160],
            og_resim=h.get("gorsel") or "", og_tur="article", **sabit)
        if not hedef.exists() or hedef.read_text(encoding="utf-8") != icerik:
            hedef.write_text(icerik, encoding="utf-8")

    # Günün Manşetleri: her gün için özet sayfası
    gunler = gunluk_ozetler(haberler)
    gs = env.get_template("gun.html")
    bugun_anahtar = simdi.strftime("%Y-%m-%d")
    for g in gunler:
        hedef = cikti / "gunun-mansetleri" / f"{g['anahtar']}.html"
        icerik = gs.render(kok="../", aktif="", g=g, kanonik=f"gunun-mansetleri/{g['anahtar']}.html",
                           sayfa_baslik=g["baslik"], aciklama=g["giris"][:160],
                           **(ortak if g["anahtar"] == bugun_anahtar else sabit))
        if not hedef.exists() or hedef.read_text(encoding="utf-8") != icerik:
            hedef.write_text(icerik, encoding="utf-8")
    (cikti / "gunun-mansetleri" / "index.html").write_text(env.get_template("gunler.html").render(
        kok="../", aktif="", gunler=gunler, kanonik="gunun-mansetleri/", sayfa_baslik="Günün Manşetleri",
        aciklama="Kuzey Kıbrıs'ta her günün öne çıkan haberleri, kategori kategori özet.", **ortak), encoding="utf-8")

    # Güven sayfaları (Hakkımızda, Künye, Gizlilik, İletişim)
    for ad, baslik, acik in SABIT_SAYFALAR:
        (cikti / f"{ad}.html").write_text(env.get_template(f"sayfalar/{ad}.html").render(
            kok="", aktif="", kanonik=f"{ad}.html", sayfa_baslik=baslik, aciklama=acik, **sabit), encoding="utf-8")

    # Arama için hafif JSON
    hafif = [{k: h[k] for k in ("baslik", "ozet", "link", "gorsel", "kaynak", "kategori", "zaman", "yol")} for h in haberler[:1000]]
    (cikti / "haberler.json").write_text(json.dumps(hafif, ensure_ascii=False), encoding="utf-8")

    # Kendi RSS akışımız
    (cikti / "rss.xml").write_text(rss(haberler[:50]), encoding="utf-8")

    # Arama motorları için robots.txt ve sitemap.xml
    taban = (ayarlar.SITE_URL or "").rstrip("/")
    if taban:
        (cikti / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\n\nSitemap: {taban}/sitemap.xml\n", encoding="utf-8")
        son_zaman = datetime.fromtimestamp(haberler[0]["zaman"], timezone.utc) if haberler else datetime.now(timezone.utc)
        adresler = [(f"{taban}/", "hourly", "1.0")] + [
            (f"{taban}/kategori/{slug(k)}.html", "hourly", "0.8") for k in mevcut_kat] + [
            (f"{taban}/{ad}.html", "monthly", "0.3") for ad, _, _ in SABIT_SAYFALAR]
        adresler = [(u, son_zaman, f, p) for u, f, p in adresler] + [
            (f"{taban}/gunun-mansetleri/{g['anahtar']}.html", g["son"], "daily", "0.7") for g in gunler] + [
            (f"{taban}/{h['yol']}", datetime.fromtimestamp(h["zaman"], timezone.utc), "daily", "0.6") for h in haberler]
        satirlar = "".join(
            f"<url><loc>{escape(u)}</loc><lastmod>{z.strftime('%Y-%m-%dT%H:%M:%SZ')}</lastmod>"
            f"<changefreq>{f}</changefreq><priority>{p}</priority></url>" for u, z, f, p in adresler)
        (cikti / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{satirlar}</urlset>\n', encoding="utf-8")

    # GitHub Pages'in Jekyll işlemesini kapat
    (cikti / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Site üretildi: {len(son)} haber ana sayfada, {len(mevcut_kat)} kategori.")


SABIT_SAYFALAR = [
    ("hakkimizda", "Hakkımızda", "KKTC Manşet nedir, haberleri nasıl derler? Kaynaklarımız ve telif yaklaşımımız."),
    ("kunye", "Künye", "KKTC Manşet künyesi: sahibi ve yayıncısı Digital Kıbrıs."),
    ("gizlilik", "Gizlilik Politikası", "KKTC Manşet gizlilik politikası: hangi bilgiler işlenir, çerez kullanımı."),
    ("iletisim", "İletişim", "KKTC Manşet ile iletişim: haber önerisi, düzeltme ve kaldırma talepleri."),
]

YEREL_ONCE = ["Kıbrıs", "Siyaset", "Ekonomi", "Asayiş", "Sağlık", "Eğitim", "Spor", "Kültür-Sanat",
              "Magazin", "Güney Kıbrıs", "Türkiye", "Dünya"]


def gunluk_ozetler(haberler, en_fazla_gun=60):
    """Haberleri KKTC saatine göre günlere ayırır, her gün için başlık + giriş metni + kategori listeleri üretir."""
    gruplar = {}
    for h in haberler:
        d = datetime.fromtimestamp(h["zaman"], KKTC_SAAT)
        gruplar.setdefault(d.strftime("%Y-%m-%d"), []).append(h)
    sonuc = []
    sinir = (datetime.now(KKTC_SAAT) - timedelta(days=en_fazla_gun)).strftime("%Y-%m-%d")
    for anahtar in sorted(gruplar, reverse=True):
        liste = gruplar[anahtar]
        if anahtar < sinir or len(liste) < 10:  # eski ya da çok az haberli günler için sayfa yok
            continue
        d = datetime.fromtimestamp(liste[0]["zaman"], KKTC_SAAT)
        gun_yazi = f"{d.day} {AYLAR[d.month - 1]} {d.year}"
        sayim = {}
        for h in liste:
            sayim[h["kategori"]] = sayim.get(h["kategori"], 0) + 1
        en_cok = sorted(sayim.items(), key=lambda x: -x[1])[:3]
        kaynak_say = len({h["kaynak"] for h in liste})
        giris = (f"{gun_yazi} tarihinde Kuzey Kıbrıs'ta {kaynak_say} haber kaynağından toplam {len(liste)} haber derlendi. "
                 "Günün gündeminde en çok " + ", ".join(f"{k} ({n})" for k, n in en_cok) + " haberleri öne çıktı.")
        bolumler = []
        for k in YEREL_ONCE:
            kl = [h for h in liste if h["kategori"] == k]
            if kl:
                bolumler.append((k, kl[:8], len(kl)))
        sonuc.append(dict(anahtar=anahtar, gun_yazi=gun_yazi, baslik=f"{gun_yazi} KKTC Gündemi: Günün Manşetleri",
                          giris=giris, bolumler=bolumler, adet=len(liste),
                          son=datetime.fromtimestamp(liste[0]["zaman"], timezone.utc)))
    return sonuc


def rss(haberler):
    url = ayarlar.SITE_URL or ""
    ogeler = []
    for h in haberler:
        ogeler.append(
            "<item>"
            f"<title>{escape(h['baslik'])}</title>"
            f"<link>{escape((url + '/' + h['yol']) if url and h.get('yol') else h['link'])}</link>"
            f"<guid isPermaLink=\"false\">{h['id']}</guid>"
            f"<description>{escape(h['ozet'])} (Kaynak: {escape(h['kaynak'])})</description>"
            f"<category>{escape(h['kategori'])}</category>"
            f"<pubDate>{format_datetime(datetime.fromtimestamp(h['zaman'], timezone.utc))}</pubDate>"
            "</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            f"<title>{escape(ayarlar.SITE_ADI)}</title><link>{escape(url)}</link>"
            f"<description>{escape(ayarlar.SITE_SLOGAN)}</description><language>tr</language>"
            + "".join(ogeler) + "</channel></rss>")
