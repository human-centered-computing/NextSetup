# Yerel NextSetup önizlemesi

Bu dal yalnızca **geçici kurulum ekranını** açar. GitHub Pages’daki mevcut akışı değiştirmez. NextID, NextLife, PostgreSQL, kurum profilleri ve diğer modüller indirilmez veya başlatılmaz. Ekran profil planını gösterir; kurum hesabını veya Docker modüllerini doğrulamaz.

1. Resmî işletim sistemi kılavuzuyla Docker ve Docker Compose **2.23.1 veya üstü** hazırlayın. `18620` numaralı yerel port boş olmalı.
2. İncelemekte olduğunuz sürümün tek dosyası olan [compose.yaml](./compose.yaml) dosyasını yerel, ayrı bir klasöre kaydedin. Dosyanın bulunduğu klasörde `docker compose up -d --no-build` çalıştırın.
3. [http://127.0.0.1:18620/](http://127.0.0.1:18620/) adresinden profili seçin. Bu sürümde “Kurulum planını göster” düğmesi yalnız planı gösterir. Herhangi bir başlatma API’si yoktur. Kapamak için aynı klasörde `docker compose stop setup` yeterlidir.

Konteyner yönetici olmayan bir kullanıcıyla ve salt okunur dosya sistemiyle çalışır; Docker soketi, host çalışma klasörü, TLS anahtarı veya NextConfig bağlanmaz. Hiçbir profil verisi dışarı gönderilmez veya kalıcı dosyaya yazılmaz. Bootstrap yalnızca kabuğun Docker projesini başlatırken kullandığı taşıyıcı imajı çeker.

**Sonraki aşama:** Ayrı, kullanıcı oturumunda çalışan NextDocker host aracı; sadece açık başlatma onayı sonrasında denetlenmiş profil ve sabit imaj listesini çalıştıracak. Browser seçimi gerçek kurulum yetkisi değildir. Kurum profilleri yayın kapıları kapalı kalır. Modüller ayrı proje olarak sağlıklı olduktan sonra sadece kurulum projesi kapanır; bu önizleme o yaşam döngüsünü uygulamaz.
