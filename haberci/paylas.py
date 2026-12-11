"""Yeni haberleri Facebook Sayfası'na ve Instagram işletme hesabına otomatik paylaşır (Meta Graph API)."""
import json
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from . import ayarlar
from .kart import kart_uret
from .topla import ascii_kucuk

KAYIT = ayarlar.DATA / "paylasimlar.json"
KUYRUK = ayarlar.DATA / "kuyruk.json"
KART_KLASOR = ayarlar.CIKTI / "kartlar"


def _oku(yol, varsayilan):
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else varsayilan


def _yaz(yol, veri):
    yol.parent.mkdir(exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")


def uyari(mesaj):
    # GitHub Actions ekranında sarı uyarı olarak görünür
    print(f"::warning::{mesaj}")


def etkin():
    fb = ayarlar.FB_PAYLAS and ayarlar.FB_SAYFA_ID and ayarlar.FB_SAYFA_TOKEN
    ig = ayarlar.IG_PAYLAS and ayarlar.IG_HESAP_ID and ayarlar.FB_SAYFA_TOKEN
    return bool(fb), bool(ig)


# ------------------------------------------------------------ 1) kuyruk + kart
def kuyruk_hazirla(haberler):
    """Paylaşılacak haberleri seç ve kart görsellerini üret (site yayınlanmadan önce çalışır)."""
    fb, ig = etkin()
    if not (fb or ig):
        _yaz(KUYRUK, [])
        print("Sosyal medya paylaşımı kapalı (FB_PAYLAS / IG_PAYLAS ayarlanmamış).")
        return []

    kayit = _oku(KAYIT, {})
    simdi = int(time.time())
    son24 = sum(1 for v in kayit.values() if simdi - v.get("zaman", 0) < 86400)
    hak = max(0, min(ayarlar.PAYLASIM_TUR_BASINA, ayarlar.PAYLASIM_GUNLUK - son24))
    saat = datetime.now(ZoneInfo("Asia/Famagusta")).hour
    if ayarlar.PAYLASIM_SESSIZ_BAS <= saat < ayarlar.PAYLASIM_SESSIZ_BIT:
        print(f"Gece sessiz saatler ({ayarlar.PAYLASIM_SESSIZ_BAS:02d}:00-{ayarlar.PAYLASIM_SESSIZ_BIT:02d}:00), paylaşım yok.")
        hak = 0

    izinli = {ascii_kucuk(k) for k in ayarlar.PAYLASIM_KATEGORILERI}
    secilen = []
    # en yeni haberden başla
    for h in sorted(haberler, key=lambda x: x["zaman"], reverse=True):
        if len(secilen) >= hak:
            break
        if h["id"] in kayit:
            continue
        if simdi - h["zaman"] > ayarlar.PAYLASIM_MAKS_YAS_DK * 60:
            continue
        if izinli and ascii_kucuk(h["kategori"]) not in izinli:
            continue
        secilen.append(h)

    for h in secilen:
        kart_uret(h, KART_KLASOR / f"{h['id']}.jpg")

    # eski kartları temizle (son 150 kart kalsın)
    if KART_KLASOR.exists():
        kartlar = sorted(KART_KLASOR.glob("*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in kartlar[150:]:
            p.unlink()

    _yaz(KUYRUK, secilen)
    print(f"Paylaşım kuyruğu: {len(secilen)} haber (son 24 saatte {son24} paylaşım yapıldı).")
    return secilen


# ------------------------------------------------------------ 2) paylaş
def _graph(yol):
    return f"https://graph.facebook.com/{ayarlar.GRAPH_SURUM}/{yol}"


def _kontrol(r):
    try:
        veri = r.json()
    except ValueError:
        veri = {"error": {"message": r.text[:300]}}
    if not r.ok or "error" in veri:
        hata = veri.get("error", {})
        raise RuntimeError(f"{hata.get('message', r.status_code)} (kod {hata.get('code')})")
    return veri


def etiketler(h):
    temel = ["#KKTC", "#Kıbrıs", "#KıbrısHaber", "#SonDakika"]
    kat = "#" + "".join(ch for ch in h["kategori"] if ch.isalnum())
    if kat not in temel:
        temel.append(kat)
    return " ".join(temel)


def fb_metin(h):
    parca = [h["baslik"]]
    if h.get("ozet"):
        parca.append(h["ozet"])
    if ayarlar.SITE_URL:
        from .site import haber_yolu
        parca.append(f"📰 Kaynak: {h['kaynak']}\n🔗 Haberin devamı: {ayarlar.SITE_URL}/{haber_yolu(h)}")
    else:
        parca.append(f"📰 Kaynak: {h['kaynak']}\n🔗 Haberin devamı: {h['link']}")
    parca.append(etiketler(h))
    return "\n\n".join(parca)


def ig_metin(h):
    parca = [h["baslik"]]
    if h.get("ozet"):
        parca.append(h["ozet"])
    parca.append(f"📰 Kaynak: {h['kaynak']}")
    parca.append("Haberin devamı için profildeki bağlantıya göz atın 👆" if ayarlar.SITE_URL else "")
    parca.append(etiketler(h))
    return "\n\n".join(p for p in parca if p)[:2150]


def fb_paylas(h, kart_yolu):
    with open(kart_yolu, "rb") as f:
        r = requests.post(_graph(f"{ayarlar.FB_SAYFA_ID}/photos"), timeout=60,
                          data={"caption": fb_metin(h), "published": "true", "access_token": ayarlar.FB_SAYFA_TOKEN},
                          files={"source": (kart_yolu.name, f, "image/jpeg")})
    veri = _kontrol(r)
    foto_id = veri["id"]
    # Instagram için herkese açık görsel adresi: Facebook'un yüklediği fotoğrafın adresi
    r = requests.get(_graph(foto_id), params={"fields": "images", "access_token": ayarlar.FB_SAYFA_TOKEN}, timeout=30)
    gorseller = _kontrol(r).get("images", [])
    url = max(gorseller, key=lambda g: g.get("width", 0))["source"] if gorseller else ""
    return veri.get("post_id", foto_id), url


def ig_paylas(h, gorsel_url):
    r = requests.post(_graph(f"{ayarlar.IG_HESAP_ID}/media"), timeout=60,
                      data={"image_url": gorsel_url, "caption": ig_metin(h), "access_token": ayarlar.FB_SAYFA_TOKEN})
    kap = _kontrol(r)["id"]
    for _ in range(20):  # görselin işlenmesini bekle (en fazla ~1 dk)
        r = requests.get(_graph(kap), params={"fields": "status_code", "access_token": ayarlar.FB_SAYFA_TOKEN}, timeout=30)
        durum = _kontrol(r).get("status_code")
        if durum == "FINISHED":
            break
        if durum in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram görseli işleyemedi ({durum})")
        time.sleep(3)
    r = requests.post(_graph(f"{ayarlar.IG_HESAP_ID}/media_publish"), timeout=60,
                      data={"creation_id": kap, "access_token": ayarlar.FB_SAYFA_TOKEN})
    return _kontrol(r)["id"]


def site_gorseli_bekle(url, sure=300):
    """Facebook kapalıysa Instagram görseli sitemizden alınır; yayına çıkmasını bekle."""
    bitis = time.time() + sure
    while time.time() < bitis:
        try:
            if requests.head(url, timeout=10).status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(10)
    return False


def sayfa_anahtari_coz():
    """Kullanıcı anahtarı verildiyse ondan Sayfa anahtarını al (ikisi de çalışsın)."""
    try:
        r = requests.get(_graph(ayarlar.FB_SAYFA_ID), timeout=30,
                         params={"fields": "access_token", "access_token": ayarlar.FB_SAYFA_TOKEN})
        sayfa = r.json().get("access_token") if r.ok else None
        if sayfa:
            ayarlar.FB_SAYFA_TOKEN = sayfa
            print("Sayfa anahtarı hazır.")
        elif not r.ok:
            uyari(f"Facebook anahtarı kontrol edilemedi: {r.text[:200]}")
    except requests.RequestException as e:
        uyari(f"Facebook anahtarı kontrol edilemedi: {e}")


def paylas():
    fb, ig = etkin()
    kuyruk = _oku(KUYRUK, [])
    if not kuyruk or not (fb or ig):
        print("Paylaşılacak haber yok.")
        return
    if ayarlar.FB_SAYFA_ID:
        sayfa_anahtari_coz()
    kayit = _oku(KAYIT, {})

    for h in kuyruk:
        kart_yolu = KART_KLASOR / f"{h['id']}.jpg"
        if not kart_yolu.exists():
            kart_uret(h, kart_yolu)
        sonuc = {"zaman": int(time.time()), "baslik": h["baslik"]}
        gorsel_url = ""

        if fb:
            try:
                sonuc["fb"], gorsel_url = fb_paylas(h, kart_yolu)
                print(f"✓ Facebook: {h['baslik']}")
            except Exception as e:
                uyari(f"Facebook paylaşımı başarısız: {e}")
                sonuc["fb_hata"] = str(e)

        if ig:
            if not gorsel_url and ayarlar.SITE_URL:
                gorsel_url = f"{ayarlar.SITE_URL}/kartlar/{h['id']}.jpg"
                if not site_gorseli_bekle(gorsel_url):
                    gorsel_url = ""
            if not gorsel_url:
                uyari("Instagram için herkese açık görsel adresi yok. SITE_URL ayarını kontrol et.")
            else:
                try:
                    sonuc["ig"] = ig_paylas(h, gorsel_url)
                    print(f"✓ Instagram: {h['baslik']}")
                except Exception as e:
                    uyari(f"Instagram paylaşımı başarısız: {e}")
                    sonuc["ig_hata"] = str(e)

        kayit[h["id"]] = sonuc
        time.sleep(5)

    # kayıt dosyası şişmesin: son 2000 kayıt
    kayit = dict(sorted(kayit.items(), key=lambda kv: kv[1].get("zaman", 0))[-2000:])
    _yaz(KAYIT, kayit)
    _yaz(KUYRUK, [])
