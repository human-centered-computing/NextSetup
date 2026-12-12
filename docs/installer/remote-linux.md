# Uzak sunucuda kur / Install on a remote server

## Türkçe

Bu yol **NextLife Default** HTTPS kurulumunu kendi Linux sunucunuzda başlatır.
Harran ve diğer kurum profilleri için uzak sunucu yolu doğrulanmadı; kurum
profili yerine sessizce Default kurulmaz. Tarayıcı uzaktaki sunucuya kendi
başına bağlanmaz, kurulum sizin yetkili SSH oturumunuzdan başlar.

1. Yetkili bir SSH hesabıyla, yönettiğiniz **Linux amd64** sunucuya bağlanın.
   Docker Engine, Compose v2, Git, Bash, Python 3, curl, OpenSSL ve iproute2
   (`ip` / `ss`) hazır olmalı.
   `docker context show`, `docker version` ve `docker compose version` ile
   hedefin doğru olduğunu doğrulayın. Kullanacağınız ağ arayüzünde 443 portu
   boş olmalı. Aynı makinede mevcut bir `hc-nextlife` kurulumu varsa yeni
   kurulum yerine önce mevcut kurulumun durumunu inceleyin.
2. Kendi alan adınız için `nextlife.<alan-adı>` ve `nextid.<alan-adı>`
   kayıtlarının doğru sunucuya çözüldüğünü doğrulayın. İki adı da kapsayan,
   güvenilen bir sertifika zinciri ve eşleşen özel anahtarı sunucuda güvenli
   bir dizine yerleştirin. İmajlara erişim gerekiyorsa GHCR oturumunu
   yetkili hesabınızla doğrudan sunucuda açın. Parola, anahtar veya token’ı
   NextHumanAI’ya ya da sohbete yapıştırmayın.
3. **Aşağıdaki komutu yalnız yer tutucuları değiştirip hedefi doğruladıktan
   sonra SSH oturumunda çalıştırın.** İlk doğrulamada erişimi, Docker
   yayımlanan portları için de etkili olan sunucu veya sağlayıcı ağ
   kurallarıyla yetkili istemcilerle sınırlayın. Kurulum DNS, güvenlik duvarı
   veya sistem sertifika güvenini değiştirmez.

## English

This installs the **NextLife Default** HTTPS profile only. Remote installation
for Harran and other institutions has not been validated. The browser does not
connect to the remote server; an authorized operator runs the command in an
SSH session on the server they control.

Prepare a Linux amd64 host with Docker Engine, Compose v2, Git, Bash, Python 3,
curl, OpenSSL and iproute2 (`ip` / `ss`). Verify the Docker context targets that server, port 443 is
free on the intended interface, and no unrelated `hc-nextlife` project is
running. Point both `nextlife.<base-domain>` and `nextid.<base-domain>` at the
intended host and prepare one trusted PEM full chain and its matching private
key covering both names. If the published images require authentication,
sign into GHCR on the server with an authorized account. Never share registry
credentials or TLS keys in chat or with NextHumanAI. During acceptance,
limit ingress to authorized clients using network rules that also cover Docker
published ports. The installer does not change DNS, firewall rules or the
system trust store.

## Sunucuda çalıştır / Run on the server

Review and select the exact NextSetup Git commit before running these
commands. Replace all placeholders. The IP is assigned to the server
interface that should listen for HTTPS; for NAT, this may differ from the
public DNS address. Do not use a loopback address for remote access.

```bash
git clone https://github.com/human-centered-computing/NextSetup.git
cd NextSetup
git checkout --detach '<REVIEWED_NEXTSETUP_COMMIT>'

# Read-only check: no image pulls, service starts, or config writes.
python3 scripts/setup-remote-linux.py --check \
  --domain '<BASE_DOMAIN_YOU_CONTROL>' --listen-ip '<SERVER_INTERFACE_IPV4>' \
  --cert '/secure/path/fullchain.pem' --key '/secure/path/privkey.pem'

# Only after reviewing the results: explicitly begin a fresh installation.
# Use the same arguments, replacing --check above with --apply.
```

NextSetup’ın **Uzak sunucuda kur** seçeneği bu iki komutu girdiğiniz alan adı
ve IPv4 ile hazırlar. Yalnız alan adı ve IPv4 alınır. Komut varsayılan olarak
`${XDG_CONFIG_HOME:-$HOME/.config}/nextlife/tls/` altındaki `fullchain.pem` ve
`privkey.pem` dosyalarını kullanır; başka dizin için örnekteki seçenekleri
kullanın.

