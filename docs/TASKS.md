# 5 kişi — 14 günlük geliştirme planı

Ortak altyapı bu pakette hazırlanmıştır. Gün 1-2 artık kurulum, kodu anlama, ortak sözleşmeleri gözden geçirme ve demo çalıştırma içindir. Her üye kendi branch, modül arayüzü, iş mantığı ve en az 8 **özellik testi** ile sorumludur (mevcut foundation testleri bu hedefe dahil değildir).

| Kişi | Modül | Dosya sahipliği |
|---|---|---|
| 1 | Reference & DB | modules/references/, tests/test_references.py, demos/demo_references.py |
| 2 | Library | modules/library/, tests/test_library.py, demos/demo_library.py |
| 3 | PDF & Notes | modules/attachments/, tests/test_attachments.py, demos/demo_attachments.py |
| 4 | Citations | modules/citations/, tests/test_citations.py, demos/demo_citations.py |
| 5 | DOI & export | modules/integration/, tests/test_integration.py, demos/demo_integration.py |

## Günlük plan

| Gün | Kişi 1 | Kişi 2 | Kişi 3 | Kişi 4 | Kişi 5 |
|---|---|---|---|---|---|
| 1 | Repo + şema incele | UI + controller incele | Dosya yolları incele | Modeller/fake incele | Ortam + API fixture incele |
| 2 | DB testleri çalıştır | Demo ve seçim akışı | Geçici DB ve dosya | Citation sözleşmesi | Örnek JSON parse planı |
| 3 | Repository add/get | Listeleme | PDF doğrulama | Formatter ABC | DOI doğrulama |
| 4 | get_all/update/delete | Arama | Dosya kopyalama | APA makale/kitap | Crossref HTTP |
| 5 | Validator + service | Koleksiyon repository | Attachment repository | MLA makale/kitap | Metadata parser |
| 6 | Kaynak formu + testler | Koleksiyon ilişkileri | PDF aç/kaldır | IEEE makale/kitap | API hata yönetimi |
| 7 | Gerçek DB entegrasyonu | Liste ve sidebar | PDF paneli | Kaynakça seçimi | DOI ön izleme/kayıt |
| 8 | Edit/detail | Favoriler | Not repository | Citation UI | CSV export |
| 9 | Silme koordinasyonu | Sıralama/filtre | Not CRUD/UI | Kopyalama/TXT | JSON export |
| 10 | Hata yönetimi | Callback uyumu | Dosya temizleme | Çoklu kaynakça | Worker thread |
| 11 | 8+ feature test | 8+ feature test | 8+ feature test | 8+ feature test | 8+ feature test |
| 12 | Entegrasyon düzeltmeleri | Entegrasyon düzeltmeleri | Entegrasyon düzeltmeleri | Entegrasyon düzeltmeleri | Entegrasyon düzeltmeleri |
| 13 | Modül açıklama + sözlü | Modül açıklama + sözlü | Modül açıklama + sözlü | Modül açıklama + sözlü | Modül açıklama + sözlü |
| 14 | Final demo ve teslim | Final demo ve teslim | Final demo ve teslim | Final demo ve teslim | Final demo ve teslim |

## Kişi 1 — Reference & Database

- REF-01: `repository.py`: ReferenceRepository, SQL CRUD ve model dönüşümleri.
- REF-02: `validator.py`: title, source_type, year, DOI normalize ve doğrulama.
- REF-03: `service.py`: ReferenceService; duplicate ve missing hata sınıfları.
- REF-04: `ui.py`: ekle, düzenle, detay, sil onayı. `on_reference_changed` çağır.
- REF-05: Kişi 2 ile `main.py` içinde fake -> gerçek ReferenceService geçişi; Kişi 3 ile fiziksel dosya temizleme.
- REF-06: 8+ test: CRUD, boş başlık, yanlış yıl, tekrar DOI, boş DOI, injection metni, kalıcılık.

## Kişi 2 — Library

- LIB-01: `search.py` ve `sorting.py`: başlık/yazar, casefold, yıl ve sıralama.
- LIB-02: `repository.py` ve `service.py`: koleksiyon CRUD, ilişkiler ve favori.
- LIB-03: `ui.py`: koleksiyon sidebar, arama, filtre ve gerçek ReferenceListFrame.
- LIB-04: `app/application.py` içinde demo listeyi gerçek listeyle değiştir; Kişi 1 ile persistence bağla.
- LIB-05: 8+ test: arama, boş sonuç, casefold, koleksiyon ilişkileri, silme, favori, sıralama.
- Opsiyonel: etiketler.

## Kişi 3 — PDF & Notes

- ATT-01: `validator.py` ve `pdf_manager.py`: dosya varlığı, .pdf ve `%PDF-` başlığı, UUID ile güvenli kopyalama ve açma.
- ATT-02: `repository.py` ve `service.py`: attachment kayıtları ve rollback sonrası temizlik.
- ATT-03: `notes.py`: not CRUD, boş içerik kontrolü.
- ATT-04: `ui.py`: seçili kaynağa PDF/not ekle, aç, düzenle, kaldır.
- ATT-05: Kişi 1 ile kaynak silme sonrası fiziksel kopyaları güvenle temizle.
- ATT-06: 8+ test: dosya yok, geçersiz PDF, isim çakışması, kopya, kaldırma, not CRUD ve hata temizliği.

## Kişi 4 — Citation

- CIT-01: `apa.py`, `mla.py`, `ieee.py`: ortak CitationFormatter ABC üzerinden makale/kitap çıktıları.
- CIT-02: `service.py`: format seçimi, çoklu kaynakça, eksik alanlar.
- CIT-03: `exporter.py`: TXT çıktı; `ui.py`: ön izleme ve kopyalama.
- CIT-04: 8+ test: üç format x iki tür, eksik alan, TXT, sıralama/numaralandırma.
- Desteklenen format alt kümesini örneklerle belgeleyin. Tam CSL motoru geliştirilmesi gerekmiyor.

## Kişi 5 — DOI & Data Integration

- INT-01: `doi_validator.py`: shared normalize helper ile biçim doğrulama.
- INT-02: `crossref_client.py`: requests, timeout, HTTP hataları.
- INT-03: `metadata_parser.py`: JSON -> Reference, eksik alanların yönetimi.
- INT-04: `service.py` ve `ui.py`: sorgu, onay, gerçek ReferenceService ile kayıt, GUI thread güvenliği.
- INT-05: `exporter.py`: CSV/JSON, UTF-8, yazar listeleri. Import sadece zaman kalırsa.
- INT-06: 8+ test: DOI, JSON, 404, 429, timeout, eksik alanlar, CSV, JSON; mock HTTP.

## Teslim ve kontrol

Gün 7: manuel kayıt/listeleme + DOI + PDF + citation temel akışları birleşik olmalı. Gün 10: zorunlu özellikler tamam. Gün 12: 40+ feature birim testi ve 8 entegrasyon senaryosu (DOI, koleksiyon, PDF, not, citation, export, yeniden açma, silme). Gün 13: herkes kendi kodunu ve genel mimariyi diğer üyelere anlatır. Gün 14: final demo ve main merge. İş yükü tahminidir; Kişi 1 ve 2 entegrasyon yükü artarsa ekip diğer işlerini paylaşmalıdır.
