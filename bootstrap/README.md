# Yerel NextSetup önizlemesi

Bu dal yalnızca **geçici kurulum ekranını** açar. GitHub Pages’daki mevcut akışı değiştirmez. NextID, NextLife, PostgreSQL, kurum profilleri ve diğer modüller indirilmez veya başlatılmaz. Ekran profil planını gösterir; kurum hesabını veya Docker modüllerini doğrulamaz.

1. Resmî işletim sistemi kılavuzuyla Docker ve Docker Compose **2.23.1 veya üstü** hazırlayın. `18620` numaralı yerel port boş olmalı.
2. İncelemekte olduğunuz sürümün tek dosyası olan [compose.yaml](./compose.yaml) dosyasını yerel, ayrı bir klasöre kaydedin. Dosyanın bulunduğu klasörde `docker compose up -d --no-build` çalıştırın.
3. [http://127.0.0.1:18620/](http://127.0.0.1:18620/) adresinden profili seçin. Bu sürümde “Kurulum planını göster” düğmesi yalnız planı gösterir. Herhangi bir başlatma API’si yoktur. Kapamak için aynı klasörde `docker compose stop setup` yeterlidir.

Konteyner yönetici olmayan bir kullanıcıyla ve salt okunur dosya sistemiyle çalışır; Docker soketi, host çalışma klasörü, TLS anahtarı veya NextConfig bağlanmaz. Hiçbir profil verisi dışarı gönderilmez veya kalıcı dosyaya yazılmaz. Bootstrap yalnızca kabuğun Docker projesini başlatırken kullandığı taşıyıcı imajı çeker.

**Sonraki aşama:** Ayrı, kullanıcı oturumunda çalışan NextDocker host aracı; sadece açık başlatma onayı sonrasında denetlenmiş profil ve sabit imaj listesini çalıştıracak. Browser seçimi gerçek kurulum yetkisi değildir. Kurum profilleri yayın kapıları kapalı kalır. Modüller ayrı proje olarak sağlıklı olduktan sonra sadece kurulum projesi kapanır; bu önizleme o yaşam döngüsünü uygulamaz.

## Geliştirme adayı: eşleştirilmiş yerel kurulum onayı

Bu dalda `python3 bootstrap/session.py` ayrı bir önizleme oturumu açar. Terminal'in yazdığı özel bağlantı, **Kuruluma geç** onayını aynı makinedeki kurucuya bağlar. Bu aday, kurum veya gerçek alan adı kurulumu yapmaz; yalnız `example.test` adresli Default test paketini hedefler: NextLife/NextDesign, NextID, NextRole ve NextLog; Gateway ile ayrı kimlik ve olay veritabanları. Bu doğrulama NextMonitor’a devir veya kullanıcı tarafından belirlenen süper admin kabulü değildir. Testte sabit ve yalnız yerel bir özel Docker ağ bloğu kullanılır; çakışırsa mevcut ağlara dokunmadan durur. Başarılı sağlık kontrolünden sonra yalnızca bu oturumun kendi kurulum konteyneri durdurulur. Test servisleri ayrı Compose projesinde kalır. Hata durumunda kurucu hazır göstermez. 18620 ve 443 portları boş olmalı; sabit NextID ve arayüz imajlarına erişim gerekir. Mevcut bir kurulum oturumunu kullanmak için bu adayı çalıştırmayın.

Bu değişiklik henüz GitHub Pages komutunda kullanılmaz. `python3 -m unittest discover -s bootstrap -p test_session.py`, sıradan yerel HTTP üzerinden eşleştirme ve başlatma kontrolünü örnek bir çalışma adaptörüyle sınar; gerçek NextLife modül dağıtımı bu testten çıkarılamaz. Tarayıcıdaki profil ekranıyla tek sayfalık birleşim, taze Docker üzerinde gerçek kurulum kabulü ve kurum profilleri ayrıca doğrulanacak.
