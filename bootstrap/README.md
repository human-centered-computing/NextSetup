# Yerel NextSetup önizlemesi

Bu dal yalnızca **geçici kurulum ekranını** açar. GitHub Pages’daki mevcut akışı değiştirmez. NextID, NextLife, PostgreSQL, kurum profilleri ve diğer modüller indirilmez veya başlatılmaz. Ekran profil planını gösterir; kurum hesabını veya Docker modüllerini doğrulamaz.

1. Resmî işletim sistemi kılavuzuyla Docker ve Docker Compose **2.23.1 veya üstü** hazırlayın. `18620` numaralı yerel port boş olmalı.
2. İncelemekte olduğunuz sürümün tek dosyası olan [compose.yaml](./compose.yaml) dosyasını yerel, ayrı bir klasöre kaydedin. Dosyanın bulunduğu klasörde `docker compose up -d --no-build` çalıştırın.
3. [http://127.0.0.1:18620/](http://127.0.0.1:18620/) adresinden profili seçin. Bu sürümde “Kurulum planını göster” düğmesi yalnız planı gösterir. Herhangi bir başlatma API’si yoktur. Kapamak için aynı klasörde `docker compose stop setup` yeterlidir.

Konteyner yönetici olmayan bir kullanıcıyla ve salt okunur dosya sistemiyle çalışır; Docker soketi, host çalışma klasörü, TLS anahtarı veya NextConfig bağlanmaz. Hiçbir profil verisi dışarı gönderilmez veya kalıcı dosyaya yazılmaz. Bootstrap yalnızca kabuğun Docker projesini başlatırken kullandığı taşıyıcı imajı çeker.

## NextDocker: yerel, açık onayla çekirdek pilot

İncelediğiniz aynı GitHub sürümünün yerel kaynak klasöründe `bash bootstrap/nextdocker.sh default-core-test` çalıştırın. Ekranda planı okuyup doğrudan yerel Terminal’e `START DEFAULT CORE` yazarsanız önceden doğrulanmış çekirdek kurucuya geçer. Tarayıcı komut çalıştırmaz; internetten alınan alan adı veya profil bu komuta aktarılmaz. Borudan veya etkileşimsiz çalıştırma reddedilir.

Pilot yalnız `example.test` ve `127.0.0.1:443` kullanır; Linux/amd64 Docker, yetkili GHCR oturumu, boş port ve kullanılabilir Docker ağı gerekir. Mevcut `test-nextlife-setup` kaynakları varsa başka kurulumun üzerine yazılmaz. Özel çalışma dizinindeki test sertifikası yalnız bu kurulum içindir; sistem güven deposuna eklenmez. Harran, Şanlıurfa ve tam Default açılmaz.

Bu dilim kurulum konteynerini otomatik kapatmaz; ayrı Docker projesindeki modüller başlatıldıktan sonra ilk bölümdeki `docker compose stop setup` ile **yalnız** kurulum ekranını kapatabilirsiniz. Başarısız kurulumda kaynakları otomatik silmez.
