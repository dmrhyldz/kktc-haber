"""Tüm ayarlar ortam değişkenlerinden (GitHub Secrets / Variables) okunur."""
import os
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
DATA = KOK / "data"
CIKTI = KOK / "docs"            # GitHub Pages bu klasörü yayınlar
SABLONLAR = KOK / "sablonlar"
STATIK = KOK / "statik"


def _bool(ad, varsayilan=False):
    v = os.getenv(ad)
    if v is None or v.strip() == "":
        return varsayilan
    return v.strip().lower() in ("1", "true", "evet", "yes", "on")


def _int(ad, varsayilan):
    try:
        return int(os.getenv(ad, "").strip() or varsayilan)
    except ValueError:
        return varsayilan


SITE_ADI = os.getenv("SITE_ADI", "").strip() or "KKTC Manşet"
GA_KIMLIK = os.getenv("GA_KIMLIK", "").strip() or "G-1HGNBM02WW"  # Google Analytics 4 ölçüm kimliği
SITE_SLOGAN = os.getenv("SITE_SLOGAN", "").strip() or "Kuzey Kıbrıs'tan son dakika haberleri, tek sayfada"
SITE_URL = (os.getenv("SITE_URL", "").strip() or "").rstrip("/")

SAKLANACAK_HABER = _int("SAKLANACAK_HABER", 3000)      # arşivde tutulan en fazla haber
SAYFA_BASINA = _int("SAYFA_BASINA", 60)               # ana sayfada gösterilen haber
OZET_UZUNLUK = _int("OZET_UZUNLUK", 260)              # özet karakter sınırı
SAYFADAN_GORSEL_BUL = _bool("SAYFADAN_GORSEL_BUL", True)  # RSS'te görsel yoksa haberin sayfasındaki og:image'ı kullan

# --- Sosyal medya ---
GRAPH_SURUM = os.getenv("GRAPH_SURUM", "").strip() or "v27.0"
FB_SAYFA_ID = os.getenv("FB_SAYFA_ID", "").strip()
FB_SAYFA_TOKEN = os.getenv("FB_SAYFA_TOKEN", "").strip()
IG_HESAP_ID = os.getenv("IG_HESAP_ID", "").strip()
FB_PAYLAS = _bool("FB_PAYLAS", False)
IG_PAYLAS = _bool("IG_PAYLAS", False)
PAYLASIM_TUR_BASINA = _int("PAYLASIM_TUR_BASINA", 1)   # her çalışmada en fazla kaç haber paylaşılsın
PAYLASIM_GUNLUK = _int("PAYLASIM_GUNLUK", 45)          # 24 saatte en fazla kaç paylaşım (Instagram sınırı 50)
# Gece sessiz saatler (KKTC saati): bu aralıkta paylaşım yapılmaz, hak gündüze kalır
PAYLASIM_SESSIZ_BAS = _int("PAYLASIM_SESSIZ_BAS", 1)
PAYLASIM_SESSIZ_BIT = _int("PAYLASIM_SESSIZ_BIT", 7)
# Boş bırakılırsa tüm kategoriler paylaşılır. Örnek: "Kıbrıs,Siyaset,Ekonomi"
PAYLASIM_KATEGORILERI = [k.strip() for k in os.getenv("PAYLASIM_KATEGORILERI", "").split(",") if k.strip()]
# Kart görselinde kaynağın fotoğrafını kullan (telif riski var, varsayılan kapalı)
KARTTA_KAYNAK_FOTO = _bool("KARTTA_KAYNAK_FOTO", False)
# Paylaşılacak haber en fazla kaç dakikalık olsun (eski haberler paylaşılmasın)
PAYLASIM_MAKS_YAS_DK = _int("PAYLASIM_MAKS_YAS_DK", 180)

USER_AGENT = "Mozilla/5.0 (compatible; KKTCHaberBot/1.0; +https://github.com)"
