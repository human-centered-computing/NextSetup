"use strict";

(() => {
  const domainPattern = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}$/;
  function commands(domain, address) {
    domain = domain.trim().toLowerCase();
    address = address.trim();
    if (domain.length > 244 || !domainPattern.test(domain)
        || /\.(test|invalid|localhost|example|local)$/.test(domain)) return "";
    const octets = address.split(".");
    if (octets.length !== 4 || octets.some(o => !/^(0|[1-9][0-9]{0,2})$/.test(o) || Number(o) > 255)) return "";
    if (Number(octets[0]) >= 224 || ["0", "127"].includes(octets[0]) || (octets[0] === "169" && octets[1] === "254")) return "";
    const prefix = "python3 scripts/setup-remote-linux.py --domain '" + domain + "' --listen-ip '" + address + "'";
    return prefix + " --check\n\n# " + prefix + " --apply";
  }

  if (typeof module === "object" && module.exports) module.exports = commands;
  if (typeof document === "undefined") return;
  const byId = id => document.getElementById("remote-linux-" + id);
  const labels = {
    en:["Base domain you control","Linux server interface IPv4","In your authorized SSH session, run the check inside the reviewed NextSetup checkout. If it passes and you approve starting services, run the second line without #.","Server commands","Copy server commands","Copied.","Select and copy the commands."],
    tr:["Yönettiğiniz ana alan adı","Linux sunucusunun ağ arayüzü IPv4 adresi","Yetkili SSH oturumunda, gözden geçirdiğiniz NextSetup dizininde önce kontrolü çalıştırın. Kontrol geçerse ve servisleri başlatmayı onaylıyorsanız ikinci komutun başındaki # işaretini kaldırıp çalıştırın.","Sunucu komutları","Sunucu komutlarını kopyala","Kopyalandı.","Komutları seçip kopyalayın."],
    de:["Eigene Basisdomain","IPv4 der Linux-Serverschnittstelle","In der autorisierten SSH-Sitzung zuerst die Prüfung aus dem geprüften NextSetup-Verzeichnis ausführen. Nach erfolgreicher Prüfung und Freigabe den zweiten Befehl ohne # ausführen.","Serverbefehle","Serverbefehle kopieren","Kopiert.","Befehle auswählen und kopieren."],
    ar:["النطاق الأساسي الذي تديره","عنوان IPv4 لواجهة خادم Linux","في جلسة SSH مصرح بها، شغّل الفحص داخل مجلد NextSetup الذي راجعته. بعد نجاحه وموافقتك على تشغيل الخدمات، شغّل الأمر الثاني من دون #.","أوامر الخادم","انسخ أوامر الخادم","تم النسخ.","حدد الأوامر وانسخها."],
    ku:["Navê bingehîn ê ku tu rêve dibî","IPv4 ya navrûya servera Linux","Di rûniştina SSH ya destûrdar de, kontrolê di pelrêça NextSetup ya kontrolkirî de bixebitîne. Piştî serkeftin û erêkirina destpêkirinê, fermana duyem bê # bixebitîne.","Fermanên serverê","Fermanên serverê kopî bike","Hat kopîkirin.","Fermanan hilbijêre û kopî bike."],
    es:["Dominio base que controlas","IPv4 de la interfaz del servidor Linux","Ejecuta la comprobación en tu sesión SSH autorizada desde la copia revisada de NextSetup. Si es correcta y apruebas iniciar los servicios, ejecuta el segundo comando sin #.","Comandos del servidor","Copiar comandos del servidor","Copiado.","Selecciona y copia los comandos."],
    "zh-CN":["您管理的主域名","Linux 服务器网卡的 IPv4 地址","在获授权的 SSH 会话中，从审查过的 NextSetup 目录执行检查。如果通过且您同意启动服务，请去掉第二条命令前的 # 后运行。","服务器命令","复制服务器命令","已复制。","选择并复制命令。"],
    ja:["管理しているベースドメイン","Linux サーバーのネットワークインターフェースの IPv4","許可された SSH セッションで、確認済みの NextSetup ディレクトリから事前確認を実行してください。成功し、サービスの起動を承認したら、2 番目のコマンドから # を外して実行してください。","サーバーコマンド","サーバーコマンドをコピー","コピーしました。","コマンドを選択してコピーしてください。"]
  };
  const lang = document.getElementById("language");
  const strings = () => labels[lang.value] || labels.en;
  const output = byId("commands");
  const copy = byId("copy");
  function update() {
    ["domain-label","ip-label","note","commands-label","copy"].forEach((name,i) => { byId(name).textContent = strings()[i]; });
    output.value = commands(byId("domain").value, byId("ip").value);
    output.hidden = !output.value;
    copy.disabled = !output.value;
    byId("status").textContent = "";
  }
  byId("domain").addEventListener("input", update);
  byId("ip").addEventListener("input", update);
  lang.addEventListener("change", update);
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(output.value);
      byId("status").textContent = strings()[5];
    } catch {
      output.focus();
      output.select();
      byId("status").textContent = strings()[6];
    }
  });
  update();
})();
