"""KKTC Haber - ana komut.

  python calistir.py guncelle   -> haberleri çek, siteyi üret, paylaşılacakların görselini hazırla
  python calistir.py paylas     -> kuyruktaki haberleri Facebook / Instagram'a gönder
  python calistir.py hepsi      -> ikisini birden yap (bilgisayarında denemek için)
  python calistir.py kart-dene  -> örnek bir paylaşım görseli üret (docs/kartlar/ornek.jpg)
"""
import sys

from haberci import ayarlar
from haberci.paylas import kuyruk_hazirla, paylas
from haberci.site import sitemi_uret
from haberci.topla import topla, arsivi_oku


def guncelle():
    haberler, yeniler = topla()
    sitemi_uret(haberler)
    kuyruk_hazirla(haberler)


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else "hepsi"
    if komut == "guncelle":
        guncelle()
    elif komut == "paylas":
        paylas()
    elif komut == "hepsi":
        guncelle()
        paylas()
    elif komut == "kart-dene":
        from haberci.kart import kart_uret
        h = (arsivi_oku() or [{"baslik": "Ercan Havalimanı 11 ayda 5,6 milyon yolcuya hizmet verdi",
                               "kategori": "Ekonomi", "kaynak": "Örnek Kaynak", "zaman": 1796811039, "gorsel": ""}])[0]
        print(kart_uret(h, ayarlar.CIKTI / "kartlar" / "ornek.jpg"))
    else:
        print(__doc__)
