"use strict";
const el = id => document.getElementById(id);
const candidate = location.hash.slice(1);
const pairingPattern = /^[A-Za-z0-9_-]{43}$/;
let token = pairingPattern.test(candidate) ? candidate : "";
try {
  if (token) sessionStorage.setItem("nextsetup-local-pairing",token);
  else token = sessionStorage.getItem("nextsetup-local-pairing") || "";
} catch {}
const paired = pairingPattern.test(token);
if (pairingPattern.test(candidate)) history.replaceState(null,"","/");
const pick = () => document.querySelector("input[name=install-profile]:checked")?.value;
let institutions = [], catalogState = "idle", catalogLocale = null, catalogRequest = 0, reviewedDomain = null;
let countries = [], selectedCountry = null, selectedInstitution = null;
const draftKey="nextsetup-guided-draft-v1";
const domainPattern=/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}$/;
function saveDraft(page){
  if(!paired)return;
  try{
    const domain=el("domain").value.trim().toLowerCase();
    sessionStorage.setItem(draftKey,JSON.stringify({page,language:language(),target:installTarget(),profile:pick(),
      country:selectedCountry,institution:selectedInstitution,domain:domainPattern.test(domain)?domain:""}));
  }catch{}
}
function restoreDraft(){
  if(!paired || candidate)return null;
  try {
    const draft=JSON.parse(sessionStorage.getItem(draftKey));
    if(!draft)return null;
    if(Object.hasOwn(guidedLocales,draft.language))el("language").value=draft.language;
    if(["local","remote"].includes(draft.target))document.querySelector('input[name="setup-target"][value="'+draft.target+'"]').checked=true;
    if(["default","organizations"].includes(draft.profile))document.querySelector('input[name="install-profile"][value="'+draft.profile+'"]').checked=true;
    if(typeof draft.country==="string"&&/^[a-z]{2}$/.test(draft.country))selectedCountry=draft.country;
    if(typeof draft.institution==="string"&&domainPattern.test(draft.institution))selectedInstitution=draft.institution;
    if(typeof draft.domain==="string"&&domainPattern.test(draft.domain))el("domain").value=draft.domain;
    return draft;
  }catch{return null;}
}
const targetLabels={
en:["Where should NextLife run?","Install on my computer","Install on a remote server","Remote server preparation","This release cannot install on a remote server. Nothing will start when you choose this option.","Verify that you are authorized to use the server and have SSH access.","Confirm the operating system and Docker Compose on the server.","Plan DNS, HTTPS, firewall rules and backups before allowing traffic."],
tr:["NextLife nerede çalışsın?","Kendi bilgisayarımda kur","Uzak sunucuda kur","Uzak sunucu hazırlığı","Bu sürüm uzak sunucu kurulumu yapamaz. Bu seçeneği işaretlemek hiçbir işlem başlatmaz.","Sunucuyu kullanmaya yetkili olduğunuzu ve SSH erişiminizi doğrulayın.","Sunucunun işletim sistemini ve Docker Compose’un hazır olduğunu kontrol edin.","Trafiğe açmadan önce DNS, HTTPS, güvenlik duvarı ve yedeklemeyi planlayın."],
de:["Wo soll NextLife laufen?","Auf meinem Computer installieren","Auf einem entfernten Server installieren","Server vorbereiten","Diese Version kann nicht auf einem entfernten Server installieren. Die Auswahl startet nichts.","Berechtigung und SSH-Zugang zum Server prüfen.","Betriebssystem und Docker Compose auf dem Server prüfen.","DNS, HTTPS, Firewall und Backups vor Freigabe planen."],
ar:["أين يجب تشغيل NextLife؟","التثبيت على حاسوبي","التثبيت على خادم بعيد","إعداد الخادم البعيد","لا يدعم هذا الإصدار التثبيت على خادم بعيد. لن يؤدي الاختيار إلى تشغيل أي شيء.","تحقق من صلاحية استخدام الخادم والوصول عبر SSH.","تحقق من نظام التشغيل وتوفر Docker Compose على الخادم.","خطط لإعداد DNS وHTTPS والجدار الناري والنسخ الاحتياطي قبل فتح الخدمة."],
ku:["NextLife li ku bixebite?","Li ser komputera xwe saz bike","Li ser servereke dûr saz bike","Amadekirina servera dûr","Ev guherto li servera dûr saz nake. Hilbijartin tiştek dest pê nake.","Destûra serverê û gihîştina SSH kontrol bike.","Pergala xebitandinê û Docker Compose li serverê kontrol bike.","Berî vekirina xizmetê DNS, HTTPS, dîwarê ewlehiyê û paşêkirinê plan bike."],
es:["¿Dónde debe ejecutarse NextLife?","Instalar en mi equipo","Instalar en un servidor remoto","Preparar el servidor remoto","Esta versión no instala en servidores remotos. Al elegir esta opción no se inicia nada.","Compruebe la autorización y el acceso SSH al servidor.","Compruebe el sistema operativo y Docker Compose en el servidor.","Planifique DNS, HTTPS, cortafuegos y copias de seguridad antes de abrir el servicio."],
"zh-CN":["应在哪里运行 NextLife？","在我的电脑上安装","在远程服务器上安装","准备远程服务器","此版本不支持在远程服务器上安装。选择此选项不会启动任何操作。","确认有权使用服务器并具备 SSH 访问权限。","确认服务器操作系统和 Docker Compose 已就绪。","开放服务前规划 DNS、HTTPS、防火墙规则和备份。"],
ja:["NextLife をどこで実行しますか？","自分のコンピューターにインストール","リモートサーバーにインストール","リモートサーバーの準備","このバージョンはリモートインストールに対応していません。選択しても何も起動しません。","サーバーの利用権限と SSH アクセスを確認してください。","サーバーの OS と Docker Compose を確認してください。","公開する前に DNS、HTTPS、ファイアウォール、バックアップを計画してください。"]
};
const installTarget=()=>document.querySelector("input[name=setup-target]:checked")?.value;
const handoffLabels={
 en:["Next actions","Build a summary you can share with your AI. It excludes passwords, private links and raw logs.","Show and copy next actions","Summary copied.","Copy the selected summary."],
 tr:["Sıradaki işler","Yapay zekânıza verebileceğiniz bir özet oluşturun. Parolalar, özel bağlantılar ve ham kayıtlar özete girmez.","Sıradaki işleri göster ve kopyala","Özet kopyalandı.","Seçili özeti kopyalayın."],
 de:["Nächste Schritte","Zusammenfassung ohne Passwörter, private Links und Rohprotokolle.","Nächste Schritte anzeigen und kopieren","Zusammenfassung kopiert.","Markierte Zusammenfassung kopieren."],
 ar:["الخطوات التالية","ملخص بلا كلمات مرور أو روابط خاصة أو سجلات خام.","اعرض الخطوات التالية وانسخها","تم نسخ الملخص.","انسخ الملخص المحدد."],
 ku:["Gavên din","Kurteyek bê şîfre, girêdanên taybet û tomarên xav.","Gavên din nîşan bide û kopî bike","Kurte hat kopîkirin.","Kurteya hilbijartî kopî bike."],
 es:["Próximos pasos","Un resumen sin contraseñas, enlaces privados ni registros sin procesar.","Mostrar y copiar próximos pasos","Resumen copiado.","Copie el resumen seleccionado."],
 "zh-CN":["后续操作","生成不含密码、私有链接和原始日志的摘要。","显示并复制后续操作","已复制摘要。","请复制选中的摘要。"],
 ja:["次の手順","パスワード、非公開リンク、生ログを含まない要約を作成します。","次の手順を表示してコピー","要約をコピーしました。","選択した要約をコピーしてください。"]
};
let lastInstallState="waiting", handoffCopyStatus=0;
el("handoff-copy").onclick=async()=>{
  const profile=pick()==="default"?"default":org()||reviewedDomain;
  const summary=JSON.stringify(buildSetupSummary(installTarget(),profile,lastInstallState,lastReadiness,pilotReview,harranSourceState),null,2);
  const output=el("handoff-output");
  output.value=summary; output.hidden=false;
  try{ await navigator.clipboard.writeText(summary); handoffCopyStatus=3; }
  catch{ output.focus(); output.select(); handoffCopyStatus=4; }
  translate();
};
const httpsHelpLabels={
 en:["Local HTTPS help","If you see a certificate warning, paste these instructions into your AI assistant.","Copy the HTTPS help command"],
 tr:["Yerel HTTPS yardımı","Sertifika uyarısı görürseniz bu yönergeyi Antigravity’ye veya kendi yapay zekânıza yapıştırın.","HTTPS yardım komutunu kopyala"],
 de:["Hilfe zu lokalem HTTPS","Bei einer Zertifikatswarnung diese Anleitung in Ihren KI-Assistenten einfügen.","HTTPS-Hilfe kopieren"],
 ar:["مساعدة HTTPS المحلية","عند ظهور تحذير الشهادة، الصق التعليمات في مساعدك.","نسخ تعليمات HTTPS"],
 ku:["Alîkariya HTTPS ya herêmî","Ger hişyariya sertîfîkayê hebe, rêwerzê li AI-ya xwe bizeliqîne.","Rêwerza HTTPS kopî bike"],
 es:["Ayuda con HTTPS local","Si aparece un aviso de certificado, pega las instrucciones en tu asistente de IA.","Copiar ayuda para HTTPS"],
 "zh-CN":["本地 HTTPS 帮助","若出现证书警告，请将说明粘贴到自己的 AI。","复制 HTTPS 说明"],
 ja:["ローカル HTTPS のヘルプ","証明書の警告が出たら、手順を 自分の AI に貼り付けてください。","HTTPS の手順をコピー"]
};
el("https-help-copy").onclick=async()=>{
  const output=el("https-help-output");
  output.value=buildLocalHttpsCommand(language()); output.hidden=false;
  const words=handoffLabels[language()]||handoffLabels.en;
  try{await navigator.clipboard.writeText(output.value);el("https-help-status").textContent=words[3];}
  catch{output.focus();output.select();el("https-help-status").textContent=words[4];}
};
const countryLabels={en:"Country",tr:"Ülke",de:"Land",ar:"البلد",ku:"Welat",es:"País","zh-CN":"国家",ja:"国"};
const org = () => document.querySelector("input[name=institution]:checked")?.value;
const language = () => el("language").value;
const orgWords = () => organizationLabels[language()] || organizationLabels.en;
const normalize = text => text.toLocaleLowerCase("tr").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/ı/g,"i");
const actions = () => institutionActions[language()] || institutionActions.en;
function syncProfile(){
  const remote=installTarget()==="remote";
  el("remote-setup").hidden=!remote;
  el("local-setup").hidden=remote;
  const other=pick()==="organizations";
  el("organizations").hidden=!other;
  el("default-domain").hidden=other;
  el("next").disabled=remote || !paired || (other ? !org() : pick()!=="default");
  el("next").textContent=other ? org()==="harran.edu.tr" ? (language()==="tr"?"Kullanıcı adı ve parola belirle":"Set username and password") : actions()[1] : guidedLocales[language()][1];
  refreshAICommand();
}
function renderCountries(defaultCountry){
  if(!countries.some(item=>item.id===selectedCountry))selectedCountry=defaultCountry;
  const field=el("country");
  field.replaceChildren(...countries.map(item=>new Option(item.name,item.id)));
  if(selectedCountry)field.value=selectedCountry;
  el("country-field").hidden=!countries.length;
  field.disabled=catalogState!=="ready";
}
function renderList() {
  const q=normalize(el("organization-search").value.trim());
  const list=el("organization-list");
  list.replaceChildren();
  const matched=institutions.filter(x=>(!selectedCountry||x.country===selectedCountry)&&normalize(x.domain+" "+x.name).includes(q));
  for(const item of matched) {
    const label=document.createElement("label");label.className="profile-option";
    const radio=document.createElement("input");radio.type="radio";radio.name="institution";radio.value=item.domain;radio.checked=item.domain===selectedInstitution;
    const domain=document.createElement("span");
    domain.textContent=item.name;
    if(item.description) {const info=document.createElement("small");info.textContent=item.domain+" · "+item.description;domain.append(info);}
    label.append(radio,domain);list.append(label);
  }
  showCatalogStatus();syncProfile();
}
function showCatalogStatus(){
  const i=catalogState==="loading"?2:catalogState==="failed"?4:
    catalogState==="ready"&&!el("organization-list").children.length?3:null;
  el("catalog-status").textContent=i===null?"":orgWords()[i];
}
function showReview(){
  const row=institutions.find(item=>item.domain===reviewedDomain);
  el("institution-name").textContent=row?.description ? row.name+" · "+row.domain : reviewedDomain || "";
}
const setupGuidance = {
  en:["How would you like to continue?","Continue on my own","Choose a profile below. NextSetup explains what needs to change on this computer before it starts. No modules start without your confirmation.","Continue with NextHumanAI ↗","Paste the public command into your AI. It asks for missing choices and requires your approval before making changes. Do not share the private setup link or your password."],
  tr:["Nasıl devam etmek istersiniz?","Kendim devam et","Aşağıdan profilinizi seçin. NextSetup, bu bilgisayarda gereken değişiklikleri başlamadan önce açıklar. Siz onay vermeden modüller başlamaz.","NextHumanAI ile devam et ↗","Komutu kendi yapay zekânıza yapıştırın. Eksik tercihleri sorar ve değişiklik yapmadan önce onayınızı ister. Özel kurulum bağlantısını veya parolanızı paylaşmayın."],
  de:["Wie möchten Sie fortfahren?","Selbst fortfahren","Profil unten auswählen. NextSetup erklärt lokale Änderungen vorab. Module starten erst nach Ihrer Zustimmung.","Mit NextHumanAI fortfahren ↗","Die KI prüft dieselben Voraussetzungen und benötigt Ihre Zustimmung. Geben Sie weder den privaten Link noch Ihr Passwort weiter."],
  ar:["كيف تريد المتابعة؟","المتابعة بنفسي","اختر ملفًا أدناه. يشرح NextSetup التغييرات المحلية قبل البدء. لن تبدأ الوحدات دون موافقتك.","المتابعة باستخدام NextHumanAI ↗","يتحقق الذكاء الاصطناعي من المتطلبات نفسها ويطلب موافقتك. لا تشارك رابط الإعداد الخاص أو كلمة المرور."],
  ku:["Hûn dixwazin çawa bidomînin?","Ez bi xwe bidomînim","Li jêr profîlek hilbijêrin. NextSetup guherînên herêmî berî destpêkê rave dike. Modul bêyî pejirandina we dest pê nakin.","Bi NextHumanAI bidomînin ↗","AI heman şertan kontrol dike û pejirandina we dixwaze. Girêdana taybet an şîfreya xwe parve nekin."],
  es:["¿Cómo desea continuar?","Continuar por mi cuenta","Seleccione un perfil. NextSetup explica los cambios locales antes de empezar. Ningún módulo se inicia sin su confirmación.","Continuar con NextHumanAI ↗","La IA comprueba los mismos requisitos y pide su aprobación. No comparta el enlace privado ni su contraseña."],
  "zh-CN":["如何继续？","自行继续","在下方选择配置。NextSetup 会先说明本机需要的更改。未经确认，不会启动模块。","使用 NextHumanAI 继续 ↗","AI 会检查相同的前提条件，并在更改前征求您的同意。请勿分享私有安装链接或密码。"],
  ja:["どの方法で続行しますか？","自分で続ける","下からプロファイルを選んでください。NextSetup は開始前に本機で必要な変更を説明します。承認なしでモジュールは起動しません。","NextHumanAI で続行 ↗","AI は同じ要件を確認し、変更前に承認を求めます。非公開のセットアップリンクやパスワードを共有しないでください。"]
};
const aiCopyLabels = {
  en:["Copy the NextHumanAI command","Command copied. Paste it into your AI chat.","Copy the selected command."],
  tr:["NextHumanAI komutunu kopyala","Komut kopyalandı. Yapay zekâ sohbetinize yapıştırın.","Seçili komutu kopyalayın."],
  de:["NextHumanAI-Befehl kopieren","Befehl kopiert. Im KI-Chat einfügen.","Markierten Befehl kopieren."],
  ar:["انسخ أمر NextHumanAI","تم نسخ الأمر. ألصقه في محادثة مساعدك.","انسخ الأمر المحدد."],
  ku:["Fermana NextHumanAI kopî bike","Ferman hat kopîkirin. Di axaftina AI de bizeliqîne.","Fermana hilbijartî kopî bike."],
  es:["Copiar el comando de NextHumanAI","Comando copiado. Péguelo en el chat de su IA.","Copie el comando seleccionado."],
  "zh-CN":["复制 NextHumanAI 命令","已复制命令。请粘贴到 AI 聊天中。","请复制选中的命令。"],
  ja:["NextHumanAI コマンドをコピー","コマンドをコピーしました。AI チャットに貼り付けてください。","選択されたコマンドをコピーしてください。"]
};
let aiCopyState=0, currentAICommand="";
function refreshAICommand(){
  const other=pick()==="organizations";
  const publicInstitution=other && institutions.find(row=>row.domain===org())?.domain;
  const updated=buildAISetupCommand({target:installTarget(),language:language(),profile:other?"institution":"default",
    country:other && countries.some(row=>row.id===selectedCountry)?selectedCountry:null,
    publicInstitution,step:currentStep,state:other&&publicInstitution==="harran.edu.tr"&&harranSourceState!=="waiting"?harranSourceState:lastInstallState,customDomainChosen:el("domain").value.trim().length>0});
  if(updated!==currentAICommand) {
    currentAICommand=updated;
    const field=el("setup-ai-url");
    if(!field.hidden)field.value=updated;
    aiCopyState=0;
    el("setup-ai-status").textContent="";
  }
}
el("domain").addEventListener("input",()=>{refreshAICommand();saveDraft("profile");});
el("setup-ai-copy").onclick=async()=>{
  refreshAICommand();
  const command=currentAICommand;
  const field=el("setup-ai-url");
  field.value=command; field.hidden=false;
  try{
    await navigator.clipboard.writeText(command);
    aiCopyState=1;
  } catch {
    aiCopyState=2;
    field.focus(); field.select();
  }
  translate();
};
const institutionNextHelp={
  en:{NEXTCONFIG_UNAVAILABLE:"Sign in to GitHub CLI on this computer using an account that can read NextConfig, then return to profiles and select Harran again. Do not paste access tokens here.", PACKAGE_MISSING:"No local change is needed. Wait until the reviewed Harran package is published; retrying or editing DNS will not fix this.",PACKAGE_INVALID:"No services started. Ask the release maintainer to correct the package before retrying.",PACKAGE_INCOMPLETE:"No services started. Missing images must be published in GitHub first.",RUNTIME_NOT_VERIFIED:"Wait for the verified installation release. Keep the existing Docker services and network settings unchanged."},
  tr:{NEXTCONFIG_UNAVAILABLE:"Bu bilgisayarda NextConfig okuma yetkisi olan hesabınızla GitHub CLI’da oturum açın. Ardından profil seçimine dönüp Harran’ı yeniden seçin. Erişim anahtarını buraya yapıştırmayın.",PACKAGE_MISSING:"Bilgisayarınızda değişiklik gerekmiyor. Doğrulanmış Harran paketi yayımlanana kadar bekleyin; DNS değiştirmek veya tekrar denemek bu eksiği gidermez.",PACKAGE_INVALID:"Hiçbir servis başlamadı. Yeniden denemeden önce paket sorumlusunun paketi düzeltmesi gerekiyor.",PACKAGE_INCOMPLETE:"Hiçbir servis başlamadı. Eksik imajlar önce GitHub’da yayımlanmalı.",RUNTIME_NOT_VERIFIED:"Doğrulanmış kurulumu bekleyin. Mevcut Docker servislerini veya ağ ayarlarını değiştirmeyin."}
};
let lastReadiness=null, harranSourceState="waiting", harranSourceEnabled=false, harranProgress=null;
const harranSourceLabels={
 en:{ready:"Development only: start fresh local Harran services from reviewed code. Existing services are not replaced.",start:"Set username and password",monitor:"Open NextMonitor",running:"Preparing and testing local services…",port_occupied:"An existing service is using local port 80 or 443. Nothing was replaced.",local_hosts_required:"Point the Harran portal and identity names to this computer, then restart the wizard.",browser_review_pending:"Core services responded. Now verify sign-in and NextMonitor in your browser.",failed:"The source installation did not complete. Existing services were not replaced."},
 tr:{ready:"Yalnızca geliştirme: incelenmiş kaynak koddan temiz Harran kurulumu. Mevcut servisler değiştirilmez.",start:"Kullanıcı adı ve parola belirle",monitor:"NextMonitor’u aç",running:"Yerel servisler hazırlanıyor ve doğrulanıyor…",port_occupied:"Yerel 80 veya 443 portu kullanımda. Mevcut servis değiştirilmedi.",local_hosts_required:"Harran portal ve giriş adreslerini bu bilgisayara eşleyip sihirbazı yeniden başlatın.",browser_review_pending:"Çekirdek servisler yanıt verdi. Tarayıcıda girişi ve NextMonitor’u doğrulayın.",failed:"Kaynak kurulumu tamamlanmadı. Mevcut servisler değiştirilmedi."}
};
function renderHarranSource(){
 const words=harranSourceLabels[language()]||harranSourceLabels.en;
 const active=harranSourceEnabled&&reviewedDomain==="harran.edu.tr"&&installTarget()==="local";
 el("harran-source-start").hidden=!active||harranSourceState!=="waiting";
 el("institution-back").disabled=harranSourceState==="running";
 el("harran-source-start").disabled=harranSourceState!=="waiting";
 el("harran-source-start").textContent=words.start;
 const tr=language()==="tr";
 const phaseText={config_source:tr?"NextConfig ayarları GitHub’dan indiriliyor.":"Downloading NextConfig settings from GitHub.",
  design_source:tr?"NextDesign kaynakları GitHub’dan indiriliyor.":"Downloading NextDesign sources from GitHub.",
  configure:tr?"Yerel adresler, portlar ve Docker yapılandırması kontrol ediliyor.":"Checking local addresses, ports and Docker configuration.",
  verify:tr?"NextLife, NextID, NextNotify ve modül listesi doğrulanıyor.":"Checking NextLife, NextID, NextNotify and the module list."};
 const match=/^(build|start)_(NextLog|NextRole|NextID|NextNotify|NextLife)$/.exec(harranProgress||"");
 const work=match?match[2]+(tr?(match[1]==="build"?" derleniyor.":" başlatılıyor."):(match[1]==="build"?" is building.":" is starting.")):phaseText[harranProgress];
 const result=words[harranSourceState]||words.ready;
 el("harran-source-status").textContent=active?(harranSourceState==="running"&&work?work:harranSourceState==="failed"&&work?
   result+" "+(tr?"Durduğu aşama: ":"Failed step: ")+work:result):"";
 el("harran-source-links").hidden=!active||harranSourceState!=="browser_review_pending";
 el("harran-source-monitor").hidden=!active||harranSourceState!=="browser_review_pending";
 el("harran-source-monitor").textContent=words.monitor;
}
const installPlanText={
 en:["Module plan","Checking the selected profile…","The module plan could not be loaded.","Limited preview only. Required modules marked unavailable will not start.","Review only: this wizard cannot start services for this target/profile.","Required","Optional","I approve starting only the available modules shown above. This is not a complete installation."],
 tr:["Modül planı","Seçilen profil kontrol ediliyor…","Modül planı yüklenemedi.","Yalnızca sınırlı önizleme. Kullanılamıyor olarak işaretlenen zorunlu modüller başlatılmayacak.","Yalnızca inceleme: Bu sihirbaz bu hedef veya profil için servis başlatmaz.","Zorunlu","İsteğe bağlı","Yalnızca yukarıda kullanılabilir görünen modüllerin başlatılmasını onaylıyorum. Bu tam kurulum değildir."],
 de:["Modulplan","Das gewählte Profil wird geprüft…","Der Modulplan konnte nicht geladen werden.","Nur begrenzte Vorschau. Nicht verfügbare Pflichtmodule werden nicht gestartet.","Nur Überprüfung: Für dieses Ziel oder Profil werden keine Dienste gestartet.","Pflicht","Optional","Ich bestätige nur den Start der angezeigten verfügbaren Module. Dies ist keine vollständige Installation."],
 ar:["خطة الوحدات","جارٍ التحقق من الملف المحدد…","تعذر تحميل خطة الوحدات.","معاينة محدودة فقط. لن تُشغَّل الوحدات المطلوبة غير المتوفرة.","للمراجعة فقط: لن يبدأ المعالج خدمات لهذا الهدف أو الملف.","مطلوب","اختياري","أوافق على بدء الوحدات المتوفرة المعروضة فقط. هذا ليس تثبيتًا كاملًا."],
 ku:["Plana modulan","Profîla hilbijartî tê kontrolkirin…","Plana modulan nehat barkirin.","Tenê pêşdîtina sînorkirî. Modulên pêwîst ên ne amade nayên destpêkirin.","Tenê ji bo kontrolê: ji bo vê armancê an profîlê xizmet nayên destpêkirin.","Pêwîst","Vebijarkî","Ez tenê destpêkirina modulên amade yên li jor dipejirînim. Ev sazkirina temam nîne."],
 es:["Plan de módulos","Comprobando el perfil seleccionado…","No se pudo cargar el plan de módulos.","Vista previa limitada. Los módulos obligatorios no disponibles no se iniciarán.","Solo revisión: el asistente no iniciará servicios para este destino o perfil.","Obligatorio","Opcional","Apruebo iniciar solo los módulos disponibles que se muestran arriba. No es una instalación completa."],
 "zh-CN":["模块计划","正在检查所选配置…","无法加载模块计划。","仅限预览。不可用的必需模块不会启动。","仅供审阅：向导不会为此目标或配置启动服务。","必需","可选","我仅批准启动上方列出的可用模块。这不是完整安装。"],
 ja:["モジュール計画","選択したプロファイルを確認しています…","モジュール計画を読み込めませんでした。","限定プレビューです。利用できない必須モジュールは起動しません。","確認のみ：この対象やプロファイルのサービスは起動しません。","必須","任意","上に表示された利用可能なモジュールのみの起動を承認します。完全なインストールではありません。"]
};
const planReasons={
 en:{BUNDLED_GATEWAY:"Included with the gateway; not a separate service.",VERIFIED_PREVIEW_BASELINE:"Included in this preview; prerequisites still apply.",UNMAPPED_NAME:"Not mapped to a verified catalog or installer entry.",REMOTE_FROM_HOST:"This local wizard does not run remote installations.",HARRAN_PREVIEW_UNAVAILABLE:"The reviewed local Harran source preview is unavailable here.",REFERENCE_PROFILE:"This institution profile is review-only.",REFERENCE_MODULE:"Reference or workspace; no service in this runner.",NOT_IN_REVIEWED_RUNNER:"This profile has no reviewed install integration for this module.",NO_REVIEWED_INSTALL_PATH:"No reviewed installation path for this profile."},
 tr:{BUNDLED_GATEWAY:"Ağ geçidiyle birlikte gelir; ayrı servis değildir.",VERIFIED_PREVIEW_BASELINE:"Bu önizlemeye dahildir; önkoşullar geçerlidir.",UNMAPPED_NAME:"Doğrulanmış katalog veya kurucu kaydıyla eşleşmedi.",REMOTE_FROM_HOST:"Bu yerel sihirbaz uzak kurulum çalıştırmaz.",HARRAN_PREVIEW_UNAVAILABLE:"İncelenmiş yerel Harran kaynak önizlemesi burada kullanılamıyor.",REFERENCE_PROFILE:"Bu kurum profili yalnızca inceleme içindir.",REFERENCE_MODULE:"Başvuru kaydı veya çalışma alanı; bu kurucuda servis yok.",NOT_IN_REVIEWED_RUNNER:"Bu profilin kurucusunda bu modül için incelenmiş entegrasyon yok.",NO_REVIEWED_INSTALL_PATH:"Bu profil için incelenmiş kurulum yolu yok."}
};
let modulePlan=null, modulePlanKey=null, modulePlanRequest=0, modulePlanError=false;
function modulePlanScope(){
 const target=installTarget()||"local";
 return [target,pick()==="organizations"?(org()||"unselected.invalid"):"default"];
}
function renderModulePlan(){
 const words=installPlanText[language()]||installPlanText.en;
 const reason=planReasons[language()]||planReasons.en;
 el("module-plan").hidden=!paired||currentStep>1;
 el("module-plan-title").textContent=words[0];
 el("accept-module-preview-label").textContent=words[7];
 el("module-plan-status").textContent=modulePlanError?words[2]:!modulePlan?words[1]:modulePlan.canStart?words[3]:words[4];
 const list=el("module-plan-list");
 list.replaceChildren();
 for(const row of modulePlan?.modules||[]){
  const item=document.createElement("li"), label=document.createElement("label");
  const toggle=document.createElement("input"), note=document.createElement("small");
  toggle.type="checkbox";toggle.checked=row.defaultOn;toggle.disabled=row.locked;
  toggle.dataset.module=row.id;
  toggle.addEventListener("change",()=>{el("accept-module-preview").checked=false;updateModuleStart();});
  label.append(toggle, document.createTextNode(" "+row.id+(row.required?" · "+words[5]:" · "+words[6])));
  note.textContent=reason[row.reason]||planReasons.en[row.reason];
  item.append(label,note);list.append(item);
 }
 updateModuleStart();
}
function updateModuleStart(){
 el("start").disabled=progressing||!modulePlan?.canStart||!el("accept-module-preview").checked;
}
function refreshModulePlan(force=false){
 if(!paired)return;
 const [target,profile]=modulePlanScope(), key=target+"|"+profile;
 if(!force&&key===modulePlanKey){renderModulePlan();return;}
 modulePlanKey=key;modulePlan=null;modulePlanError=false;
 el("accept-module-preview").checked=false;
 renderModulePlan();
 const request=++modulePlanRequest;
 json("/api/module-plan?"+new URLSearchParams({target,profile})).then(result=>{
  if(request!==modulePlanRequest)return;
  if(result.target!==target||result.profile!==profile||!Array.isArray(result.modules))throw new Error("Invalid plan");
  modulePlan=result;renderModulePlan();
 }).catch(()=>{
  if(request!==modulePlanRequest)return;
  modulePlanError=true;modulePlanKey=null;renderModulePlan();
 });
}
function approvedModulePlan(){
 if(!modulePlan?.canStart||!el("accept-module-preview").checked)return null;
 return {revision:modulePlan.revision,selected:[...el("module-plan-list").querySelectorAll("input:checked")].map(i=>i.dataset.module),acceptLimitedPreview:true};
}
el("accept-module-preview").addEventListener("change",updateModuleStart);
const harranSelected=()=>pick()==="organizations"&&reviewedDomain==="harran.edu.tr"&&installTarget()==="local";
function openCredentials(host){
 el("chosen-domain").textContent=host;
 el("profile").hidden=true;el("institution-review").hidden=true;
 el("credentials").hidden=false;saveDraft("credentials");step(1);refreshModulePlan(true);el("username").focus();
}
el("harran-source-start").onclick=()=>{
 if(harranSourceEnabled&&harranSelected()&&harranSourceState==="waiting")openCredentials("nextlife.harran.edu.tr");
};
function pollHarranSource(){
 const poll=async()=>{
  try{
   const result=await json("/api/institution-preflight?profile=harran.edu.tr");
   harranSourceState=result.harranSourceState||"failed";harranProgress=result.harranProgress||null;renderHarranSource();refreshAICommand();
   if(harranSourceState==="running")setTimeout(poll,3000);
  }catch{harranSourceState="failed";renderHarranSource();refreshAICommand();}
 };
 setTimeout(poll,3000);
}
function renderInstitutionReadiness(){
  renderHarranSource();
  el("institution-note").hidden=reviewedDomain==="harran.edu.tr";
  if(!lastReadiness)return;
  const lang=language(), messages=readinessMessages[lang] || readinessMessages.en;
  el("institution-readiness").textContent=lastReadiness==="LOCAL_SOURCE_PREVIEW"?"":messages[lastReadiness] || messages.PACKAGE_INVALID;
  el("institution-next-help").textContent=(institutionNextHelp[lang]||institutionNextHelp.en)[lastReadiness] || "";
}
const readinessMessages = {
  en: {
    CHECKING: "Checking the private NextConfig release…",
    REFERENCE_ONLY: "This institution is listed for reference only.",
    NEXTCONFIG_UNAVAILABLE: "NextConfig could not be read. Check your GitHub sign-in and repository access.",
    PACKAGE_MISSING: "NextConfig is accessible, but the Harran installation package is missing.",
    PACKAGE_INVALID: "The Harran package could not be validated.",
    PACKAGE_INCOMPLETE: "The Harran package does not list all mandatory images.",
    RUNTIME_NOT_VERIFIED: "The image list is present, but the runnable Harran package is not yet verified."
  },
  tr: {
    CHECKING: "Özel NextConfig kurulum paketi kontrol ediliyor…",
    REFERENCE_ONLY: "Bu kurum yalnızca katalog örneği olarak listeleniyor.",
    NEXTCONFIG_UNAVAILABLE: "NextConfig okunamadı. GitHub oturumunuzu ve depo erişiminizi kontrol edin.",
    PACKAGE_MISSING: "NextConfig erişilebilir ama Harran kurulum paketi eksik.",
    PACKAGE_INVALID: "Harran kurulum paketi doğrulanamadı.",
    PACKAGE_INCOMPLETE: "Harran paketinde zorunlu imajların tamamı listelenmiyor.",
    RUNTIME_NOT_VERIFIED: "İmaj listesi var, ancak çalışır Harran paketi henüz doğrulanmadı."
  }
};
let readinessRequest=0;
async function checkInstitution(profile,advance=false){
  const request=++readinessRequest;
  const show = key => {
    if(request===readinessRequest && profile===reviewedDomain) {
      lastReadiness=key;
      renderInstitutionReadiness();
    }
  };
  show("CHECKING");
  try {
    const result=await json("/api/institution-preflight?profile="+encodeURIComponent(profile));
    if(request===readinessRequest&&profile===reviewedDomain){
      harranSourceEnabled=result.canStart===true&&result.readiness==="LOCAL_SOURCE_PREVIEW";
      harranSourceState=result.harranSourceState||"waiting";harranProgress=result.harranProgress||null;
      show(result.readiness);
      if(advance&&harranSourceEnabled&&profile==="harran.edu.tr"&&harranSourceState==="waiting"&&installTarget()==="local"){
        openCredentials("nextlife.harran.edu.tr");
      }
    }
  }
  catch { show("NEXTCONFIG_UNAVAILABLE"); }
}
async function loadCatalog(){
  const locale=language();
  if (!paired || (catalogLocale===locale && (catalogState==="loading" || catalogState==="ready"))) return;
  const request=++catalogRequest;
  institutions=[];catalogLocale=locale;catalogState="loading";el("country").disabled=true;renderList();
  try {
    const result=await json("/api/profiles?locale="+encodeURIComponent(locale));
    if(request!==catalogRequest) return;
    if(result.locale!==locale) throw new Error();
    institutions=result.profiles;countries=result.countries;catalogState="ready";renderCountries(result.defaultCountry);renderList();showReview();
  } catch {
    if(request===catalogRequest){catalogState="failed";renderList();}
  }
}
el("setup-target").addEventListener("change",()=>{
 syncProfile();el("https-local-help").hidden=installTarget()!=="local";saveDraft("profile");refreshModulePlan();
});
el("profile-options").addEventListener("change",event=>{
  if(event.target.name==="institution")selectedInstitution=event.target.value;
  syncProfile();saveDraft("profile");refreshModulePlan();
  if(event.target.name==="install-profile"&&pick()==="organizations")loadCatalog();
});
el("country").addEventListener("change",()=>{
  selectedCountry=el("country").value;
  selectedInstitution=null;
  el("organization-search").value="";
  renderList();saveDraft("profile");refreshModulePlan();
});
el("organization-search").addEventListener("input",()=>renderList());
const headers = {Authorization:"Bearer "+token};
let progressing = false, landingTab = null;
const labelIds=["language-label","next","username-label","password-label","repeat-label","suggest","start","landing-link","yes","no","backup-label"];
let currentStep=0, currentNotice=null;
function notice(index){currentNotice=index;translate();}
const remoteLabels={
 en:["Remote Linux installation","Run NextLife Default on an authorized Linux server over SSH. This wizard does not connect to your server. Remote Harran installation has not been verified.","Open Linux installation guide ↗"],
 tr:["Uzak Linux sunucusuna kurulum","NextLife Default’u erişim yetkiniz olan bir Linux sunucusunda SSH üzerinden kurabilirsiniz. Bu sihirbaz sunucuya bağlanmaz. Harran’ın uzak kurulumu doğrulanmadı.","Linux sunucusu kurulum rehberini aç ↗"],
 de:["Installation auf einem Linux-Server","NextLife Default über SSH auf einem autorisierten Linux-Server installieren. Dieser Assistent stellt keine Verbindung her. Harran wurde nicht auf einem entfernten Server geprüft.","Linux-Installationsanleitung öffnen ↗"],
 ar:["التثبيت على خادم Linux","ثبّت NextLife Default عبر SSH على خادم مصرح به. لا يتصل هذا المعالج بالخادم. لم يتم التحقق من تثبيت حران عن بُعد.","افتح دليل تثبيت Linux ↗"],
 ku:["Sazkirin li servera Linux","NextLife Default bi SSH li servera Linux a destûrdar saz bike. Ev rêber bi serverê ve girê nade. Sazkirina Harran a dûr nehatiye piştrastkirin.","Rêbera sazkirina Linux veke ↗"],
 es:["Instalación en un servidor Linux","Instala NextLife Default por SSH en un servidor autorizado. Este asistente no se conecta al servidor. La instalación remota de Harran no se ha verificado.","Abrir guía de instalación en Linux ↗"],
 "zh-CN":["在远程 Linux 服务器上安装","通过 SSH 在获授权的 Linux 服务器上安装 NextLife Default。此向导不会连接服务器。Harran 的远程安装尚未验证。","打开 Linux 安装指南 ↗"],
 ja:["リモート Linux サーバーへのインストール","許可された Linux サーバーで SSH を使い NextLife Default をインストールします。このウィザードはサーバーに接続しません。Harran のリモートインストールは未検証です。","Linux インストールガイドを開く ↗"]
};
function translate(){
  const lang=el("language").value, words=guidedLocales[lang] || guidedLocales.en;
  el("https-local-help").hidden=installTarget()!=="local";
  const help=setupGuidance[lang]||setupGuidance.en;
  ["https-help-title","https-help-note","https-help-copy"].forEach((id,i)=>{el(id).textContent=(httpsHelpLabels[lang]||httpsHelpLabels.en)[i];});
  if (!el("https-help-output").hidden) el("https-help-output").value=buildLocalHttpsCommand(lang);
  const handoff=handoffLabels[lang]||handoffLabels.en;
  ["handoff-title","handoff-help","handoff-copy"].forEach((id,index)=>{el(id).textContent=handoff[index];});
  el("handoff-status").textContent=handoffCopyStatus?handoff[handoffCopyStatus]:"";
  ["target-title","target-local-title","target-remote-title","target-remote-heading","target-remote-scope","target-remote-access","target-remote-docker","target-remote-network"].forEach((id,index)=>{el(id).textContent=(targetLabels[lang]||targetLabels.en)[index];});
  ["target-remote-heading","target-remote-scope","remote-guide"].forEach((id,i)=>{el(id).textContent=(remoteLabels[lang]||remoteLabels.en)[i];});
  ["setup-path-title","setup-self-title","setup-self-help","setup-ai-link","setup-ai-help"].forEach((id,index)=>{el(id).textContent=help[index];});
  el("setup-ai-copy-label").textContent=(aiCopyLabels[lang]||aiCopyLabels.en)[0];
  el("setup-ai-status").textContent=aiCopyState?(aiCopyLabels[lang]||aiCopyLabels.en)[aiCopyState]:"";
  renderInstitutionReadiness();
  document.documentElement.lang=lang;
  document.documentElement.dir=lang==="ar"?"rtl":"ltr";
  labelIds.forEach((id,i)=>{el(id).textContent=words[i]});
  el("profile-legend").textContent=(guidedProfiles[lang]||guidedProfiles.en)[0];
  ["organizations-label","search-label","institution-title","institution-note","institution-back","credentials-back"].forEach((id,i)=>{
    el(id).textContent=orgWords()[[0,1,6,7,8,8][i]];
  });
  el("organizations-label").textContent=actions()[0];
  el("country-label").textContent=countryLabels[lang]||countryLabels.en;
  if(catalogState==="ready" && catalogLocale===lang)renderList(); else {showCatalogStatus();syncProfile();}
  el("domain-label").textContent=domainNames[lang] || domainNames.en;
  showPasswordTools();
  renderProgress();
  el("preview-address-note").textContent=(previewAddressNotes[lang]||previewAddressNotes.en)+" nextlife."+chosenDomain();
  el("language").setAttribute("aria-label",words[0]);
  for (const [index,id] of ["intro","local-warning","approval-help"].entries()) el(id).textContent=words[16+index];
  if(currentNotice!==null) el("status").textContent=(guidedMessages[lang]||guidedMessages.en)[currentNotice];
  updateStepHeading();
  renderFinalReview();
  renderModulePlan();
}
el("language").onchange=()=>{translate();if(pick()==="organizations")loadCatalog();saveDraft(!el("credentials").hidden?"credentials":!el("institution-review").hidden?"institution":"profile");};
function step(number){currentStep=number;translate();}
async function json(path, body) {
  const response=await fetch(path, body === undefined ? {headers} : {
    method:"POST",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify(body)
  });
  if (!response.ok) throw new Error();
  return response.json();
}
const domainNames={en:"Domain name",tr:"Alan adı",de:"Domainname",ar:"\u0627\u0644\u0646\u0637\u0627\u0642",ku:"Navê domainê",es:"Dominio","zh-CN":"\u57df\u540d",ja:"\u30c9\u30e1\u30a4\u30f3"};
const previewAddressNotes={
  en:"Local preview only. DNS has not been verified for",
  tr:"Bu yalnızca yerel önizlemedir. DNS doğrulanmadı:",
  de:"Nur lokale Vorschau. DNS wurde nicht geprüft für",
  ar:"معاينة محلية فقط. لم يتم التحقق من DNS للنطاق",
  ku:"Tenê pêşdîtina herêmî. DNS nehatiye piştrastkirin ji bo",
  es:"Solo vista previa local. No se ha verificado el DNS de",
  "zh-CN":"仅为本地预览，尚未验证以下域名的 DNS：",
  ja:"ローカルプレビューのみ。次のドメインの DNS は未確認です："
};
const domainInput=el("domain");
const chosenDomain=()=>domainInput.value.trim().toLowerCase() || "muratdelen.com";
el("next").onclick=()=>{
  if(!paired || installTarget()!=="local") return;
  if(pick()==="organizations" && org()) {
    reviewedDomain=org();showReview();el("profile").hidden=true;el("institution-review").hidden=false;saveDraft("institution");checkInstitution(reviewedDomain,true);return;
  }
  if(pick()!=="default") return;
  if(!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}$/.test(chosenDomain())) {
    domainInput.setCustomValidity("Invalid domain");domainInput.reportValidity();domainInput.setCustomValidity("");return;
  }
  openCredentials("nextlife."+chosenDomain());
};
el("institution-back").onclick=()=>{readinessRequest++;el("institution-review").hidden=true;el("profile").hidden=false;saveDraft("profile");};
el("credentials-back").onclick=()=>{
 if(progressing)return;
 el("password").value=el("repeat").value="";
 el("credentials").hidden=true;
 el("profile").hidden=harranSelected();
 el("institution-review").hidden=!harranSelected();
 saveDraft(harranSelected()?"institution":"profile");step(0);
};
const passwordTools = {
  en:["Show password","Hide password","Copy password","Password copied to the clipboard.","Could not copy. Show the password and copy it manually."],
  tr:["Parolayı göster","Parolayı gizle","Parolayı kopyala","Parola panoya kopyalandı.","Kopyalanamadı. Parolayı gösterip elle kopyalayabilirsiniz."],
  de:["Passwort anzeigen","Passwort verbergen","Passwort kopieren","Passwort in die Zwischenablage kopiert.","Kopieren fehlgeschlagen. Zeigen Sie das Passwort an und kopieren Sie es manuell."],
  ar:["إظهار كلمة المرور","إخفاء كلمة المرور","نسخ كلمة المرور","نُسخت كلمة المرور إلى الحافظة.","تعذر النسخ. أظهر كلمة المرور وانسخها يدويًا."],
  ku:["Şîfreyê nîşan bide","Şîfreyê veşêre","Şîfreyê kopî bike","Şîfre li panoyê hat kopîkirin.","Kopî nebû. Şîfreyê nîşan bide û bi destan kopî bike."],
  es:["Mostrar contraseña","Ocultar contraseña","Copiar contraseña","Contraseña copiada al portapapeles.","No se pudo copiar. Muestra la contraseña y cópiala manualmente."],
  "zh-CN":["显示密码","隐藏密码","复制密码","密码已复制到剪贴板。","无法复制。请显示密码并手动复制。"],
  ja:["パスワードを表示","パスワードを隠す","パスワードをコピー","パスワードをクリップボードにコピーしました。","コピーできませんでした。パスワードを表示して手動でコピーしてください。"]
};
let passwordFeedback=null, copyRequest=0;
function showPasswordTools(){
  const words=passwordTools[language()]||passwordTools.en;
  el("toggle-password").textContent=words[el("password").type==="password"?0:1];
  el("copy-password").textContent=words[2];
  el("copy-password").disabled=!el("password").value;
  el("password-feedback").textContent=passwordFeedback===null?"":words[passwordFeedback];
}
function setPasswordVisible(visible){
  el("password").type=visible?"text":"password";
  showPasswordTools();
}
async function copyPassword(){
  const password=el("password").value, request=++copyRequest;
  if(!password)return;
  let result;
  try {await navigator.clipboard.writeText(password);result=3;}
  catch {result=4;}
  if(request===copyRequest && el("password").value===password){
    passwordFeedback=result;showPasswordTools();
  }
}
el("toggle-password").onclick=()=>setPasswordVisible(el("password").type==="password");
el("copy-password").onclick=copyPassword;
el("password").addEventListener("input",()=>{copyRequest++;passwordFeedback=null;showPasswordTools();});
el("suggest").onclick=()=>{
  const bytes = crypto.getRandomValues(new Uint8Array(24));
  const value = "Aa9!" + Array.from(bytes,b=>b.toString(16).padStart(2,"0")).join("");
  el("password").value=el("repeat").value=value;
  passwordFeedback=null;
  setPasswordVisible(true);
  copyPassword();
};
function download(username,password) {
  const url=URL.createObjectURL(new Blob(["Username: "+username+"\nPassword: "+password+"\n"],{type:"text/plain"}));
  const a=document.createElement("a");
  a.href=url;a.download="nextlife-admin.txt";document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30_000);
}
function reserveLandingTab(){
  try {
    landingTab=window.open("about:blank","_blank");
    if(!landingTab) return;
    landingTab.opener=null;
    landingTab.document.documentElement.lang=language();
    landingTab.document.title="NextLife";
    landingTab.document.body.textContent=(guidedMessages[language()]||guidedMessages.en)[2];
  }catch{landingTab=null;}
}
function finishLandingTab(opened){
  const pending=landingTab;
  landingTab=null;
  try {
    if(!pending || pending.closed || pending.location.href!=="about:blank")return;
    if(opened)pending.location.replace(el("landing-link").href);
    else pending.close();
  }catch{/* Browser restrictions leave the manual link available. */}
}
el("account").onsubmit=async(event)=>{
  event.preventDefault();
  if (!paired || progressing) return;
  const username=el("username").value, password=el("password").value;
  if (password!==el("repeat").value) {notice(0);return;}
  const modulePlan=approvedModulePlan();
  if(!modulePlan)return;
  progressing=true;el("start").disabled=true;
  const harran=harranSelected();
  if(!harran)reserveLandingTab();
  try {
    if(harran){
      await json("/api/start-harran-source",{profile:"harran.edu.tr",approved:true,username,password,modulePlan});
    }else{
      await json("/api/start",{domain:chosenDomain(),username,password,modulePlan});
    }
    if (el("backup").checked) download(username,password);
    el("password").value=el("repeat").value="";
    copyRequest++;passwordFeedback=null;setPasswordVisible(false);
    el("credentials").hidden=true;
    if(harran){
      harranSourceState="running";
      el("institution-review").hidden=false;
      step(2);renderHarranSource();pollHarranSource();
    }else{
      step(2);await poll();
    }
  }catch{
    finishLandingTab(false);
    progressing=false;refreshModulePlan(true);
    notice(1);
  }
};
const progressText={
  en:["Required modules","NextSetup downloads the images, starts the services and checks the local connection. No action is needed while this runs.","Preparing","Checking cached images; downloading missing images from GitHub and Docker Hub","Starting Docker services","Running local checks","Waiting","Downloading","Downloaded","Starting","Ready","Error","Checking","Passed","Local checks","NextLife HTTPS","NextID sign-in endpoint","Browser sign-in and DNS are not tested here.","Installation paused before completion."],
  tr:["Zorunlu modüller","NextSetup imajları indirir, servisleri başlatır ve yerel bağlantıyı doğrular. Bu sırada bir işlem yapmanız gerekmez.","Hazırlanıyor","Yerel imajlar kontrol ediliyor; eksikler GitHub ve Docker Hub’dan indiriliyor","Docker servisleri başlatılıyor","Yerel testler yapılıyor","Bekliyor","İndiriliyor","İndirildi","Başlatılıyor","Hazır","Hata","Kontrol ediliyor","Geçti","Yerel doğrulamalar","NextLife HTTPS","NextID giriş adresi","Tarayıcıdan oturum açma ve DNS bu adımda sınanmaz.","Kurulum tamamlanmadan durdu."],
  de:["Erforderliche Module","NextSetup lädt Images, startet Dienste und prüft die lokale Verbindung.","Vorbereitung","Download von GitHub und Docker Hub","Docker-Dienste werden gestartet","Lokale Prüfungen laufen","Wartet","Wird geladen","Heruntergeladen","Startet","Bereit","Fehler","Wird geprüft","Bestanden","Lokale Prüfungen","NextLife HTTPS","NextID-Anmeldeadresse","Browser-Anmeldung und DNS werden hier nicht geprüft.","Installation vor Abschluss gestoppt."],
  ar:["الوحدات المطلوبة","ينزّل NextSetup الصور ويشغّل الخدمات ويتحقق من الاتصال المحلي.","جارٍ التحضير","تنزيل من GitHub وDocker Hub","تشغيل خدمات Docker","إجراء الفحوص المحلية","في الانتظار","جارٍ التنزيل","تم التنزيل","جارٍ التشغيل","جاهز","خطأ","جارٍ التحقق","نجح","الفحوص المحلية","NextLife HTTPS","عنوان تسجيل الدخول في NextID","لا يتم هنا اختبار تسجيل الدخول عبر المتصفح أو DNS.","توقف التثبيت قبل اكتماله."],
  ku:["Modulên pêwîst","NextSetup wêneyan dadixe, xizmetan dide destpêkirin û girêdana herêmî kontrol dike.","Amadekirin","Daxistin ji GitHub û Docker Hub","Xizmetên Docker dest pê dikin","Kontrolên herêmî tên kirin","Li bendê","Tê daxistin","Hat daxistin","Dest pê dike","Amade","Çewtî","Tê kontrolkirin","Derbas bû","Kontrolên herêmî","NextLife HTTPS","Navnîşana têketina NextID","Têketina gerokê û DNS li vir nayên ceribandin.","Sazkirin berî temambûnê rawestiya."],
  es:["Módulos requeridos","NextSetup descarga las imágenes, inicia los servicios y verifica la conexión local.","Preparando","Descargando de GitHub y Docker Hub","Iniciando servicios Docker","Ejecutando comprobaciones locales","En espera","Descargando","Descargado","Iniciando","Listo","Error","Comprobando","Correcto","Comprobaciones locales","NextLife HTTPS","Dirección de inicio de sesión de NextID","El inicio de sesión en el navegador y el DNS no se comprueban aquí.","La instalación se detuvo antes de completarse."],
  "zh-CN":["必需模块","NextSetup 会下载镜像、启动服务并检查本地连接。","正在准备","正在从 GitHub 和 Docker Hub 下载","正在启动 Docker 服务","正在进行本地检查","等待中","正在下载","已下载","正在启动","已就绪","错误","正在检查","已通过","本地检查","NextLife HTTPS","NextID 登录地址","此步骤不测试浏览器登录或 DNS。","安装未完成，已停止。"],
  ja:["必須モジュール","NextSetup がイメージを取得してサービスを起動し、ローカル接続を確認します。","準備中","GitHub と Docker Hub から取得中","Docker サービスを起動中","ローカル確認を実行中","待機中","取得中","取得済み","起動中","準備完了","エラー","確認中","合格","ローカル確認","NextLife HTTPS","NextID ログイン先","ブラウザーでのログインと DNS はここでは確認しません。","インストールが完了前に停止しました。"]
};
const moduleInfo={
  gateway:["NextLife Gateway · NextDesign","GitHub (GHCR)"],
  nextid:["NextID","GitHub (GHCR)"],nextrole:["NextRole","GitHub (GHCR)"],nextlog:["NextLog","GitHub (GHCR)"],
  postgres:["PostgreSQL · NextID","Docker Hub"],"audit-database":["PostgreSQL · NextLog","Docker Hub"]
};
const progressStates={waiting:6,downloading:7,downloaded:8,starting:9,ready:10,failed:11,checking:12,passed:13};
let coreProgress=null, previousProgressRender="";
function renderProgress(){
  if(!coreProgress)return;
  const snapshot=JSON.stringify([language(),coreProgress]);
  if(snapshot===previousProgressRender)return;
  previousProgressRender=snapshot;
  const words=progressText[language()]||progressText.en;
  const rows=(list, items)=>{
    list.replaceChildren(...items.map(([name,source,state])=>{
      if(!Object.hasOwn(progressStates,state))state="waiting";
      const li=document.createElement("li"), title=document.createElement("span"), badge=document.createElement("span");
      title.textContent=name;
      if(source){const small=document.createElement("small");small.textContent=source;title.append(small);}
      badge.className="progress-badge";badge.dataset.state=state;badge.textContent=words[progressStates[state]];
      li.append(title,badge);return li;
    }));
  };
  el("install-progress").hidden=false;
  el("progress-title").textContent=words[0];
  el("progress-intro").textContent=words[1];
  const phase=coreProgress.interrupted?words[18]:
    coreProgress.complete?guidedLocales[language()][14]:
    words[({preparing:2,downloading:3,starting:4,verifying:5})[coreProgress.phase]||2];
  if(el("progress-phase").textContent!==phase)el("progress-phase").textContent=phase;
  rows(el("module-progress"),Object.entries(moduleInfo).map(([key,[name,source]])=>[name,source,coreProgress.services[key]]));
  el("checks-progress").hidden=coreProgress.phase!=="verifying";
  el("checks-title").textContent=words[14];
  el("checks-note").textContent=words[17];
  rows(el("checks-list"),["https","identity"].map((key,index)=>[words[15+index],null,coreProgress.checks[key]]));
}
async function poll(resume=false) {
  try{
    const {state,progress,review,canOpenPilot,pilotHost,harranSourceState:sourceState,harranProgress:sourceProgress}=await json("/api/status");
    if(resume&&state==="waiting"&&sourceState&&sourceState!=="waiting"){
      document.querySelector('input[name="setup-target"][value="local"]').checked=true;
      document.querySelector('input[name="install-profile"][value="organizations"]').checked=true;
      reviewedDomain=selectedInstitution="harran.edu.tr";selectedCountry="tr";
      harranSourceEnabled=true;harranSourceState=sourceState;harranProgress=sourceProgress||null;progressing=true;
      el("profile").hidden=true;el("credentials").hidden=true;el("institution-review").hidden=false;
      showReview();step(2);if(sourceState==="running")pollHarranSource();
      return state;
    }
    lastInstallState=state;refreshAICommand();
    if(progress && (state==="starting_core" || state==="core_verified" || (progress.interrupted && (coreProgress || progress.phase!=="preparing")))){
      coreProgress={...progress,complete:state==="core_verified"};
      if(state==="starting_core"){
        currentStep=2;
        el("profile").hidden=true;
        el("credentials").hidden=true;
        updateStepHeading();
      }
      renderProgress();
    }
    if (state==="starting_landing" || state==="starting_core") {
      if(state==="starting_landing"){el("profile").hidden=true;el("credentials").hidden=true;currentStep=2;notice(2);}
      else if(!progress)notice(3);
      else {currentNotice=null;el("status").textContent="";}
      setTimeout(poll,900);
    }else if(state==="awaiting_landing_confirmation"){
      el("profile").hidden=true;el("credentials").hidden=true;el("approval").hidden=false;currentStep=2;finishLandingTab(true);notice(4);
    }else if(state==="core_verified"){
      finishLandingTab(false);
      el("profile").hidden=true;el("credentials").hidden=true;el("approval").hidden=true;
      pilotReview=review||"pending";pilotLocalHost=pilotHost||"";pilotAvailable=canOpenPilot===true;currentNotice=null;el("status").textContent="";
      step(3);
    }else if(state==="failed"){
      finishLandingTab(false);
      el("profile").hidden=true;el("credentials").hidden=true;
      step(4); el("errors").hidden=false;
      el("report").textContent=JSON.stringify(await json("/api/report"),null,2);
      notice(6);
    }else if(state==="report_failed"){
      finishLandingTab(false);
      notice(7);
    }
    return state;
  }catch{notice(8);return null;}
}
async function confirm(opened){
  if (el("approval").hidden) return;
  el("approval").hidden=true;
  try {await json("/api/confirm",{opened});await poll();}
  catch{el("approval").hidden=false;notice(9);}
}
el("yes").onclick=()=>confirm(true);
el("no").onclick=()=>confirm(false);

