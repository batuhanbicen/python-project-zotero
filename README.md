# Mini Zotero — v0.1.0 Foundation

5 kişilik Python projesi için ortak başlangıç kodu. **Bu bir Zotero klonunun final sürümü değildir.** Gerçek CRUD, koleksiyonlar, PDF/not işlemleri, kaynakça biçimlendirme ve Crossref entegrasyonu ekip üyelerinin görevidir. Arayüzde görülen örnek kaynaklar RAM'de tutulur; SQLite şeması ayrıdır ve hazırdır.

## 1. Kurulum (Windows PowerShell)

Python 3.12 ve Git kurulu olmalıdır. ZIP'i çıkardıktan veya repoyu klonladıktan sonra terminali `main.py` dosyasının olduğu klasörde açın.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --init-db
.\.venv\Scripts\python.exe main.py
```

`py` komutu yoksa Python 3.12'nin `python` komutuyla erişilebilir olduğunu `python --version` ile doğrulayıp `python -m venv .venv` kullanın. Aktivasyon zorunlu değildir; yukarıdaki komutlar sanal ortamın Python'unu doğrudan çalıştırır.

Linux/macOS (Tk desteği kurulu olmalıdır):

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Ana pencerenin ortasındaki örnek kaynağa tıklayın: sağdaki ve soldaki yer tutucular aynı kaynak ID'sini gösterir. Bu ortak controller bağlantısının demosudur. Veriler uygulama kapanınca sıfırlanır; gerçek veritabanı bağlantısı sonraki sprintte yapılacaktır.

## 2. Bağımsız çalışma

PowerShell'de kendi modülünüzü açın (aktif sanal ortam kullanıyorsanız `python` yeterlidir):

```powershell
.\.venv\Scripts\python.exe -m demos.demo_references
.\.venv\Scripts\python.exe -m demos.demo_library
.\.venv\Scripts\python.exe -m demos.demo_attachments
.\.venv\Scripts\python.exe -m demos.demo_citations
.\.venv\Scripts\python.exe -m demos.demo_integration
```

Her demo sadece ilgili modülün arayüzünü ve ortak örnek veri listesini yükler. Arayüzü kendi `modules/<modül>/ui.py` dosyanızdan geliştirin. Aynı pencere ve controller imzasını koruyun. Gerçek iş mantığını GUI'den ayrı dosyalara yazın.

## 3. Modüller

| Kişi | Modül | Branch |
|---|---|---|
| 1 | `modules/references/` | `feature/references` |
| 2 | `modules/library/` | `feature/library` |
| 3 | `modules/attachments/` | `feature/attachments` |
| 4 | `modules/citations/` | `feature/citations` |
| 5 | `modules/integration/` | `feature/integration` |

- `core/`: ortak modeller, metot sözleşmeleri, exception, config ve sahte repository.
- `app/`: ana pencere, durum yönetimi, controller ve demo listesi.
- `modules/`: ekip üyelerinin geliştirme alanları.
- `demos/`: bağımsız modül çalıştırıcıları.
- `sample_data/`: kurmaca örnek kaynaklar ve Crossref cevap örneği; DOI'ler gerçek sorgu için değildir.
- `tests/`: altyapı testleri; herkes ayrı test dosyası ekleyecek.
- `data/`: yerel veritabanı, log ve PDF depolaması. Git dışında tutulur.

## 4. Testler

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Testler GUI açmaz ve gerçek API çağırmaz. Geçici SQLite dosyaları kullanır. GitHub Actions dosyası PR'larda testleri çalıştırmak için hazırdır. Final uygulamanın özellikleri henüz test edilmiş değildir; bu testler yalnızca altyapıya aittir.

## 5. Dokümanlar

- [GitHub kurulumu ve çalışma düzeni](docs/GITHUB_SETUP.md)
- [Beş kişilik 14 günlük görev planı](docs/TASKS.md)
- [Ortak veri ve iletişim sözleşmeleri](docs/API_CONTRACTS.md)
- [Yazılım mimarisi ve entegrasyon](docs/SOFTWARE_DESIGN.md)

Ortak dosyalarda değişiklik yapmadan önce ekip ile anlaşın. Demo veri kaynağının gerçek servise geçirilmesi ve kaynak silindiğinde fiziksel PDF temizliği entegrasyon sırasında ayrıca tamamlanmalıdır.
