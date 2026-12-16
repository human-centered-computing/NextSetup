# Kurum adı ve alan adıyla NextLife kurulumu

- **Mac / yerel Linux:** Docker ve Compose'u açın; komutu Terminal'de çalıştırın.
- **Windows:** Docker Desktop'un WSL2 entegrasyonunu açın ve komutu WSL
  terminalinde çalıştırın. Windows tarayıcısının alan adı çözümlemesini ayrıca
  kontrol edin. Yeni kurum akışının Windows tarayıcısında tam kabulü henüz
  doğrulanmadı.
- **Yetkili Linux sunucusu:** Kurum DNS'i, beklenen sunucu IP'si ve tarayıcının
  güvendiği sertifika hazır olmalıdır. NextSetup gerçek DNS kaydını değiştirmez.

Docker, Docker Compose, Git ve Python 3.9 veya sonrası gerekir. TLS için
OpenSSL ve alan adını kapsayan sertifika/anahtar dosyaları gerekir.

NextSetup klasöründe:

```bash
python3 scripts/setup-institution.py --domain harran.edu.tr \
  --institution 'Harran Üniversitesi' --plan
```

`--plan` hiçbir şeyi değiştirmeden portalı, NextID adresini, markayı, dil
standardını, imajları ve modül durumlarını gösterir. Harran için kuruma özel
NextDesign imajı, diğer alan adları için ortak varsayılan imaj seçilir.
Kurum adı özel profil dosyasına yazılır; bu adın tüm modül ekranlarına
yansıtılması bu çekirdek kurulumun parçası değildir.

Mac'te önce yapılandırmayı doğrulayın. Aşağıdaki sertifika yollarını kendi
Mac'inizdeki mevcut dosyalarla değiştirin:

```bash
python3 scripts/setup-institution.py --domain harran.edu.tr \
  --institution 'Harran Üniversitesi' \
  --cert /tam/yol/portal.crt --key /tam/yol/portal.key --check
```

Aynı komutu `--check` olmadan çalıştırınca Docker imajları indirir ve portalı
başlatır. Yerel alan adı doğru döngü adresine çözülmelidir. Yalnız Mac/Linux yerel
kurulumunda `--configure-local-hosts` seçerseniz NextSetup, yönetici izniyle
yalnız daha önce eşlenmemiş portal adını ekler. Mevcut veya ağda çözülen bir adı
ezmez; sertifika güvenine dokunmaz. Yönetici izni vermezseniz kendi yerel DNS’inizi
veya hosts eşlemesini hazırlayın. TLS vermeden
yalnızca yerel HTTP testi yapılabilir (`18088` portu).

Yetkili sunucuda geçerli DNS ve TLS hazır olduğunda `--server` kullanılır.
Gerçek DNS kaydını veya sertifikayı bu araç oluşturmaz. Kurumun yetkili DNS yöneticisinin ayarladığı IPv4 adresini `--server-address` ile verin. Bir Docker motorunda farklı
kuruma ait mevcut NextLife kurulumunun üzerine yazmaz. Parolalar, TLS özel
anahtarları ve kullanıcı verileri GitHub'a yazılmaz.

### Harran'da tam kurulumu planla

```bash
python3 scripts/setup-institution.py --domain nextlife.harran.edu.tr \
  --institution 'Harran Üniversitesi' --require-complete --plan
```

Bu komut Docker'a veya DNS'e dokunmaz. Harran'ın 20 zorunlu ürün modülünü
planlar; mevcut iki imaj yalnız portal çekirdeğini kapsar. JSON çıktısındaki
`execution.blockedModules`, kurulum tarifi doğrulanmamış zorunlu modülleri
gösterir. Tam kurulum istenince NextSetup bu liste doluysa çekirdek imajları
bile başlatmaz. `execution.moduleBlockers` ayrıca NextAgora imajı ve
NextShield Java çalışma ortamı gibi doğrulama eksiklerini belirtir. Listenin boş olması,
tek başına sertifika, DNS, NextID veya modül kabulünün başarılı olduğu anlamına gelmez.

İki çekirdek imaj dışındaki hizmetler ayrı doğrulanır ve etkinleştirilmez.
Çıktıdaki `institution.json` başlangıç ayarlarıdır; rol verme, yeni kullanıcı
oluşturma veya gerçek veri içe aktarma işlemi değildir. Modül talimatları
yetkili [NextConfig deposundadır](https://github.com/human-centered-computing/nextconfig).

## Varsayılanlar, ek modüller ve güncelleme

Kurulumu, ek modül seçimlerini ve güncellemeyi NextSetup yönetir. NextMonitor
yalnızca sağlık ve hizmet durumunu görüntüler. `--plan --module NextStorage`
ek modül seçimini gösterir; doğrulanmış kurum imaj profili olmadan böyle bir
kurulum uygulanmaz. Kurulu çekirdeğe yeni, doğrulanmış NextSetup sürümündeki
imajları uygulamak için aynı kurum ve TLS ayarlarıyla `--update` kullanın.
Önceki imaj ayarları sürüm değiştiğinde `previous-install.env` dosyasında kalır;
veri birimleri silinmez. Bu sürümün uygulama kapsamı portal çekirdeğidir.

## Aynı Mac'te farklı kurum önizlemeleri

Mevcut Harran kurulumunu değiştirmeden yeni bir profil planlayabilirsiniz.
Her kurum için henüz kullanılmayan farklı HTTP ve HTTPS portları seçin:

```bash
python3 scripts/setup-institution.py --domain hacettepe.edu.tr \
  --institution 'Hacettepe Üniversitesi' --isolated \
  --http-port 19080 --https-port 19443 --plan
```

`--check` doğrular, bu seçenekler olmadan çalışma başlatılır. `--isolated`
yerel ve ayrı bir Docker projesidir. Varsayılan yerel adres 127.0.0.1; farklı
bir döngü adresi kullanacaksanız önce Docker'ın o adrese bağlanabildiğini
doğrulayın. Kurucu gerçek DNS’i değiştirmez; varsayılan olarak yerel hosts dosyasına da dokunmaz.
Bu örnek çekirdeği kurar; NextID ve diğer modülleri otomatik açmaz.

## Tarayıcı kabulü

Kurulum başlamadan seçilen alan adının beklenen IP’ye çözüldüğü denetlenir.
Başlatma sonrasında NextSetup, DNS’i atlamadan ve TLS doğrulamasını kapatmadan
aynı URL’den ön yüzü, Java sağlık kontrolünü ve kuruma ait giriş adresi
yapılandırmasını denetler. Yalnız başarıda `Verified browser address` yazar.
`--verify` aynı testi konteynerleri değiştirmeden tekrarlar. Yerel
`--configure-local-hosts` yalnız portal adını açar; NextID ve kurumun halka
açık DNS’i ayrıca kurulup doğrulanmalıdır.
