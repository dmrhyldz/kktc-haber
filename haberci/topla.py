"""RSS kaynaklarından haberleri çeker, temizler, kategorize eder ve arşive ekler."""
import hashlib
import html
import json
import re
import time
from calendar import timegm
from datetime import datetime, timezone

import feedparser
import requests

from . import ayarlar

# ---------------------------------------------------------------- kategoriler
KATEGORILER = ["Kıbrıs", "Siyaset", "Ekonomi", "Asayiş", "Spor", "Sağlık", "Eğitim",
               "Kültür-Sanat", "Magazin", "Türkiye", "Güney Kıbrıs", "Dünya"]

# Kaynağın kendi kategori adı -> bizim kategori
KATEGORI_ESLE = {
    "kibris": "Kıbrıs", "kktc": "Kıbrıs", "gundem": "Kıbrıs", "yerel": "Kıbrıs", "haber": "Kıbrıs",
    "kibris haberleri": "Kıbrıs", "manset": "Kıbrıs", "son dakika": "Kıbrıs",
    "siyaset": "Siyaset", "politika": "Siyaset",
    "ekonomi": "Ekonomi", "ekonomi & finans": "Ekonomi", "is dunyasi": "Ekonomi", "finans": "Ekonomi",
    "asayis": "Asayiş", "polis": "Asayiş", "adli haberler": "Asayiş", "adliye": "Asayiş", "kaza": "Asayiş",
    "spor": "Spor", "futbol": "Spor", "basketbol": "Spor",
    "saglik": "Sağlık", "egitim": "Eğitim",
    "kultur": "Kültür-Sanat", "kultur-sanat": "Kültür-Sanat", "kultur sanat": "Kültür-Sanat", "sanat": "Kültür-Sanat",
    "magazin": "Magazin", "yasam": "Magazin",
    "turkiye": "Türkiye",
    "guney kibris": "Güney Kıbrıs", "rum basini": "Güney Kıbrıs", "rum basinindan": "Güney Kıbrıs",
    "dunya": "Dünya", "dis haberler": "Dünya",
}

# Kaynak kategori vermezse başlık/özetteki kelimelerden tahmin
ANAHTAR = [
    ("Spor", ["maç", "gol", "lig", "futbol", "basketbol", "voleybol", "şampiyon", "antrenör", "teknik direktör", "spor"]),
    ("Asayiş", ["tutuklandı", "tutuklu", "zanlı", "polis", "kaza", "yaralandı", "hayatını kaybetti", "mahkeme",
                "uyuşturucu", "hırsızlık", "operasyon", "gözaltı", "yangın", "sanık", "hapis"]),
    ("Siyaset", ["bakan", "başbakan", "cumhurbaşkanı", "meclis", "milletvekili", "parti", "ubp", "ctp", "hp ",
                 "dp ", "tdp", "seçim", "hükümet", "erhürman", "müzakere", "kıbrıs sorunu", "guterres"]),
    ("Ekonomi", ["enflasyon", "döviz", "sterlin", "euro", "fiyat", "zam", "maaş", "asgari ücret", "bütçe",
                 "ihracat", "turizm", "otel", "banka", "kredi", "vergi", "ekonomi"]),
    ("Sağlık", ["hastane", "sağlık", "doktor", "tabip", "aşı", "hasta", "ilaç", "virüs"]),
    ("Eğitim", ["okul", "öğrenci", "öğretmen", "üniversite", "eğitim", "sınav", "ders yılı"]),
    ("Güney Kıbrıs", ["rum ", "hristodulidis", "güney kıbrıs", "limasol", "baf ", "larnaka"]),
    ("Dünya", ["abd", "rusya", "ukrayna", "israil", "gazze", "avrupa birliği", "çin", "almanya", "ingiltere"]),
]

# Bu yer adları geçiyorsa haber "Dünya" sayılmasın
YEREL = ["kktc", "lefkoşa", "girne", "gazimağusa", "mağusa", "güzelyurt", "iskele", "lefke", "ercan", "değirmenlik"]

TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")