const finalText={
  en:["4 steps left","3 steps left","2 steps left","Final step","Open NextLife","Open","Sign in with the account you created. Open Home / Applications, then sign out.","Sign-in and sign-out worked","Local browser check confirmed by you.","This test does not verify public DNS or continue into NextMonitor.","The isolated Chrome window could not open.","This action is currently available on macOS with Google Chrome.","Opening Chrome…","Local setup checked"],
  tr:["4 adım kaldı","3 adım kaldı","2 adım kaldı","Son adım","NextLife’ı aç","Aç","Oluşturduğunuz hesapla giriş yapın. Ana Sayfa / Uygulamalar’ı açıp ardından çıkış yapın.","Giriş ve çıkış çalıştı","Yerel tarayıcı testini onayladınız.","Bu test canlı DNS’i doğrulamaz ve NextMonitor’a geçmez.","Ayrı Chrome penceresi açılamadı.","Bu işlem şu anda Google Chrome yüklü Mac’lerde kullanılabilir.","Chrome açılıyor…","Yerel kurulum doğrulandı"],
  de:["Noch 4 Schritte","Noch 3 Schritte","Noch 2 Schritte","Letzter Schritt","NextLife öffnen","Öffnen","Mit dem erstellten Konto anmelden, Home / Anwendungen öffnen und abmelden.","An- und Abmeldung erfolgreich","Sie haben die lokale Browserprüfung bestätigt.","Öffentliches DNS und NextMonitor sind nicht Teil dieses Tests.","Das separate Chrome-Fenster konnte nicht geöffnet werden.","Diese Aktion ist derzeit auf macOS mit Google Chrome verfügbar.","Chrome wird geöffnet…","Lokale Installation geprüft"],
  ar:["تبقّت 4 خطوات","تبقّت 3 خطوات","تبقّت خطوتان","الخطوة الأخيرة","فتح NextLife","فتح","سجّل الدخول بالحساب الذي أنشأته، وافتح الصفحة الرئيسية أو التطبيقات ثم سجّل الخروج.","نجح تسجيل الدخول والخروج","أكدتَ فحص المتصفح المحلي.","لا يتحقق هذا الاختبار من DNS العام ولا ينتقل إلى NextMonitor.","تعذر فتح نافذة Chrome المنفصلة.","هذا الإجراء متاح حاليًا على macOS مع Google Chrome.","جارٍ فتح Chrome…","تم التحقق من التثبيت المحلي"],
  ku:["4 gav mane","3 gav mane","2 gav mane","Gava dawî","NextLife veke","Veke","Bi hesabê xwe têkeve, Mal / Sepanan veke û derkeve.","Têketin û derketin serkeftî bûn","Te kontrola geroka herêmî piştrast kir.","Ev test DNS a giştî kontrol nake û derbasî NextMonitor nabe.","Paceya Chrome ya cuda venebû.","Bi Google Chrome li ser macOS tê bikaranîn.","Chrome vedibe…","Sazkirina herêmî hat kontrolkirin"],
  es:["Quedan 4 pasos","Quedan 3 pasos","Quedan 2 pasos","Último paso","Abrir NextLife","Abrir","Inicia sesión con la cuenta creada, abre Inicio / Aplicaciones y cierra sesión.","El inicio y el cierre de sesión funcionaron","Has confirmado la comprobación local.","Esta prueba no verifica el DNS público ni abre NextMonitor.","No se pudo abrir la ventana independiente de Chrome.","Disponible actualmente en macOS con Google Chrome.","Abriendo Chrome…","Instalación local comprobada"],
  "zh-CN":["还剩 4 步","还剩 3 步","还剩 2 步","最后一步","打开 NextLife","打开","登录之前创建的账户，打开主页／应用，然后退出。","登录和退出成功","您已确认本地浏览器检查。","这不会验证公共 DNS，也不会进入 NextMonitor。","无法打开独立的 Chrome 窗口。","此操作目前支持安装了 Google Chrome 的 macOS。","正在打开 Chrome…","本地安装已检查"],
  ja:["あと4ステップ","あと3ステップ","あと2ステップ","最後のステップ","NextLifeを開く","開く","作成したアカウントでログインし、ホーム／アプリを開いてからログアウトしてください。","ログインとログアウトを確認","ローカルのブラウザー確認が完了しました。","公開DNSの確認やNextMonitorへの移行は行いません。","分離したChromeウィンドウを開けませんでした。","現在はGoogle Chromeを備えたmacOSで利用できます。","Chromeを起動中…","ローカルインストールを確認済み"]
};
let pilotReview="pending", pilotLocalHost="", pilotAvailable=false, pilotNotice=null, pilotAction=false;
const reviewTitles={en:"Sign-in and sign-out",tr:"Giriş ve çıkış",de:"An- und Abmeldung",ar:"تسجيل الدخول والخروج",ku:"Têketin û derketin",es:"Inicio y cierre de sesión","zh-CN":"登录与退出",ja:"ログインとログアウト"};
const finalWords=()=>finalText[language()]||finalText.en;
function updateStepHeading(){
  const words=guidedLocales[language()];
  el("steps-left").textContent=currentStep===4||pilotReview==="confirmed"?"":finalWords()[currentStep];
  el("heading").textContent=currentStep===3?(pilotReview==="confirmed"?finalWords()[13]:finalWords()[4]):
    currentStep===2&&harranSelected()?(language()==="tr"?"Harran yerel kurulumu":"Harran local installation"):
    currentStep===2&&coreProgress?(coreProgress.phase==="verifying"?(progressText[language()]||progressText.en)[5]:(progressText[language()]||progressText.en)[0]):words[11+currentStep];
}
function renderFinalReview(){
  const words=finalWords();
  el("final-review").hidden=currentStep!==3;
  if(currentStep!==3)return;
  el("review-title").textContent=reviewTitles[language()]||reviewTitles.en;
  el("review-guide").textContent=words[6];
  el("review-host").textContent=pilotLocalHost;
  el("open-pilot").textContent=pilotLocalHost?words[5]+" · "+pilotLocalHost:words[5];
  el("open-pilot").disabled=pilotAction||!pilotAvailable;
  el("confirm-browser-check").textContent=words[7];
  el("confirm-browser-check").disabled=pilotAction||pilotReview!=="browser_opened";
  el("review-result").textContent=pilotReview==="confirmed"?words[8]:!pilotAvailable?words[11]:
    pilotNotice!==null?words[pilotNotice]:"";
  el("review-scope").textContent=words[9];
}
async function changeReview(path){
  if(pilotAction)return;
  pilotAction=true;pilotNotice=path==="/api/open-pilot"?12:null;renderFinalReview();
  try {
    const result=await json(path,{});
    pilotReview=result.review;pilotNotice=null;
  } catch {
    pilotNotice=10;
  } finally {
    pilotAction=false;updateStepHeading();renderFinalReview();
  }
}
el("open-pilot").onclick=()=>changeReview("/api/open-pilot");
el("confirm-browser-check").onclick=()=>changeReview("/api/confirm-browser-check");

async function initialize(){
  const draft=restoreDraft();
  if(candidate)saveDraft("profile");
  translate();
  if(!paired)return;
  const state=await poll(true);
  if(state==="waiting")refreshModulePlan();
  if(pick()==="organizations")await loadCatalog();
  if(!draft||state!=="waiting"||currentStep!==0||installTarget()!=="local")return;
  if(pick()==="default"&&draft.page==="credentials"){
    openCredentials("nextlife."+chosenDomain());
  }else if(pick()==="organizations"&&org()&&["institution","credentials"].includes(draft.page)){
    reviewedDomain=org();showReview();
    el("profile").hidden=true;el("institution-review").hidden=false;
    await checkInstitution(reviewedDomain,draft.page==="credentials");
  }
}
initialize();
