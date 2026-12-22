# Kişi 4 · Kaynakça oluşturma

Proje kökünde, bağımlılıkların kurulu olduğu Python 3.12 ortamında çalıştırın.

```powershell
.\.venv\Scripts\python.exe -m demos.demo_citations
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_citations.py -v
```

## Sunumda denenecek akış

1. **Single Citation** sekmesinde Deniz Kaya'nın kitabını seçin. APA, MLA ve IEEE arasında geçiş yapın. Tek kaynağın IEEE çıktısı numarasızdır.
2. **Add to List** düğmesine basın. Ardından *Computer Network Security* makalesini seçin. Tek kaynak ön izlemesinde Brown ve Lee'nin makalesi, **Bibliography** sekmesinde yalnızca Kaya'nın kitabı görünür.
3. **Single Citation** sekmesine dönüp makaleyi de ekleyin. **Bibliography** sekmesinde IEEE sırası Kaya [1], Brown [2] olur. APA ve MLA'da Brown önce gelir. IEEE'ye dönünce ilk sıra korunur.
4. **Copy** ile etkin sekmedeki sonucu bir metin düzenleyiciye yapıştırın. **Export TXT** ile aynı metni UTF-8 olarak kaydedin.
5. **Single Citation** sekmesindeki **Remove from List** seçili kaynağı listeden çıkarır. **Bibliography** sekmesindeki **Clear List** kaynakçayı boşaltır. İki işlem de kütüphanedeki kayıtları korur. Boş listede kopyalama ve dışa aktarma devre dışıdır.
6. Listeye bir kaynak ekleyip dosya adını `bibliography.pdf` olarak girin. Uygulama yalnızca .txt uzantısını kabul eder. Diskte yazma hatası olursa arayüz bir hata mesajı gösterir ve uygulamanın günlük sistemi hatayı kaydeder.

## Test kapsamı

- T25–T30 her stil için bir kitap ve bir makale çıktısını tam metinle karşılaştırır. T31 eksik alanları, T32 UTF-8 dosya kaydını denetler.
- Ek testler Türkçe başlıkları, çok yazarlı yayınları, sıralamayı, DOI ve URL seçimini, geçersiz girişleri ve dosya hatalarını kapsar.
- IT05 ortak AppController ve FakeReferenceRepository ile seçim, kaynakça üretimi, düzenleme ve silme akışını sınar. Gerçek veritabanıyla uçtan uca deneme için ekibin ana uygulamayı kalıcı kaynak servisine bağlaması gerekir.

## Sözlü anlatım ve kodun işleyişi

- CIT-01–07. Ortak `core.contracts.CitationFormatter` soyut sınıfı her biçimlendiricinin `format(reference)` yazmasını zorunlu kılar. `base.py` içindeki PlainFormatter ortak doğrulamayı ve bağlantı eklemeyi paylaşır. APAFormatter, MLAFormatter ve IEEEFormatter bu sınıftan kalıtım alıp format metodunu kendi kurallarıyla uygular.
- CIT-08–09. CitationService, seçilen biçime göre sözlükten bir nesne alır. Bu, Strategy tasarım desenidir. Aynı `format` çağrısının seçilen nesneye göre farklı sonuç vermesi çok biçimliliktir. BibliographyManager, APA ve MLA için ilk yazarın soyadı, adı, yıl ve başlığı kullanarak yeni bir sıralı liste oluşturur. IEEE için ekleme sırasını 1'den başlayarak numaralandırır.
- CIT-10–12. CitationFrame seçim olaylarını AppController üzerinden dinler. Listeye eklenen kayıtların kimliklerini tutar. Düzenlenmiş kayıtları tekrar okur ve silinenleri çıkarır. Ön izleme ile pano ve CitationExporter aynı metni kullanır. Ortak uygulama ve bağımsız demo sınıfı `ui.py` üzerinden yükler.
- CIT-13–14. Geçersiz biçim, boş başlık, desteklenmeyen tür ve boş liste ValidationError üretir. Kayıt ve pano hataları arayüzde gösterilir. `tests/test_citations.py` dosyasındaki T25–T32 testleri plandaki kabul senaryolarını kapsar.

## Desteklenen düz metin çıktıları

SDD sayfa 22'deki kitap örneği ve testlerdeki makale için beklenen çıktılar aşağıdadır.

| Biçim | Kitap | Makale |
| --- | --- | --- |
| APA | Smith, J. (2024). Introduction to artificial intelligence. Example Press. | Brown, J. (2023). Network security. Science, 12(2), 10-20. |
| MLA | Smith, John. Introduction to Artificial Intelligence. Example Press, 2024. | Brown, Jane. “Network Security.” Science, vol. 12, no. 2, 2023, pp. 10-20. |
| IEEE | J. Smith, Introduction to Artificial Intelligence. Example Press, 2024. | J. Brown, “Network Security,” Science, vol. 12, no. 2, pp. 10-20, 2023. |

Kapsam kitap ve dergi makalesiyle sınırlıdır. Tam CSL, italik ve dile özgü alfabetik sıralama uygulanmaz. Yazar adında son sözcük soyadı kabul edilir. Birleşik soyadları için “Soyadı, Ad” girin. Kurum adları ve özel adların büyük harfleri otomatik ayırt edilemez. APA başlığında tamamı büyük harfli kısaltmalar korunur. Yazar yoksa başlık öne gelir. Eksik yıl APA'da n.d. olur, diğer biçimlerde atlanır. Boş alanlar atlanır. DOI varsa bağlantısı, yoksa varsa URL eklenir.
