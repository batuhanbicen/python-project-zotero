# GitHub kurulumu

Bu ZIP yerel başlangıç kodudur; GitHub üzerinde repo veya kullanıcı yetkisi oluşturulmamıştır. Bir üye repo sahibi olsun, diğer dördünü collaborator olarak eklesin.

## 1. Repo sahibi (tek sefer)

GitHub -> New repository -> `mini-zotero`. Private seçmek ekip içi kullanım için uygundur. README, .gitignore ve license seçeneklerini şimdilik boş bırakın (pakette README ve .gitignore var). Create repository. ZIP'i çıkarın; PowerShell'de `main.py` olan klasöre girin. `KULLANICI_ADI` yerine GitHub kullanıcı adını yazın.

```powershell
git init -b main
git add .
git commit -m "chore: initialize mini zotero foundation"
git remote add origin https://github.com/KULLANICI_ADI/mini-zotero.git
git push -u origin main
git tag v0.1.0-foundation
git push origin v0.1.0-foundation
git switch -c develop
git push -u origin develop
```

Git kullanıcı adı/e-posta ayarlanmamışsa `git config user.name "Ad Soyad"` ve `git config user.email "GitHub e-posta adresin"` komutlarını bu repo içinde çalıştırın. GitHub Settings -> Collaborators (veya Manage access) üzerinden dört kullanıcıyı ekleyin; davetleri kabul etsinler. Parola veya token paylaşmayın.

## 2. Her ekip üyesi

Repo sahibinden gerçek repo bağlantısını alın ve terminalde kendi bilgisayarınızda klonlayın. Örnek Kişi 3:

```powershell
git clone https://github.com/KULLANICI_ADI/mini-zotero.git
cd mini-zotero
git switch develop
git pull --ff-only origin develop
git switch -c feature/attachments
git push -u origin feature/attachments
```

Her üye kendi branch adını kullanır: `feature/references`, `feature/library`, `feature/attachments`, `feature/citations`, `feature/integration`. Branch zaten uzakta oluşturulduysa `git switch --track origin/feature/attachments` gibi kendi branch'inizi açın.

README'deki kurulum komutlarını çalıştırın. Yalnızca kendi modülünde, test dosyasında ve demo dosyasında değişiklik yapın; ortak dosyalar için ekip onayı alın.

## 3. Günlük çalışma

```powershell
git status
git add modules/attachments tests/test_attachments.py demos/demo_attachments.py
git commit -m "feat: implement PDF attachment validation"
git push
```

Yukarıdaki `git add` örneğindeki yolları kendi oluşturduğunuz dosyalara göre değiştirin. PR açmadan önce `python -m unittest discover -s tests -v` çalıştırın (sanal ortam aktif olmalı). GitHub Pull requests -> New pull request, base: develop, compare: kendi feature branch. Diğer bir ekip üyesi inceleyip onaylasın. Foundation workflow PR testlerini çalıştırır; Actions sekmesinden kontrol edin.

Güncel develop değişikliklerini kendi branch'inize almak için (önce yerel değişikliklerinizi commit edin):

```powershell
git fetch origin
git merge origin/develop
git push
```

Çakışma varsa ilgili modül sahibiyle birlikte çözün; force push yapmayın. PR merge sonrası branch silinmişse sonraki iş için güncel develop'dan yeni branch oluşturun. Finalde develop -> main PR açın. GitHub planınız destekliyorsa main/develop için PR ve başarılı test şartı koyun; desteklemiyorsa ekip kuralı olarak uygulayın.

## 4. GitHub'a yüklenmemesi gerekenler

`.venv/`, kişisel SQLite DB, PDF dosyaları, loglar, tokenlar. `.gitignore` bunları büyük ölçüde dışarıda bırakır; `git status` ile kontrol edin.
