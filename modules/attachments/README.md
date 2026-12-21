# PDF ve Not Yönetimi | Kişi 3

Branch: `feature/attachments`. Bu modül, seçili kaynağa PDF ekler, PDF'i açar ve kaldırır; ayrıca kaynağa not ekler, notu düzenler ve siler.

## Çalıştırma

```powershell
.\.venv\Scripts\python.exe -m demos.demo_attachments          # arayüz demosu
.\.venv\Scripts\python.exe -m demos.demo_attachments --cli    # pencere açmadan baştan sona akış
.\.venv\Scripts\python.exe -m unittest tests.test_attachments -v
```

Demo geçici bir veritabanı ve klasör kullanır, kapanınca siler; `data/zotero.db` dosyasına dokunmaz. Verileri incelemek için `--data-dir demo_data` verin. Demo, örnek PDF'leri (aynı adlı iki `paper.pdf`, sahte `not_really_a.pdf`, `notes.txt`) kendisi oluşturur ve yolunu terminale yazar.

## Dosyalar

| Dosya | Sınıf | Görevi |
|---|---|---|
| `validator.py` | `FileValidator` | Dosya var mı, normal dosya mı, `.pdf` mi, boş mu, ilk 5 bayt `%PDF-` mi |
| `pdf_manager.py` | `PDFManager` | UUID adıyla kopyalama, güvenli yol çözme, açma, silme |
| `repository.py` | `AttachmentRepository` | `attachments` tablosu için parametreli SQL |
| `notes.py` | `NoteRepository`, `NoteService` | `notes` tablosu ve not kuralları |
| `service.py` | `AttachmentService` | `core.contracts.AttachmentServiceInterface` sözleşmesinin 8 metodu ve kaynak silme yardımcıları |
| `formatting.py` | — | Boyut (`1.5 KB`) ve not önizlemesi; GUI'siz test edilebilir |
| `ui.py` | `AttachmentFrame` | PDF paneli ve not paneli |
| `schema.sql` | — | Değişmedi |

Katmanlar: `ui.py` → `service.py` → (`validator.py`, `pdf_manager.py`, `repository.py`, `notes.py`) → SQLite ve disk. Arayüz SQL çalıştırmaz ve dosyaya doğrudan dokunmaz. Servis GUI import etmez.

## Akışlar ve kurallar

**PDF ekleme:** referans ID kontrolü → `FileValidator` → kaynak `refs` tablosunda var mı → `data/attachments/<reference_id>/<uuid>.pdf` olarak kopyala → DB kaydı. DB kaydı başarısız olursa kopya silinir. Orijinal dosya yalnızca okunur. DB'de göreceli yol (`3/9f1c...e2.pdf`) ve orijinal ad (`paper.pdf`) tutulur.

**PDF kaldırma:** önce DB satırı, sonra yönetilen kopya silinir. Kopya zaten yoksa hata verilmez, log'a uyarı yazılır. Kopya silinemezse (örneğin Windows'ta PDF açıkken) bağlantı kaldırılır ve kullanıcıya "kopya silinemedi" mesajı gösterilir.

**PDF açma:** Windows'ta `os.startfile`, macOS'ta `open`, Linux'ta `xdg-open`. Testlerde gerçek program yerine `opener` fonksiyonu verilir.

**Yol güvenliği:** Her yol `resolve()` edilir ve `data/attachments` kökünün içinde değilse reddedilir. Böylece DB'de `../` içeren bir kayıt olsa bile uygulama klasörü dışındaki dosya açılmaz ve silinmez.

