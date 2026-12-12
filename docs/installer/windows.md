# Windows · NextSetup yerel sihirbazı

## Gereksinimler

- Windows PowerShell 5.1 veya PowerShell 7; yönetici ayrıcalığı gerekmez.
- Docker Desktop **Linux containers** modunda çalışmalı. Bu sürüm Linux/amd64 Docker motoru gerektirir.
- Kurulu bir **WSL 2** dağıtımı (varsayılan `Ubuntu`). Docker Desktop → Settings → Resources → WSL Integration bölümünde o dağıtımın entegrasyonunu açın.
- Dağıtımda Bash, Python 3, Git, curl, OpenSSL, tar ve sha256sum bulunmalı. Başlatıcı bunları kurmaz; WSL veya Docker ayarlarını değiştirmez.

## Başlatma

[PowerShell başlatıcısını](../start-windows.ps1) inceleyip kaydedin; mevcut çalıştırma politikanız izin veriyorsa yerel dosyayı çağırın:

```powershell
.\start-windows.ps1
```

Farklı dağıtım için `wsl --list --verbose` ile tam adını bulup örneğin `.\start-windows.ps1 -Distro Ubuntu-24.04` yazın. PowerShell çalıştırma politikasını devre dışı bırakmayın; aynı incelenebilir metin `& { ... }` bloğu içinde doğrudan konsola yapıştırılabilir.

Sadece Windows'ta indirme ve SHA256 bütünlüğünü, ayrıca arşivdeki sihirbaz giriş noktasını denetlemek için `-VerifyOnly` kullanın. Bu seçenek WSL veya Docker çalıştırmaz.

Varsayılan 0.2.5 arşivi sabit GitHub sürümünden indirilir. Başlangıç sayfası başka bir resmi sürümü seçtiğinde hem sürümü hem de o sürümün sabit SHA256 değerini verir; yalnızca sürüm numarasını değiştirmeyin. PowerShell SHA256 değerini doğrular; WSL çalıştırmadan önce aynı değeri yeniden doğrular. Açılan kaynaklar WSL'in Linux ev dizininde yeni bir klasörde tutulur. Sihirbazın yazdığı özel `http://127.0.0.1:.../#...` bağlantısını aynı Windows bilgisayarındaki tarayıcıda açın; PowerShell'i açık tutun ve bağlantıyı paylaşmayın.

## Bugünkü sınır

Bu Windows yolu yerel sihirbazı başlatır; Windows'ta Docker Desktop, WSL ve Default HTTPS oturumu birlikte henüz uçtan uca doğrulanmadı. Mevcut yalıtılmış Chrome kabul penceresi macOS'a özgüdür. Sihirbaz Windows tarayıcısında açılmıyorsa konteynerleri silmeyin veya güvenlik duvarını ve sertifika doğrulamasını kapatmayın.

**Harran Windows'ta yalnızca ön kontrol.** Kaynak önizlemesinin otomatik kurucusu macOS'a özgüdür. Windows için ayrı kurulum doğrulaması, yetkili NextConfig erişimi, yerel HTTPS ve tarayıcı kabulü gerekir. Başlatıcı DNS, Windows hosts dosyası, sertifika güven deposu veya mevcut Docker kurulumlarını değiştirmez.
