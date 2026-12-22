# Yerel NextSetup önizlemesi

Bu dal yalnızca **geçici kurulum ekranını** açar. GitHub Pages’daki mevcut akışı değiştirmez. NextID, NextLife, PostgreSQL, kurum profilleri ve diğer modüller indirilmez veya başlatılmaz. Ekran Default profilini doğrular ve süper admin adımını gösterir; kurum hesabını veya Docker modüllerini doğrulamaz.

1. Resmî işletim sistemi kılavuzuyla Docker ve Docker Compose **2.23.1 veya üstü** hazırlayın. `18620` numaralı yerel port boş olmalı.
2. İncelemekte olduğunuz sürümün tek dosyası olan [compose.yaml](./compose.yaml) dosyasını yerel, ayrı bir klasöre kaydedin. Dosyanın bulunduğu klasörde `docker compose up -d --no-build` çalıştırın.
3. [http://127.0.0.1:18620/](http://127.0.0.1:18620/) adresinden profili seçin. “Kullanıcı adı ve parola belirle” düğmesi geçerli Default profiliyle ikinci adıma gider. Hesap ve kurulum bağlantısı bu önizlemede kapalıdır. Herhangi bir başlatma API’si yoktur. Kapamak için aynı klasörde `docker compose stop setup` yeterlidir.

Konteyner yönetici olmayan bir kullanıcıyla ve salt okunur dosya sistemiyle çalışır; Docker soketi, host çalışma klasörü, TLS anahtarı veya NextConfig bağlanmaz. Hiçbir profil verisi dışarı gönderilmez veya kalıcı dosyaya yazılmaz. Bootstrap yalnızca kabuğun Docker projesini başlatırken kullandığı taşıyıcı imajı çeker.

**Sonraki aşama:** Ayrı, kullanıcı oturumunda çalışan NextDocker host aracı; sadece açık başlatma onayı sonrasında denetlenmiş profil ve sabit imaj listesini çalıştıracak. Browser seçimi gerçek kurulum yetkisi değildir. Kurum profilleri yayın kapıları kapalı kalır. Modüller ayrı proje olarak sağlıklı olduktan sonra sadece kurulum projesi kapanır; bu önizleme o yaşam döngüsünü uygulamaz.

## Geliştirme adayı: eşleştirilmiş yerel kurulum onayı

Bu dalda `python3 bootstrap/session.py` ayrı bir önizleme oturumu açar. Terminal'in yazdığı özel bağlantı, **Kuruluma geç** onayını aynı makinedeki kurucuya bağlar. Bu aday, kurum veya gerçek alan adı kurulumu yapmaz; yalnız `example.test` adresli Default test paketini hedefler: NextLife/NextDesign, NextID, NextRole ve NextLog; Gateway ile ayrı kimlik ve olay veritabanları. Bu doğrulama NextMonitor’a devir veya kullanıcı tarafından belirlenen süper admin kabulü değildir. Testte sabit ve yalnız yerel bir özel Docker ağ bloğu kullanılır; çakışırsa mevcut ağlara dokunmadan durur. Başarılı sağlık kontrolünden sonra yalnızca bu oturumun kendi kurulum konteyneri durdurulur. Test servisleri ayrı Compose projesinde kalır. Hata durumunda kurucu hazır göstermez. 18620 ve 443 portları boş olmalı; sabit NextID ve arayüz imajlarına erişim gerekir. Mevcut bir kurulum oturumunu kullanmak için bu adayı çalıştırmayın.

Bu değişiklik henüz GitHub Pages komutunda kullanılmaz. `python3 -m unittest discover -s bootstrap -p test_session.py`, sıradan yerel HTTP üzerinden eşleştirme ve başlatma kontrolünü örnek bir çalışma adaptörüyle sınar; gerçek NextLife modül dağıtımı bu testten çıkarılamaz. Tarayıcıdaki profil ekranıyla tek sayfalık birleşim, taze Docker üzerinde gerçek kurulum kabulü ve kurum profilleri ayrıca doğrulanacak.

## İlk adım: yalnızca herkese açık NextLife ana sayfası

`bash bootstrap/check-public-landing.sh muratdelen.com` yerelde tek bir arayüz konteynerini açar. Mac’te test portu 18624’tür. Kontrol, istenen adı yalnızca kendi HTTP isteği için 127.0.0.1’e eşler; sistem DNS’ine, hosts dosyasına ve herkese açık DNS’e yazmaz. Normal tarayıcıda DNS değiştirmeden önizleme için `http://127.0.0.1:18624/` kullanılabilir. Adı özel bir tarayıcı oturumunda sınamak için yalnız `nextlife.<alan-adı>` adresi o oturumda 127.0.0.1’e eşlenir ve porta gidilir.

Bu adımda yalnız herkese açık tanıtım ve statik dosyaları açılır. `/home`, API, NextID, veritabanı ve ek modül kurulumu yoktur; görünen giriş veya katalog düğmeleri henüz çalışmaz. Bu, kurucunun tarayıcı düğmesine henüz bağlanmamış test adımıdır. Canlı DNS ve HTTPS daha sonra ayrı doğrulanır.

## Paketli kurum kataloğu

Kurum listesi kurucu açılırken açık [NextCatalog paketinden](https://github.com/human-centered-computing/NextCatalog/blob/main/setup-catalog.json) okunur. Geçerli bir yanıt alınamazsa paketli kopya kullanılır. NextConfig erişimi gerekmez. Katalog kurum bilgilerini listeler; kurulum izni vermez.

### Son adım: yerel tarayıcı kontrolü

Mac’te kurucu, yerel HTTPS ve NextID adresleri hazır olduğunda ayrı bir Chrome test penceresi açabilir. Seçilen alan adından türeyen `nextlife.<alan-adı>` ve `nextid.<alan-adı>` yalnızca bu pencerede yerel makineye eşlenir. Diğer alan adlarının çözümü bu pencerede kapalıdır ve yalnızca ilgili test sertifikasının anahtarı kabul edilir. Chrome’un normal profili, sistem DNS’i ve güven deposu değişmez. Kullanıcı, kurulumda oluşturduğu yerel hesapla giriş ve çıkışı doğrular; bu adım üretim DNS’i, NextMonitor devri veya diğer modüllerin kurulumu sayılmaz.

Harran kaynak kurulumunda ilk servislerin yanıt vermesi, kullanıcı girişinin
veya tüm modüllerin doğrulandığı anlamına gelmez. Yerel NextLife bağlantısını
açıp oluşturduğunuz NextID hesabıyla giriş yapın. NextID ilk girişte
doğrulayıcı kurmanızı ve profil alanlarını tamamlamanızı isteyebilir. Bu
adımları yalnız yerel NextID ekranında tamamlayın; doğrulayıcı kurulum
anahtarını veya kodunu sihirbaza, GitHub’a ya da bir yapay zekâya vermeyin.
Sonra yalnız beklediğiniz modüllerin açıldığını kontrol edin. Örneğin
NextRole okuyabilen bir hesabın NextNotify gelen kutusuna girebilmesi için
ayrıca bildirim okuma izni gerekir.


## Kurulu yerel Docker servislerini yönetme

`python3 bootstrap/guided.py --manage-existing` yalnız Docker çalıştırıcısının bulunduğu makinede, tarayıcıya açık bir Docker soketi olmadan, geçici bir loopback eşleştirme oturumu açar. Yazılan özel adresi paylaşmayın; 30 dakika sonra kapanır. Bu kip başlarken kurulu servisleri yalnız okur ve kurulum/indirme yapmaz. Birden çok çekirdek bulunursa yalnız doğrulanmış yerel proje adıyla `--project` kullanılabilir.

- Servis durumu yalnız kayıtlı Compose modülleri için doğrulanır; bilinmeyen kayıtlar “Durdu” sayılmaz.
- **Başlat**, var olan modül konteynerlerini ve yalnız kendi veri bağımlılığını başlatır; varsa Docker sağlık kontrolünü bekler. Kurmaz, imaj çekmez ve konteyner oluşturmaz.
- **Durdur**, ayrı onaydan sonra yalnız durdurulabilir uygulama konteynerini durdurur. Çekirdek, veri servisleri ve paylaşılan/korunan bağımlılıklar durdurulmaz. Bu ilk pilotta NextSupport, NextDeveloper ve NextContribution durdurulabilir.
- Bir düğmeye işaret eden bağlantı yalnız düğmeyi seçer. Bağlantıyı açmak hiçbir işlem çalıştırmaz. NextLife geçidi üzerinden Docker komutu veya özel eşleştirme anahtarı aktarılmaz.


### NextCatalog kaynak ayrımı

- [`setup-catalog.json`](https://github.com/human-centered-computing/NextCatalog/blob/main/setup-catalog.json): kurulum profilleri ve ülke/kurum seçimi. Modül listesi değildir.
- [`module-catalog.json`](https://github.com/human-centered-computing/NextCatalog/blob/main/module-catalog.json): NextDesign’ın NextSetup Modül Dizini’nde gösterdiği depo, kategori ve kurulum rolü kayıtları. Çekirdek/Kabuk/Tavsiye Edilen etiketleri katalog metadata’sıdır; kurulu olma, çalışma veya doğrulanmış imaj durumu değildir.
- Kurulumun ürettiği `assets/module-catalog.json`: yalnız o kurulumun kurum, yönlendirme ve gezinti ayarları. Tasarım kabuğunun çalışma zamanı girdisidir; Modül Dizini’ne yedek veri kaynağı olarak kullanılmaz.
