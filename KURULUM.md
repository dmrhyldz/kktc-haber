# KKTC Haber – Kurulum Rehberi

Bu proje kendi kendine çalışan bir haber sitesidir:

- Her **20 dakikada bir** KKTC haber sitelerinin RSS akışlarından yeni haberleri çeker
  (Yenidüzen, Kıbrıs Genç TV, Havadis, Gündem Kıbrıs, Özgür Gazete, Kıbrıs Gerçek).
- Aynı haberi iki kez göstermez, haberleri kategorilere ayırır (Kıbrıs, Siyaset, Ekonomi, Asayiş, Spor…).
- Sitede **başlık + kısa özet + görsel** gösterir; okuyucu "devamı" için haberin asıl kaynağına gider.
  (Haberin tamamını kopyalamadığımız için telif açısından güvenli taraftayız.)
- İstersen her yeni haberi, üzerine başlık yazılmış bir görselle **Facebook Sayfana ve Instagram hesabına otomatik paylaşır**.

Her şey **GitHub** üzerinde **ücretsiz** çalışır: sunucu kiralamana gerek yok.

---

## 1. Siteyi yayına almak (yaklaşık 15 dakika)

### 1.1 GitHub hesabı ve depo
1. <https://github.com> adresinde ücretsiz hesap aç (varsa giriş yap).
2. Sağ üstte **+ → New repository**.
3. İsim ver (örnek: `kktc-haber`), **Public** seç (ücretsiz yayın için gerekli), **Create repository**.

### 1.2 Dosyaları yükle
En kolayı: Claude'a GitHub hesabını bağla, depo adını söyle; dosyaları o yüklesin.

Kendin yüklemek istersen Terminal'de proje klasöründe:
```bash
cd ~/Projeler/kktc-haber
git init -b main
git add .
git commit -m "İlk kurulum"
git remote add origin https://github.com/KULLANICI_ADIN/kktc-haber.git
git push -u origin main
```
> Not: Web sitesine sürükle-bırak ile yüklersen Mac gizli klasörleri (`.github`) atlayabilir.
> O klasör olmadan otomatik çalışma olmaz. Bu yüzden yukarıdaki yolu öneriyorum.

### 1.3 Yayını aç
1. Depoda **Settings → Pages**.
2. **Source** kısmında **GitHub Actions** seç.

### 1.4 Site adresini ve adını gir
**Settings → Secrets and variables → Actions → Variables** sekmesi → **New repository variable**:

| Ad | Örnek değer | Ne işe yarar |
|---|---|---|
| `SITE_URL` | `https://KULLANICI_ADIN.github.io/kktc-haber` | Sitenin adresi (paylaşımlarda kullanılır) |
| `SITE_ADI` | `KKTC Haber` | Sitenin üstünde yazan isim |
| `SITE_SLOGAN` | `Kuzey Kıbrıs'tan son dakika haberleri` | Alt başlık |

### 1.5 İlk çalıştırma
**Actions** sekmesi → solda **Haberleri güncelle** → **Run workflow**.
2-3 dakika sonra site `SITE_URL` adresinde açılır. Bundan sonra her 20 dakikada kendiliğinden güncellenir.

---

## 2. Facebook ve Instagram otomatik paylaşım

### 2.1 Hazırlık
1. Bir **Facebook Sayfası** (kişisel profil değil, Sayfa) olmalı.
2. Instagram hesabın **Profesyonel hesap** (İşletme veya İçerik Üreticisi) olmalı:
   Instagram → Ayarlar → Hesap türü ve araçlar → Profesyonel hesaba geç.
3. Instagram hesabını Facebook Sayfasına bağla:
   **Meta Business Suite → Ayarlar → Hesaplar → Instagram hesapları → Bağla**.

### 2.2 Meta uygulaması oluştur
1. <https://developers.facebook.com> → giriş yap → **Uygulamalarım → Uygulama oluştur**.
2. Kullanım amacı olarak **Sayfa yönetimi / içerik yayınlama** ve **Instagram'da içerik yönetimi** seçeneklerini seç
   (menü adları zaman zaman değişebilir; "Pages" ve "Instagram" geçenleri seç).
3. Uygulama **Geliştirme** modunda kalabilir. Sayfa ve Instagram senin olduğu ve uygulamanın yöneticisi sen olduğun için
   Meta incelemesine (App Review) gerek yoktur.

