# Foundation doğrulama raporu

- Çalıştırılan Python: 3.13.5
- 25 altyapı testi başarılı.
- `compileall` başarılı.
- `python main.py --init-db` başarılı.
- CustomTkinter ortamda mevcut değildi ve kurulamadı; GUI ve bağımsız GUI demoları çalıştırılarak doğrulanamadı.
- Python 3.12 hedef sürümdür; bu ortamda yalnızca yukarıdaki sürümle test yapıldı.
- GitHub Actions dosyası hazır, ancak GitHub üzerinde henüz çalıştırılmadı.
- Beş modülün final özellikleri bu paketin kapsamı dışındadır.

```text
test_deleted_selection_cleared (test_foundation.ControllerTests.test_deleted_selection_cleared) ... ok
test_selection_propagation (test_foundation.ControllerTests.test_selection_propagation) ... ok
test_unknown_selection_cleared (test_foundation.ControllerTests.test_unknown_selection_cleared) ... ok
test_unsubscribe (test_foundation.ControllerTests.test_unsubscribe) ... ok
test_cascades (test_foundation.DatabaseTests.test_cascades) ... ok
test_commit_and_rollback (test_foundation.DatabaseTests.test_commit_and_rollback) ... ok
test_delete_collection_keeps_reference (test_foundation.DatabaseTests.test_delete_collection_keeps_reference) ... ok
test_directories (test_foundation.DatabaseTests.test_directories) ... ok
test_doi_uniqueness_and_null (test_foundation.DatabaseTests.test_doi_uniqueness_and_null) ... ok
test_foreign_keys_enabled (test_foundation.DatabaseTests.test_foreign_keys_enabled) ... ok
test_integrity_error_rolls_back (test_foundation.DatabaseTests.test_integrity_error_rolls_back) ... ok
test_parameterized_insert (test_foundation.DatabaseTests.test_parameterized_insert) ... ok
test_schema_idempotent (test_foundation.DatabaseTests.test_schema_idempotent) ... ok
test_copy_isolation (test_foundation.FakeTests.test_copy_isolation) ... ok
test_create_and_read (test_foundation.FakeTests.test_create_and_read) ... ok
test_delete (test_foundation.FakeTests.test_delete) ... ok
test_duplicate_doi (test_foundation.FakeTests.test_duplicate_doi) ... ok
test_missing_returns_none (test_foundation.FakeTests.test_missing_returns_none) ... ok
test_missing_update_and_delete (test_foundation.FakeTests.test_missing_update_and_delete) ... ok
test_multiple_missing_dois (test_foundation.FakeTests.test_multiple_missing_dois) ... ok
test_update (test_foundation.FakeTests.test_update) ... ok
test_update_duplicate_doi (test_foundation.FakeTests.test_update_duplicate_doi) ... ok
test_authors_not_shared (test_foundation.ModelTests.test_authors_not_shared) ... ok
test_doi_normalization (test_foundation.ModelTests.test_doi_normalization) ... ok
test_sample_data (test_foundation.ModelTests.test_sample_data) ... ok

----------------------------------------------------------------------
Ran 25 tests in 0.059s

OK
```