NextSetup’s **Install on a remote server** option generates both commands with
your domain and interface address. It does not ask for credentials. Its
generated commands use `fullchain.pem` and `privkey.pem` under
`${XDG_CONFIG_HOME:-$HOME/.config}/nextlife/tls/` unless you add explicit paths.

## Doğrulama ve durdurma / Verify and stop

Kurulumun yerel HTTPS kontrolü, dışarıdan erişimi veya tarayıcıdaki gerçek
oturumu doğrulamaz. Yetkili bir istemciden iki adresi normal sertifika
kontrolüyle açın; NextLife giriş/çıkışını ayrı sınayın. Kurulumun özel durum
dizinini saklayın; `compose.env` dosyası hassastır. Sadece bu kurulumu
durdurmak için aşağıdaki komutu kullanın. Verileri silmez.

The installer checks local HTTPS health and the exact NextID discovery issuer.
From an authorized client, verify both public names with normal certificate
validation, then test browser sign-in and sign-out. Keep the original private
state bundle; `compose.env` contains secrets. To stop only this deployment
without deleting its persistent data, use its original state bundle:

```bash
state="${XDG_DATA_HOME:-$HOME/.local/share}/nextlife/default"
docker compose -p hc-nextlife --env-file "$state/compose.env" \
  -f "$state/compose.yaml" stop
```

For resuming, the private bundle, operational certificate renewal and browser
acceptance details, see [the Default HTTPS installer](../../examples/default/domain/README.md).
This guide describes the existing installer, not a completed remote rollout.

## Kurum profili / Institution profile (approved Linux release required)

**Uzak sunucuda kur → Diğer kurumlar → kurum** aynı katalog seçimini kullanır.
Kurumun alan adı NextConfig profilinden gelir; elle yazdığınız alan adı veya
Default kullanılmaz. Sunucu üzerinde yetkili NextConfig kopyası ve kurum
sürümünün incelemeden geçmiş SHA-256 değeri gerekir. Bu paket henüz yoksa
NextSetup hiçbir servis başlatmaz. Harran'ın yerel kaynak kurulumu, Harran'ın
uzak Linux imaj kurulumu için kabul kanıtı değildir.

Select the exact institution from the same NextCatalog, then use an approved
private NextConfig checkout on your own Linux server. Do not substitute
Default. The command fails closed if the selected institution has no native
Linux package. These package checks were exercised with synthetic releases;
no Harran remote rollout is certified by this guide.

```bash
python3 scripts/setup-remote-linux.py --check \
  --profile '<SELECTED_INSTITUTION_DOMAIN>' \
  --nextconfig '/secure/path/to/authorized/NextConfig' \
  --release-sha256 '<INDEPENDENTLY_APPROVED_RELEASE_SHA256>' \
  --listen-ip '<SERVER_INTERFACE_IPV4>'
# After reviewing the checks and explicitly approving the start:
# Run the same command on the server, replacing --check with --apply.
```

The reviewed package uses the same selected profile directory in private
NextConfig, with three files:

- `install-profile.json`: [institution manifest v1](../../examples/institution/README.md),
  with every Compose service mapped by ID to an approved immutable GHCR digest,
  including the gateway. HTTPS origins are taken only from this file.
- `remote-linux.compose.json`: reviewed native Compose graph. The only host
  listener is the selected IPv4 on TCP 443. The gateway may bind the two
  explicit read-only TLS files; no Docker socket, arbitrary bind paths,
  privileged service, external Docker resource, or package build is allowed.
  Use `${NEXTSETUP_LISTEN_IP}`, `${NEXTSETUP_TLS_CERT}`,
  `${NEXTSETUP_TLS_KEY}` in this graph. Existing deployment projects are not
  overwritten. Storage belongs to the institution’s deterministic Compose project.
- `remote-linux-release.json`: an operator-approved release record, accepted only
  with the independently verified metadata SHA-256 supplied above. It has
  exactly `schemaVersion: 1`, `target: "linux/amd64"`, `profileKey` (the selected
  domain), `linuxAcceptance: "approved"`, `composeSha256` and `profileSha256`.
  Publish that record only after a native Linux staging verification. Hashes
  confirm specific reviewed bytes, not the staging outcome by themselves.

The checkout must be reviewed and writable only by trusted operators. Supply
any environment variables required by the reviewed release using
`--env-file /secure/path/private.env` (owner only). Keep the TLS private key
owner only as well. These files, their values and registry credentials stay
on the authorized server. After installation, verify the actual public DNS,
trusted HTTPS ingress and browser sign-in/out as distinct acceptance steps.