### 2.3 Süresi dolmayan Sayfa anahtarı (token) al
1. <https://developers.facebook.com/tools/explorer> (Graph API Explorer) aç.
2. Sağda uygulamanı seç. **İzinler** kısmına şunları ekle:
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`,
   `instagram_content_publish`, `business_management`
3. **Generate Access Token** → Facebook izin penceresinde Sayfanı ve Instagram hesabını seçip onayla.
4. Çıkan anahtarı kopyala → <https://developers.facebook.com/tools/debug/accesstoken> sayfasına yapıştır →
   **Debug** → en altta **Extend Access Token** (uzun süreli anahtar). Yeni anahtarı kopyala.
5. Graph API Explorer'a geri dön, anahtar kutusuna bu **uzun süreli** anahtarı yapıştır ve şu isteği çalıştır:
   `me/accounts`
   Listede Sayfanı bul. Oradaki `access_token` = **Sayfa anahtarı** (süresi dolmaz), `id` = **Sayfa ID**.
6. Yine Explorer'da (bu kez Sayfa anahtarıyla) şunu çalıştır:
   `SAYFA_ID?fields=instagram_business_account`
   Çıkan `id` = **Instagram hesap ID**.

> Sayfa anahtarı şifren gibidir. Kimseyle paylaşma, sadece GitHub Secrets'a koy.

### 2.4 Bilgileri GitHub'a gir
**Settings → Secrets and variables → Actions**

**Secrets** sekmesi (gizli bilgiler):

| Ad | Değer |
|---|---|
| `FB_SAYFA_ID` | Sayfa ID |
| `FB_SAYFA_TOKEN` | Sayfa anahtarı |
| `IG_HESAP_ID` | Instagram hesap ID |

**Variables** sekmesi (ayarlar):

| Ad | Değer | Açıklama |
|---|---|---|
| `FB_PAYLAS` | `true` | Facebook paylaşımını açar |
| `IG_PAYLAS` | `true` | Instagram paylaşımını açar |
| `PAYLASIM_TUR_BASINA` | `2` | Her 20 dakikada en fazla kaç haber paylaşılsın |
| `PAYLASIM_GUNLUK` | `25` | 24 saatte en fazla kaç paylaşım (Instagram'ın günlük sınırı var, takipçiyi de bunaltmamak için) |
| `PAYLASIM_KATEGORILERI` | `Kıbrıs,Siyaset,Ekonomi,Asayiş` | Sadece bu kategoriler paylaşılsın (boş = hepsi) |
| `KARTTA_KAYNAK_FOTO` | `false` | `true` yaparsan paylaşım görselinde haberin kendi fotoğrafı kullanılır. **Dikkat:** fotoğraf haber sitesine aittir, telif şikâyeti riski vardır. `false` iken şık, yazılı bir kapak kullanılır. |

Bitti. Bir sonraki çalışmada yeni haberler otomatik paylaşılır. Sorun olursa **Actions** sekmesindeki son çalışmaya tıkla;
sarı uyarılarda hatanın nedeni Türkçe yazar.

---

## 3. Sık sorulanlar

**Yeni haber kaynağı nasıl eklerim?**
`kaynaklar.json` dosyasına aynı biçimde bir satır ekle (sitenin RSS adresi gerekir). `"aktif": false` yaparsan o kaynak kapanır.

**Kendi alan adımı (ör. kktchaber.com) kullanabilir miyim?**
Evet. Alan adını al (yılda ~10-15 $), **Settings → Pages → Custom domain** kısmına yaz, alan adı firmasında
GitHub'ın gösterdiği DNS kayıtlarını ekle. Sonra `SITE_URL` değişkenini yeni adresle güncelle.

**Maliyeti ne?**
Açık (public) depoda GitHub Actions ve GitHub Pages ücretsizdir. Meta API'si de ücretsizdir.

**Güncellemeler neden bazen 20 dakikadan geç geliyor?**
GitHub zamanlanmış işleri yoğunlukta birkaç dakika geciktirebilir. Normaldir.

**Bilgisayarımda denemek istersem?**
```bash
cd ~/Projeler/kktc-haber
python3 -m pip install -r requirements.txt
python3 calistir.py guncelle      # haberleri çeker, docs/ klasörüne siteyi üretir
open docs/index.html              # siteyi tarayıcıda açar
python3 calistir.py kart-dene     # örnek paylaşım görseli: docs/kartlar/ornek.jpg
```

---

## Dosyalar ne işe yarıyor?

| Dosya / klasör | Görev |
|---|---|
| `kaynaklar.json` | Haber kaynakları listesi |
| `calistir.py` | Ana komut |
| `haberci/topla.py` | RSS'leri okur, tekrarları ayıklar, kategori bulur |
| `haberci/site.py` + `sablonlar/` + `statik/` | Web sitesini üretir (tasarım burada) |
| `haberci/kart.py` | Instagram/Facebook için başlıklı görsel üretir |
| `haberci/paylas.py` | Facebook ve Instagram'a gönderir |
| `.github/workflows/guncelle.yml` | Her 20 dakikada her şeyi çalıştıran otomatik görev |
| `data/` | Haber arşivi ve paylaşım kaydı (otomatik dolar) |
| `docs/` | Üretilen site (otomatik dolar) |
