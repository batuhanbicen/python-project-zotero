# Mini Zotero • Kişi 1

Bu modül makale ve kitap bilgilerini doğrular, SQLite içinde saklar ve seçilen kaynağın ayrıntılarını gösterir. Kişi 1’in formu ve mesajları Türkçedir. PDF, not ve kaynakça panelleri ekip arkadaşlarının mevcut dilini kullanır.

## Windows’ta ilk çalıştırma

Python 3.12 kurulu olmalı. ZIP’i çıkarıp `main.py` dosyasının bulunduğu klasörde PowerShell açın. İlk iki komut ortamı bir kez hazırlar. Son komut üç örnek kayıtla geçici demoyu açar.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m demos.demo_references
```

**Demo kapanınca yaptığınız değişiklikler silinir.** Kayıtları saklamak için aşağıdaki komutla ana uygulamayı çalıştırın. İlk açılışta liste boştur. Veritabanı otomatik olarak `data/zotero.db` yolunda oluşturulur. Kütüphaneyi korumak için bu klasörü saklayın.

```powershell
.\.venv\Scripts\python.exe main.py
```

## İki dakikalık sunum

1. **Yeni kaynak** düğmesini seçin. **Kitap** türünü işaretleyin. Başlığı boş bırakarak kaydetmeyi deneyin. Hata mesajı formda görünür.
2. Başlığa *Bilgiye Erişim*, yazarlara ayrı satırlarda *Deniz Kaya* ve *Ece Yılmaz*, yıla *2024* yazın. **Kaydet** düğmesine basın. Soldaki liste ve sağdaki ayrıntılar güncellenir.
3. **Düzenle** ile yılı değiştirin. Ana uygulamadaysanız kapatıp yeniden açın ve kalıcılığı gösterin.
4. Demoda yeni bir makaleye örnek kayıtlardan birinin DOI değerini `https://doi.org/10.1234/DEMO.NETWORK` biçiminde yazın ve başlık girin. Aynı DOI ikinci kez kaydedilemez. DOI olmadan iki farklı kayıt eklenebilir.
5. Kendi deneme kaydınızda **Sil** düğmesine basın. Önce iptal edin, sonra onaylayın. Kaydın silindiğini ve seçimin temizlendiğini gösterin.

Demoda Ctrl+N yeni kaynak açar ve satıra çift tıklamak düzenlemeyi başlatır. Formda Ctrl+S kaydeder, Esc vazgeçer. Yazarların sırası korunur. Makale ve kitap aynı veri modelini kullandığı için iki türde de yayın alanlarını düzenleyebilirsiniz.

## Kodun işleyişi

| Dosya | Görev |
|---|---|
| `database.py` ve `schema.sql` | Ekip altyapısından gelen bağlantı ve şema. Yabancı anahtarları açar, başarılı işlemi kaydeder ve hatada geri alır. |
| `repository.py` | Parametreli SQL ile ekleme, getirme, listeleme, güncelleme ve silme. Yazarlar JSON olarak saklanır. |
| `validator.py` | Giriş nesnesinin temizlenmiş bir kopyasını üretir. Başlık, tür, yıl, yazarlar ve DOI biçimini denetler. |
| `service.py` | Doğrulamayı ve kayıt işlemlerini birleştirir. Ana uygulamada Kişi 3’ün PDF temizliğini de çağırır. |
| `form.py`, `detail_frame.py`, `ui.py` | Form verisini modele çevirir, seçimi gösterir, hataları bildirir ve ortak controller üzerinden listeyi yeniler. |
| `../../demos/demo_references.py` | Örnek kayıtları ayrı bir geçici SQLite dosyasına ekler. |
| `../../tests/test_references.py` | Arayüz gerektirmeyen 16 test. |

### Hocanın sorabileceği sorular

**SQL sorgusundaki soru işaretleri ne yapıyor?** Başlık ve diğer değerleri SQL komutundan ayrı olarak SQLite'a iletiyor. Örneğin O'Reilly içindeki kesme işareti sorguyu bozmaz.

**Neden boş DOI için NULL kullanıyoruz?** UNIQUE kısıtı aynı DOI’nin yeniden eklenmesini önler. SQLite birden fazla NULL değerine izin verir. DOI bağlantısının öneki ve harf büyüklüğü ortak `normalize_doi` işleviyle düzenlenir. Biçim denetimi DOI’nin Crossref’te gerçekten kayıtlı olduğunu kanıtlamaz.

**Kaynak silinirken PDF nasıl korunuyor?** Kişi 3’ün servisi önce saklanan yolları okur. Kaynak silinince SQLite notları ve ilişki satırlarını temizler. Veritabanı işlemi tamamlandıktan sonra yönetilen PDF kopyaları kaldırılır. İşlem geri alınırsa kopyalar yerinde kalır. Kopya silinemezse kullanıcı uyarılır ve sorun günlüğe yazılır. Orijinal dosya korunur.

**Ortak uygulamaya nasıl bağlanıyor?** `main.py` aynı DatabaseManager ile ReferenceService ve AttachmentService oluşturur. Diğer modüller `controller.references` kullanır. Ekleme ve düzenleme sonunda `on_reference_changed()` görünümleri yeniler. `on_reference_selected(id)` seçimi diğer panellere iletir. Ortak model ve tablo yapısı korunmuştur.

## Testler ve ekip entegrasyonu

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_references -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Testler kendi geçici klasörlerinde çalışır. T01–T08 senaryolarına ek olarak kalıcılık, geçersiz kimlik, başarısız düzenleme, silme sırasında geri alma ve PDF yolu güvenliği kontrol edilir.

Bu çalışma `main` dalındaki `336b6dd` sürümünü temel alır. Ana pencere geçici kaynak listesini kullanır. Kişi 2’nin gerçek LibraryFrame sınıfı geldiğinde aynı alana onun liste ve yan paneli yerleşir. Kişi 5’in çevrimiçi DOI sorgusu ayrı bir görevdir. Ortak uygulama bağlantısını ekiple incelerken `main.py`, `app/application.py` ve `app/demo_list.py` dosyalarını birlikte değerlendirin.