def ascii_kucuk(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower().translate(TR_ASCII)


def kategori_bul(kaynak_kategorileri, baslik, ozet):
    metin = " " + (baslik + " " + ozet).replace("İ", "i").replace("I", "ı").lower() + " "
    yerel = any(y in metin for y in YEREL)
    for k in kaynak_kategorileri:
        kat = KATEGORI_ESLE.get(ascii_kucuk(k).strip())
        if kat and kat != "Kıbrıs" and not (yerel and kat in ("Dünya", "Güney Kıbrıs")):
            return kat
    for kat, kelimeler in ANAHTAR:
        if yerel and kat in ("Dünya", "Güney Kıbrıs"):
            continue
        if any(k in metin for k in kelimeler):
            return kat
    if yerel:
        return "Kıbrıs"
    for k in kaynak_kategorileri:
        anahtar = ascii_kucuk(k).strip()
        if anahtar in KATEGORI_ESLE:
            return KATEGORI_ESLE[anahtar]
    return "Kıbrıs"


# ---------------------------------------------------------------- yardımcılar
ETIKET = re.compile(r"<[^>]+>")
BOSLUK = re.compile(r"\s+")
IMG = re.compile(r"<img[^>]+src=[\"']([^\"']+)[\"']", re.I)
OG_IMG = re.compile(r"<meta[^>]+(?:property|name)=[\"'](?:og:image|twitter:image)[\"'][^>]*content=[\"']([^\"']+)", re.I)
OG_IMG2 = re.compile(r"<meta[^>]+content=[\"']([^\"']+)[\"'][^>]*(?:property|name)=[\"'](?:og:image|twitter:image)[\"']", re.I)


def temiz_metin(s):
    s = ETIKET.sub(" ", s or "")
    s = html.unescape(s)
    return BOSLUK.sub(" ", s).strip()


def kisalt(s, n):
    if len(s) <= n:
        return s
    kes = s[:n].rsplit(" ", 1)[0].rstrip(",;:-–")
    return kes + "…"


def baslik_anahtari(baslik):
    """Aynı haberin farklı kaynaklarda tekrarını yakalamak için başlığı sadeleştir."""
    s = ascii_kucuk(temiz_metin(baslik))
    s = re.sub(r"[^a-z0-9 ]", "", s)
    return " ".join(s.split()[:9])


def olay_kelimeleri(h):
    """Başlık ve özetteki kelimelerin kökleri (yaklaşık: ilk 5 harf)."""
    s = ascii_kucuk(h["baslik"] + " " + h["ozet"])
    return {k[:5] for k in re.findall(r"[a-z0-9]+", s) if len(k) > 2}


def benzeri_var(haber, digerleri):
    """Aynı olay başka bir kaynaktan, farklı başlıkla da olsa 48 saat içinde gelmiş mi?"""
    a = olay_kelimeleri(haber)
    for d in digerleri:
        if d["kaynak"] == haber["kaynak"] or abs(d["zaman"] - haber["zaman"]) > 48 * 3600:
            continue
        b = olay_kelimeleri(d)
        ortak = len(a & b)
        if ortak >= 8 and ortak / min(len(a), len(b)) >= 0.65:
            return True
    return False


def haber_id(link):
    return hashlib.sha1(link.encode("utf-8")).hexdigest()[:12]


def gorsel_bul(entry):
    for m in entry.get("media_content", []) or []:
        if m.get("url") and ("image" in (m.get("type") or "image") or m.get("medium") == "image"):
            return m["url"]
    for m in entry.get("media_thumbnail", []) or []:
        if m.get("url"):
            return m["url"]
    for l in entry.get("links", []) or []:
        if l.get("rel") == "enclosure" and (l.get("type") or "").startswith("image") and l.get("href"):
            return l["href"]
    for e in entry.get("enclosures", []) or []:
        if (e.get("type") or "").startswith("image") and e.get("href"):
            return e["href"]
    icerik = entry.get("summary", "") + " ".join(c.get("value", "") for c in entry.get("content", []) or [])
    m = IMG.search(icerik)
    if m:
        return html.unescape(m.group(1))
    return ""


def sayfadan_gorsel(link, oturum):
    try:
        r = oturum.get(link, timeout=10, headers={"User-Agent": ayarlar.USER_AGENT})
        if r.ok:
            parca = r.text[:200000]
            m = OG_IMG.search(parca) or OG_IMG2.search(parca)
            if m:
                return html.unescape(m.group(1))
    except requests.RequestException:
        pass
    return ""


def zaman(entry):
    for alan in ("published_parsed", "updated_parsed"):
        t = entry.get(alan)
        if t:
            ts = timegm(t)
            # gelecekteki tarihleri şimdiye çek
            return min(ts, int(time.time()))
    return int(time.time())


# ---------------------------------------------------------------- ana işlev
def kaynaklari_oku():
    with open(ayarlar.KOK / "kaynaklar.json", encoding="utf-8") as f:
        return [k for k in json.load(f)["kaynaklar"] if k.get("aktif", True)]


def arsivi_oku():
    yol = ayarlar.DATA / "haberler.json"
    if yol.exists():
        return json.loads(yol.read_text(encoding="utf-8"))
    return []


def arsivi_yaz(haberler):
    ayarlar.DATA.mkdir(exist_ok=True)
    (ayarlar.DATA / "haberler.json").write_text(
        json.dumps(haberler, ensure_ascii=False, indent=1), encoding="utf-8")


def topla():
    arsiv = arsivi_oku()
    bilinen_id = {h["id"] for h in arsiv}
    bilinen_baslik = {baslik_anahtari(h["baslik"]) for h in arsiv}
    oturum = requests.Session()
    yeniler = []
    rapor = []

    for kaynak in kaynaklari_oku():
        try:
            r = oturum.get(kaynak["rss"], timeout=20, headers={"User-Agent": ayarlar.USER_AGENT})
            r.raise_for_status()
            feed = feedparser.parse(r.content)
        except Exception as e:  # bir kaynak bozuksa diğerleri devam etsin
            rapor.append(f"  ✗ {kaynak['ad']}: {e}")
            continue

        adet = atlanan = 0
        for entry in feed.entries[:40]:
            link = (entry.get("link") or "").strip()
            baslik = temiz_metin(entry.get("title", ""))
            if not link or not baslik:
                continue
            hid = haber_id(link)
            banahtar = baslik_anahtari(baslik)
            if hid in bilinen_id or banahtar in bilinen_baslik:
                continue

            ozet = temiz_metin(entry.get("summary", "") or entry.get("description", ""))
            if ozet.startswith(baslik):
                ozet = ozet[len(baslik):].strip(" -–:")
            ozet = kisalt(ozet, ayarlar.OZET_UZUNLUK)

            # kaynaklar.json'da "benzerleri_atla": true olan kaynakta, bizde zaten olan olayı alma
            if kaynak.get("benzerleri_atla") and benzeri_var(
                    {"baslik": baslik, "ozet": ozet, "kaynak": kaynak["ad"], "zaman": zaman(entry)},
                    arsiv + yeniler):
                atlanan += 1
                continue

            gorsel = gorsel_bul(entry)
            if not gorsel and ayarlar.SAYFADAN_GORSEL_BUL:
                gorsel = sayfadan_gorsel(link, oturum)
            if gorsel.startswith("//"):
                gorsel = "https:" + gorsel
            if gorsel.startswith("http://"):
                gorsel = "https://" + gorsel[7:]

            kaynak_kat = [t.get("term", "") for t in entry.get("tags", []) or []]
            yeniler.append({
                "id": hid,
                "baslik": baslik,
                "ozet": ozet,
                "link": link,
                "gorsel": gorsel,
                "kaynak": kaynak["ad"],
                "kaynak_site": kaynak.get("site", ""),
                "kategori": kategori_bul(kaynak_kat, baslik, ozet),
                "zaman": zaman(entry),
                "eklendi": int(time.time()),
            })
            bilinen_id.add(hid)
            bilinen_baslik.add(banahtar)
            adet += 1
        rapor.append(f"  ✓ {kaynak['ad']}: {adet} yeni haber" + (f", {atlanan} benzer haber atlandı" if atlanan else ""))

    hepsi = sorted(arsiv + yeniler, key=lambda h: h["zaman"], reverse=True)[: ayarlar.SAKLANACAK_HABER]
    arsivi_yaz(hepsi)
    print("Kaynaklar:\n" + "\n".join(rapor))
    print(f"Toplam {len(yeniler)} yeni haber, arşivde {len(hepsi)} haber.")
    return hepsi, yeniler


def simdi_iso():
    return datetime.now(timezone.utc).isoformat()
