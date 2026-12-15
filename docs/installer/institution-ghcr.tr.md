# Kurum adı ve alan adıyla NextLife kurulumu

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
başlatır. Yerel alan adı eşlemesini ayrıca hazırlayın; kurucu `/etc/hosts`
dosyasına veya sertifika güven ayarlarına müdahale etmez. TLS vermeden
yalnızca yerel HTTP testi yapılabilir (`18088` portu).

Yetkili sunucuda geçerli DNS ve TLS hazır olduğunda `--server` kullanılır.
DNS kaydını veya sertifikayı bu araç oluşturmaz. Bir Docker motorunda farklı
kuruma ait mevcut NextLife kurulumunun üzerine yazmaz. Parolalar, TLS özel
anahtarları ve kullanıcı verileri GitHub'a yazılmaz.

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
