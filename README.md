# NextSetup

**[NextSetup kurulum sayfasını aç / Open the NextSetup installer](https://human-centered-computing.github.io/NextSetup/)**

Run the copied command in Terminal, then paste the full `Private local wizard` URL printed by Terminal into the browser address bar on the same computer. Keep Terminal open. Do not share that URL or your password.

NextLife Dev (`http://nextlife.localhost:18089/`) is a separate local test profile in preparation, not the private wizard link or the Harran installation.

One entry point for installing NextLife on a Docker host. This repository contains the installer, an interactive local profile-check screen and a reproducible Default HTTPS core pilot. No institution configuration, account data, passwords or certificates belong in this public repository.

| Profile | Status |
| --- | --- |
| Default | Local HTTPS pilot: NextLife gateway/frontend, NextID and PostgreSQL. Not the full 16-module deployment. |
| Harran | Authorized NextConfig preflight only. The installer deliberately stops before starting services. |
| Şanlıurfa Belediyesi | Inactive profile template; no installation. |

## Interactive local preview

Run `python3 wizard/setup_wizard.py`, then open `http://127.0.0.1:18620/`. Choose a profile, optionally enter a Default domain and check Docker. The screen does not install services or validate institutional credentials. This is not a hosted public wizard.

## GitHub image bootstrap by institution

Run `python3 scripts/setup-institution.py --domain harran.edu.tr --institution
'Harran Üniversitesi' --plan` (on one line). This mode selects a pinned core
image profile and derives portal and identity hostnames. It validates or starts
only the NextLife Java and NextDesign Angular bootstrap. The existing profile
installer below remains separate. [Turkish setup and server guide](docs/installer/institution-ghcr.tr.md).

## Installer

Run `bash scripts/setup.sh --help`. For the isolated HTTPS pilot see [the isolated Default instructions](examples/default/domain/README.md), or [the original Setup guide](https://github.com/human-centered-computing/nextlife/blob/docs/setup-entrypoint/SETUP.md). Some pinned OCI images require authorized GHCR pull access. The public repo does not grant access to those packages. Production DNS and valid TLS require authority over the selected domain. The authorized institution preflight is documented [here](examples/institution/README.md).

The installer source and its license are imported from [NextLife b7c95b4](https://github.com/human-centered-computing/nextlife/tree/b7c95b448088df7af1e47896769c978a30b12f60). Full installation, a hosted Setup wizard and automated handoff to the installed site are not complete.

### Yerel geliştirme: NextLife Dev

Harran kurulumundan ayrı, bu bilgisayardan erişilebilen HTTP profili:
`http://nextlife.localhost:18089/`. Docker projesi ve kurulum dizini ayrıdır.
DNS, hosts dosyası ve sertifika gerekmez. Gerçek kurum verisi veya kimlik
bilgileri yerine sentetik test verisi kullanın.

```sh
python3 scripts/setup-institution.py --domain nextlife.localhost --institution "NextLife Dev" --plan
```

Kurulumu operatör başlatır: Planı kontrol ettikten sonra aynı komutu
`--plan` olmadan çalıştırın. NextID girişi ve ek modüller, çekirdeğin
HTTP yanıtından ayrı doğrulanır. Kurum/sunucu kurulumu bu HTTP profilini
kullanmaz.

## Local development

[Prepare the localhost developer stack and test account](examples/developer/README.md). The development profile binds only to loopback and does not use shared or institutional credentials.

[NextGithub connection and authorization rules (Turkish)](docs/GITHUB-INTEGRATION.tr.md)
