# Ortak sözleşmeler

Kaynak kodundaki `core/models.py`, `core/contracts.py`, `core/exceptions.py` ve bu belge birlikte okunmalıdır.

## Referanslar

`Reference.title` zorunlu metin; `authors` sıralı tam adlar listesi; `year` pozitif tam sayı veya `None`; `source_type` yalnızca `article` veya `book`. DOI yoksa `None`; DOI varsa `core.doi.normalize_doi` ile normalize edin. `id=None` yeni kaydı ifade eder. Makale/kitap için aynı veri sınıfı kullanılır; gereksiz miras sınıfları zorunlu değildir.

| Metot | Sonuç / hata |
|---|---|
| `add(reference)` | Yeni int ID; giriş nesnesi değişmez. Geçersiz veri ValidationError; aynı DOI DuplicateReferenceError. |
| `get(id)` | Reference veya None |
| `get_all()` | Reference listesi, boşsa [] |
| `update(reference)` | None; ID yoksa ReferenceNotFoundError |
| `delete(id)` | None; yoksa ReferenceNotFoundError |

Fake repository yalnızca temel CRUD ve DOI benzersizliğini simüle eder; tüm iş kurallarının doğrulaması gerçek ReferenceService'e aittir. Diğer modüller `controller.references` üzerinden **servis** ile çalışır; demo bu sözleşmeyi geçici olarak fake repository ile sağlar. Finalde servis SQL repository ve validator kullanır. `DatabaseManager.connection()` hatalarda DatabaseError üretir; gerçek repository benzersiz DOI ihlalini DuplicateReferenceError'a çevirmelidir. `updated_at` güncellemesini repository yapmalıdır.

## Veritabanı sözleşmesi

`refs` tablosu ana tablodur; `references` SQL anahtar sözcüğü olduğu için kullanılmaz. Yazarlar `json.dumps(authors, ensure_ascii=False)` ile TEXT, bool değer 0/1, tarih alanları SQLite CURRENT_TIMESTAMP, boş DOI NULL. Sorgular `?` parametreleri kullanmalı. Her işlem `with db.connection() as conn:` ile açılır; başarıda commit, hatada rollback ve bağlantı kapanır. Bir transaction gerektiren işler tek bağlantı içinde yapılır. `:memory:` desteklenmez (bağlantılar ayrı açıldığı için); testte `TemporaryDirectory` altında dosya kullanın.

Schema dosyaları sırası: references, library, attachments. `initialize()` tekrar çalıştırılabilir ancak mevcut şemayı migrate etmez; şema değiştirilirse ekip migration planı hazırlamalı veya yalnızca silinebilir geliştirme veritabanını yeniden oluşturmalıdır. Mevcut kullanıcı verisini silmeyin.

## Modüller

`core/contracts.py` içinde servis metotları ve dönüş tipleri tanımlıdır. Library: `search` başlık/yazar; `sort_references` alanı `title` veya `year`; boş yıl en sonda. Koleksiyonda kaynak kopyalanmaz, yalnızca ilişki eklenir. Favorite, `Reference.is_favorite` alanına yazılır. İlişki eklemek tekrarlanırsa tek kayıt kalmalıdır. Koleksiyon silme kaynakları korur.

Attachment: PDF'nin yönetilen kopyası `data/attachments/<reference_id>/<uuid>.pdf` altında olmalıdır. `stored_path` attachment köküne göre göreceli yol. Orijinal dosyayı asla silmeyin. Yolun kök altında kaldığını `resolve()` ile kontrol edin. Kopyalama başarısızsa kayıt yapılmaz; kayıt başarısızsa kopya kaldırılır. SQLite cascade sadece satırları siler; Kişi 1 ve 3 kaynak silme işleminden önce dosya yollarını alıp silme/temizleme akışını birlikte geliştirmelidir. Fiziksel dosya silme hatası loglanmalı; kullanıcıya bildirilmeli, uygulama dışında dosya silinmemelidir.

Citation: style `apa`, `mla`, `ieee`; diğer değerlerde ValidationError. Çıktı str; kitap ve dergi makalesi için belgelenmiş basit format desteği. Tam ad listesinden isim ayrıştırmanın sınırlamaları dokümante edilir. Çoklu IEEE girdileri seçim sırasına göre numaralandırılır.

Integration: `fetch_metadata` yalnızca Reference döndürür, kaydetmez. Kullanıcı ön izlemede onay verince `controller.references.add()` çağrılır. Sorgu süresi sınırlandırılır, HTTP ve parse hataları APIError olur. Worker thread ağ çağrısı yapabilir; GUI ve SQLite servis kaydı ana thread'de. CSV/JSON export ve opsiyonel import UTF-8, yazar listesi JSON; aktarımda yerel ID tekrar kullanılmaz ve kayıt ReferenceService üzerinden yapılır.

## Arayüz sözleşmesi

Her `ui.py` içindeki Frame sınıfı `__init__(parent, controller)` imzasını korur. `controller.references` ortak servistir. Seçili nesne `controller.selected_reference()` ile alınır. Seçim değişimi: `controller.on_reference_selected(id_or_none)`. Kaynak ekleme/güncelleme/silme: `controller.on_reference_changed()`. Koleksiyon/filtre görünümü değiştiğinde `controller.on_library_changed()`. Her frame `controller.subscribe(self.refresh)` ile dinler, dönen unsubscribe fonksiyonunu `destroy()` sırasında çağırır. Controller ve GUI ana thread'de çağrılır; callback'ler başka callback'i gereksiz yere tetiklememelidir.

Kişi 2, final kaynak listesi sınıfını geliştirir; `app/application.py` içindeki DemoReferenceList yerine bunu ekler. Kişi 1, gerçek ReferenceService'i `main.py` composition root'unda eklemek için Kişi 2 ile birlikte PR açar. Kişi 3, 4 ve 5 kendi servislerini bağımsız test eder ve kendi frame'ine bağlar. Uygulamanın son halindeki nesne oluşturma işlemleri ana uygulama katmanında yapılır; gerekli bağımlılıklar constructor ile aktarılır.
