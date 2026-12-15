# Mini Zotero — yazılım tasarımı (Foundation)

## Amaç ve kapsam

Tek kullanıcılı, yerel, Windows öncelikli Python 3.12 masaüstü akademik kaynak yöneticisi. Zorunlu: makale/kitap CRUD, SQLite, koleksiyon, arama, favori, PDF ilişkilendirme/açma, not, temel APA/MLA/IEEE, DOI Crossref sorgusu, CSV ve JSON export. Opsiyonel: etiket, CSV/JSON import, BibTeX, gelişmiş filtre. Kapsam dışı: Word eklentisi, OCR, PDF anotasyonu, bulut, çoklu kullanıcı.

## Katmanlar

```
CustomTkinter UI / AppController / AppState
                  |
        Modül Service sınıfları
          |               |
 Repository (SQLite)   Crossref / dosya işlemleri / citation
          |
 DatabaseManager -> SQLite
```

UI doğrudan SQL çalıştırmaz. İş mantığı GUI olmadan test edilir. Modüller birbirlerinin arayüzünü import etmez. `core` herhangi bir feature modülüne bağımlı değildir. `app/application.py` UI composition root, `main.py` servis composition root olarak kullanılacaktır. Fake repository yalnızca geliştirme için kullanılır. Gerçek uygulama SQLite servislerine bağlanmadan teslim edilmemelidir.

## Veri modeli

```
refs 1 --- N notes
refs 1 --- N attachments
refs 1 --- N reference_collections N --- 1 collections
```

`refs` kolonları: id, title, authors, year, source_type, doi, journal, publisher, volume, issue, pages, url, abstract, is_favorite, created_at, updated_at. İlişkili tabloların SQL şemaları ilgili modülde mevcuttur. Koleksiyon ilişkisi bileşik PK kullanır. Kaynak silinince ilişkili satırlar CASCADE; fiziksel PDF temizliği servis sorumluluğudur. Favori bir kaynak alanıdır.

## Kritik akışlar

- Manuel ekleme: Form -> ReferenceService -> Validator -> Repository -> SQLite -> Controller refresh.
- DOI ekleme: DOI normalize -> Crossref GET (timeout) -> JSON parse -> Reference -> kullanıcı onayı -> ReferenceService -> SQLite -> refresh.
- PDF: seç -> doğrula -> benzersiz kopya -> metadata kaydı -> refresh; kayıt hatasında kopya temizliği.
- Kaynakça: seçili Reference -> seçilen formatter -> str -> ön izleme/kopyalama/TXT.
- Arama: Reference listesi -> casefold ile başlık ve yazar araması -> tablo güncelleme.

## NFR ve test

Yerel işlemler offline çalışır. Parametreli SQL, anlamlı exception, güvenli dosya yolu, kalıcı veri, arayüzün API sırasında donmaması. 1000 örnek kaynakta aramanın 1 saniyeden kısa olması hedeflenir, ölçülmüş sonuç değildir. Her modül en az 8 feature testi ve bağımsız demo sunar. Ayrıca finalde DOI kayıt, koleksiyon, PDF, not, kaynakça, export, yeniden açma ve silme tutarlılığı için 8 entegrasyon senaryosu doğrulanır.

## Entegrasyon

Kişi 1/2 gerçek repository ve ana kaynak listesi; Kişi 1/3 PDF silme tutarlılığı; Kişi 2/3/4 seçim callback'leri; Kişi 1/5 DOI kaydetme; Kişi 2/5 export. Her modül kendi servis ve UI'sini tamamlar. Gün 7 ilk ortak MVP, gün 10 feature freeze, gün 11-12 test, gün 13-14 doküman ve sunum.

## Bu paket ne içeriyor?

Çalışan headless veritabanı başlangıcı, SQL şeması, veri modelleri, sözleşmeler, fake repository, örnek veriler, controller, logging, CustomTkinter arayüz iskeleti ve bağımsız demo girişleri. Feature servisleri ve gerçek CRUD kodu henüz yazılmamıştır; bunlar 5 kişinin görevleridir. GUI, bağımlılık kurulduktan sonra yerel ortamda doğrulanmalıdır.
