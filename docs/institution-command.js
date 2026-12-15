"use strict";

const institutionLabel = /^[\p{L}\p{M}\p{N} .,'’()&_-]{1,120}$/u;
const label = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
const quote = value => "'" + value.replace(/'/g, "'\"'\"'") + "'";

function institutionCommand(value, name, action, isolated = null, localHosts = false, server = null, stateDirectory = "") {
  const domain = value.trim().toLowerCase().replace(/\.$/, "");
  const organization = name.trim();
  const parts = domain.split(".");
  if (domain.length > 244 || parts.length < 2 || !parts.every(x => label.test(x)) ||
      !/[a-z]/.test(parts.at(-1)) || !institutionLabel.test(organization) ||
      !["plan", "install", "update"].includes(action)) throw new Error("Geçerli bir alan adı ve kurum adı girin.");
  if (stateDirectory && !/^\/[a-zA-Z0-9._/ -]{1,399}$/.test(stateDirectory)) {
    throw new Error("Kurulum dizininin tam yolunu girin.");
  }
  let isolation = "";
  if (isolated !== null) {
    const { httpPort, httpsPort } = isolated;
    const validPort = p => /^[1-9][0-9]{3,4}$/.test(p) && Number(p) >= 1024 && Number(p) <= 65535;
    if (!validPort(httpPort) || !validPort(httpsPort) || httpPort === httpsPort) {
      throw new Error("Ayrı kurulum için 1024–65535 arasında iki farklı port girin.");
    }
    isolation = " --isolated --http-port " + httpPort + " --https-port " + httpsPort;
  }
  let serverArgs = "";
  if (server !== null) {
    const { address, cert, key } = server;
    const pieces = address.split(".");
    const safePath = p => /^\/[a-zA-Z0-9._/ -]+$/.test(p) && p.length <= 400;
    const validIp = pieces.length === 4 && pieces.every(p => /^(0|[1-9][0-9]?)$|^[1-9][0-9]{2}$/.test(p) && Number(p) <= 255);
    if (isolated || localHosts || !validIp || (action !== "plan" && (!safePath(cert) || !safePath(key)))) {
      throw new Error("Sunucu için yetkili IPv4 adresini ve kurulumda mevcut iki TLS dosyasının tam yolunu girin.");
    }
    serverArgs = " --server --server-address " + quote(address);
    if (safePath(cert) && safePath(key)) serverArgs += " --cert " + quote(cert) + " --key " + quote(key);
  }
  const args = "--domain " + quote(domain) + " --institution " + quote(organization) + isolation + serverArgs +
    (stateDirectory ? " --state " + quote(stateDirectory) : "") +
    (action === "plan" ? " --plan" :
      (action === "update" ? " --update" : "") + (localHosts ? " --configure-local-hosts" : ""));
  return [
    "(",
    "  set -e",
    '  docker info >/dev/null || { echo "Önce Docker’ı kurup başlatın."; exit 1; }',
    "  docker compose version >/dev/null",
    "  python3 --version",
    '  if [ ! -d "$HOME/nextsetup-github" ]; then',
    '    git clone https://github.com/human-centered-computing/NextSetup.git "$HOME/nextsetup-github"',
    "  fi",
    '  cd "$HOME/nextsetup-github"',
    '  test "$(git remote get-url origin)" = https://github.com/human-centered-computing/NextSetup.git',
    '  test "$(git branch --show-current)" = main',
    '  test -z "$(git status --porcelain)"',
    "  git pull --ff-only origin main",
    '  test "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)"',
    "  python3 scripts/setup-institution.py " + args,
    ")"
  ].join("\n");
}

if (typeof module !== "undefined" && module.exports) module.exports = institutionCommand;
if (typeof document !== "undefined") {
  const form = document.getElementById("institution-command-form");
  const result = document.getElementById("institution-command-output");
  const status = document.getElementById("institution-command-status");
  const copy = document.getElementById("institution-command-copy");
  const isolation = document.getElementById("institution-isolated");
  const isolationPorts = document.getElementById("institution-isolated-ports");
  isolation?.addEventListener("change", () => {
    isolationPorts.hidden = !isolation.checked;
  });
  const target = document.getElementById("institution-target");
  const serverFields = document.getElementById("institution-server-fields");
  const localHosts = form?.elements["institution-local-hosts"];
  target?.addEventListener("change", () => {
    const isServer = target.value === "server";
    serverFields.hidden = !isServer;
    isolation.disabled = isServer;
    if (isServer) isolation.checked = false;
    isolationPorts.hidden = !isolation.checked;
    localHosts.disabled = target.value !== "mac";
    if (localHosts.disabled) localHosts.checked = false;
  });
  form?.addEventListener("submit", event => {
    event.preventDefault();
    try {
      result.textContent = institutionCommand(form.elements["institution-domain"].value,
        form.elements["institution-name"].value, form.elements["institution-action"].value,
        form.elements["institution-isolated"].checked ? {
          httpPort: form.elements["institution-http-port"].value,
          httpsPort: form.elements["institution-https-port"].value,
        } : null, localHosts.checked, target.value === "server" ? {
          address: form.elements["institution-server-ip"].value.trim(),
          cert: form.elements["institution-tls-cert"].value.trim(),
          key: form.elements["institution-tls-key"].value.trim(),
        } : null, form.elements["institution-state"].value.trim());
      result.hidden = false;
      copy.hidden = false;
      status.textContent = target.value === "windows" ?
        "Komut hazır. Docker Desktop WSL2 entegrasyonu açıkken WSL terminaline yapıştırın; PowerShell’e yapıştırmayın." :
        "Komut hazır. Hedef bilgisayarın terminaline yapıştırın.";
    } catch (error) {
      result.textContent = "";
      result.hidden = copy.hidden = true;
      status.textContent = error.message;
    }
  });
  copy?.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(result.textContent);
      status.textContent = "Komut kopyalandı.";
    } catch {
      status.textContent = "Komutu seçip elle kopyalayın.";
    }
  });
}
