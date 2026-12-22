# NextSetup GitHub bağlantısı

GitHub ayrı bir ana modül değildir. Bağlantı **NextSetup → GitHub** altında yönetilir. Diğer modüller GitHub anahtarı saklamaz ve GitHub’a doğrudan yazmaz; NextSetup’ın ortak GitHub servisine kendi kullanıcı oturumuyla istek yapar. Uygulama içi okuma ve yazma henüz devrede değildir; ilk kullanım alanı NextLog’dan ilgili modülün issue kayıtlarıdır.

## Kurulum sırası

1. **Ayarla:** Yetkili kuruluşun GitHub App’i ve modül başına izinli repository kimlikleri belirlenir. Sunucu kimlik bilgisi dağıtımın gizli ayarlarında kalır; tarayıcıya, Git’e, imaja veya NextLog’a konmaz.
2. **Doğrula:** Uygulama kurulumu, izinli depolar ve bağlantı durumu salt okunur istekle doğrulanır. GitHub’a test issue’su yazılmaz; doğrulanmayan kapsam açılamaz.
3. **Etkinleştir:** Yönetici doğrulanmış modül kapsamını onaylar. Kişi NextLife içinde kendi GitHub hesabına işlem yetkisi verir. NextID ile GitHub oturumu açmak, yazma yetkisinin yerine geçmez.

## Ortak servis sözleşmesi

- Kimlik, doğrulanmış NextID oturumu ile GitHub’ın değişmeyen hesap kimliğinin bağından gelir. Modüller dışarıdan kullanıcı kimliği, GitHub token’ı veya serbest repo adresi göndermez. GitHub bağlantısı kesildiğinde kullanıcıya ait işlem yetkisi kaldırılır. Host üzerindeki ortak `gh` hesabı veya uygulama kurulum kimliği, kişi adına işlem yapmak için yedek olmaz.
- **Oku:** İlk kurulum kapsamı yalnız seçili depolarda Issues. Liste ve ayrıntı, NextLife modül ve GitHub kullanıcısının kesişen izinleriyle okunur. Hız sınırı ve yetki hataları yeterli teknik bilgiyle gösterilir; token ya da issue gövdesi yazılım teşhis kaydına eklenmez.
- **Yaz:** NextLog’daki kayıt için ilgili modül deposu, izinli eşlemeyle sunucuda belirlenir. Kişi alıcı depoyu, başlığı ve kişisel verisiz özeti NextLife içinde görür, sonra gönderimi açıkça onaylar. Yetki ve kapsam gönderim anında yeniden denetlenir. Tekrarlar aynı issue’yu iki kez açmaz; sonucu issue numarası ve bağlantı olarak göster.
- Farklı GitHub işlemleri (PR, dosya, Actions) ileride ayrı izinlerle açılır; Issues yetkisi kod, yönetim veya dağıtım yetkisi değildir. Mevcut NextDeveloper host otomasyonu ve NextID giriş sağlayıcısı bu servisten ayrı kalır.
- GitHub çalışmazsa modüllerin GitHub dışındaki işlevleri çalışmaya devam eder. Uygulama yapılandırılmadan kullanıcıya etkin bir gönderim düğmesi gösterilmez.

Referans: [GitHub App ile kullanıcı adına işlem](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-with-a-github-app-on-behalf-of-a-user) · [Issues API](https://docs.github.com/en/rest/issues/issues)

Servis adı **NextGithub**’dır; ayrı ana menü değildir. Servislerin Durumu bölümü, güvenilir aynı-köken `GET /api/nextgithub/health` yanıtında servis adı `nextgithub`, durum `ok`, `active: true`, `githubVerified: true` ve güncel `checkedAt` görürse aktif gösterir. Sadece konteynerin başlaması, kaydedilmiş ayar veya eski sağlık sonucu yeterli değildir. Uç nokta yetki, token, kullanıcı veya depo bilgisi döndürmez. Gerçek servis henüz bağlanmadığı için yeşil durum gösterilmez.

## NextLifeCoin cüzdanı

Cüzdan için NextID üzerinden doğrulanmış GitHub girişi zorunludur. Bu yalnızca kimlik doğrulamadır; Issues veya depo yazma izni istemez. Cüzdan sahipliği ayrıca doğrulanır. NextLedger'ın günlük GitHub arşivi ise bu kullanıcı oturumundan bağımsız ve ayrı yetkili bir uygulama işlemidir. Canlı cüzdan girişi bu belgeyle etkinleşmez.

## Dağıtık NextLife profilinde modül erişimi

Dağıtık NextLife kurulumunda işlem erişiminden önce NextID ile GitHub oturumu ve **human-centered-computing** kuruluşuna aktif üyelik doğrulanır. Kuruluş üyeliği, ayrı GitHub depo izinleri ve NextRole modül izinleri birbirinden bağımsızdır. Bekleyen davet üyelik değildir; gizli üyeler de doğrulanabilmelidir. GitHub arızası yeni korumalı işlemleri durdurur, NextLedger eşitlemesini durdurmaz. Bu kural ayrı kurulum profiliyle devreye alınacaktır; varsayılan NextID girişlerini veya çalışan modüllerin yetkilerini değiştirmez.