**Notlar:** baştaki ve sondaki boşluklar temizlenir. Boş not ve 50.000 karakterden uzun not `ValidationError` verir. Güncellemede yalnızca içerik ve `updated_at` değişir. Olmayan not için `AttachmentError` kullanılır (core'da ayrı bir "not bulunamadı" hatası olmadığı için).

**Hatalar:** geçersiz dosya için `AttachmentError`, geçersiz ID veya not içeriği için `ValidationError`, olmayan kaynak için `ReferenceNotFoundError`. Arayüz bunları kırmızı durum satırında ve bir uyarı kutusunda gösterir. Beklenmeyen hatalar `data/logs/app.log` dosyasına yazılır.

## Entegrasyon notları

1. **Servisin frame'e verilmesi:** `AttachmentFrame(parent, controller, service=None)`. Servis verilmezse önce `controller.attachments`, o da yoksa `data/zotero.db` üzerinde varsayılan servis kullanılır. Ortak dosyalarda değişiklik gerekmez.
2. **Sahte kaynaklarla FK:** Ana uygulama şu an kaynakları RAM'deki sahte repository'den alıyor; `data/zotero.db` içindeki `refs` tablosu boş. Bu yüzden ana pencerede PDF veya not eklemek "Reference #1 does not exist in the database" hatası verir. Kişi 1 gerçek `ReferenceService`'i `main.py`'ye bağladığında kendiliğinden düzelir. O zamana kadar bağımsız demoyu kullanın.
3. **Kaynak silme (Kişi 1 ile):** SQLite CASCADE yalnızca satırları siler, PDF kopyaları diskte kalır. Kişi 1 kaynağı silerken şunu çağırmalı:

   ```python
   failed = attachment_service.delete_reference_with_files(reference_id, reference_service.delete)
   if failed:
       # kaynak silindi ama bazı PDF kopyaları silinemedi; kullanıcıya uyarı göster
       ...
   ```

   Bu metot önce dosya yollarını alır, sonra kaynağı siler, en son kopyaları siler. Kaynak silme hata verirse hiçbir dosyaya dokunmaz.
4. **İsteğe bağlı (composition root):** Tek bir servis nesnesi paylaşılmak istenirse `main.py` içinde `controller.attachments = AttachmentService(DatabaseManager())` satırı eklenebilir.

## Testler

`tests/test_attachments.py` içinde 30 test var. Hepsi geçici klasör ve geçici veritabanı kullanır, GUI açmaz.

| SDD | Test |
|---|---|
| T17 Geçerli PDF ekleme | `test_attach_copies_file_into_reference_folder` |
| T18 Geçersiz uzantı | `test_wrong_extension_rejected` |
| T19 Dosya bulunamaması | `test_missing_file_rejected` |
| T20 Aynı isimli iki PDF | `test_same_file_names_do_not_collide` |
| T21 PDF kaldırma | `test_remove_deletes_record_and_managed_copy` |
| T22 Not ekleme | `test_add_note` |
| T23 Not düzenleme | `test_update_note` |
| T24 Not silme | `test_delete_note` |

Ek testler şunları kapsar: sahte PDF başlığı; boş dosya ve klasör; orijinal dosyanın değişmemesi (SHA-256 ve değişiklik zamanı); DB hatasında kopyanın silinmesi; yarım kalan kopyalamanın temizlenmesi; geçersiz veya olmayan kaynak ID'si; kalıcılık; açma ve açma hataları; kopyası zaten silinmiş eki kaldırma; `../` yollarının reddi; geçersiz not içeriği; SQL özel karakterleri; notların sırası; kaynak silinince dosya temizliği ve silme başarısız olursa dosyaların korunması; sözleşme uyumu; biçimlendirme yardımcıları.

Son çalıştırma: Python 3.12.3 ve 3.13 ile 55 test (30 modül + 25 altyapı) başarılı, `compileall` başarılı. Arayüz Linux sanal ekranda CustomTkinter 5.2.2 ile hem demo penceresinde hem ana pencerede adım adım çalıştırıldı. Windows'ta "Open" ile gerçek PDF okuyucunun açılması ayrıca elle denenmeli.

## Sözlü sunum için kısa cevaplar

- **Neden dosyayı kopyalıyoruz?** Kullanıcı orijinali taşırsa veya silerse bağlantı bozulmasın diye. Ayrıca orijinale hiç yazmıyoruz.
- **Neden UUID?** Aynı adlı iki PDF (`paper.pdf`) birbirinin üstüne yazılmasın diye. Orijinal ad DB'de ayrıca tutuluyor.
- **Neden önce kopya, sonra DB kaydı?** Kopyalama başarısızsa DB'ye bozuk kayıt girmez. DB başarısızsa kopyayı geri siliyoruz.
- **Neden kaldırırken önce DB, sonra dosya?** Dosya silinemezse geriye sadece diskte gereksiz bir dosya kalır; kullanıcı arayüzde bozuk bir bağlantı görmez.
- **`%PDF-` kontrolü yeterli mi?** Hayır. Kullanıcı hatalarını yakalayan temel bir kontrol; dosyanın güvenli veya sağlam olduğunu garanti etmez.
- **Testler gerçek klasörü nasıl kirletmiyor?** Servis, veritabanı ve klasör yolunu constructor'dan alıyor (dependency injection). Testler `TemporaryDirectory` veriyor.
