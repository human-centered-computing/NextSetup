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
const countryLabels={en:"Country",tr:"Ülke",de:"Land",ar:"البلد",ku:"Welat",es:"País","zh-CN":"国家",ja:"国"};
const org = () => document.querySelector("input[name=institution]:checked")?.value;
const language = () => el("language").value;
const orgWords = () => organizationLabels[language()] || organizationLabels.en;
const normalize = text => text.toLocaleLowerCase("tr").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/ı/g,"i");
const actions = () => institutionActions[language()] || institutionActions.en;
function syncProfile(){
  const other=pick()==="organizations";
  el("organizations").hidden=!other;
  el("default-domain").hidden=other;
  el("next").disabled=!paired || (other ? !org() : pick()!=="default");
  el("next").textContent=other ? actions()[1] : guidedLocales[language()][1];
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
el("profile-options").addEventListener("change",event=>{
  if(event.target.name==="institution")selectedInstitution=event.target.value;
  syncProfile();
  if(event.target.name==="install-profile"&&pick()==="organizations")loadCatalog();
});
el("country").addEventListener("change",()=>{
  selectedCountry=el("country").value;
  selectedInstitution=null;
  el("organization-search").value="";
  renderList();
});
el("organization-search").addEventListener("input",()=>renderList());
const headers = {Authorization:"Bearer "+token};
let progressing = false, landingTab = null;
const labelIds=["language-label","next","username-label","password-label","repeat-label","suggest","start","landing-link","yes","no","backup-label"];
let currentStep=0, currentNotice=null;
function notice(index){currentNotice=index;translate();}
function translate(){
  const lang=el("language").value, words=guidedLocales[lang] || guidedLocales.en;
  document.documentElement.lang=lang;
  document.documentElement.dir=lang==="ar"?"rtl":"ltr";
  labelIds.forEach((id,i)=>{el(id).textContent=words[i]});
  el("profile-legend").textContent=(guidedProfiles[lang]||guidedProfiles.en)[0];
  ["organizations-label","search-label","institution-title","institution-note","institution-back"].forEach((id,i)=>{
    el(id).textContent=orgWords()[[0,1,6,7,8][i]];
  });
  el("organizations-label").textContent=actions()[0];
  el("country-label").textContent=countryLabels[lang]||countryLabels.en;
  if(catalogState==="ready" && catalogLocale===lang)renderList(); else {showCatalogStatus();syncProfile();}
  el("domain-label").textContent=domainNames[lang] || domainNames.en;
  showPasswordTools();
  el("preview-address-note").textContent=(previewAddressNotes[lang]||previewAddressNotes.en)+" nextlife."+chosenDomain();
  el("language").setAttribute("aria-label",words[0]);
  for (const [index,id] of ["intro","local-warning","approval-help"].entries()) el(id).textContent=words[16+index];
  if(currentNotice!==null) el("status").textContent=(guidedMessages[lang]||guidedMessages.en)[currentNotice];
  el("heading").textContent=(currentStep===4?"":(currentStep+1)+". ")+words[11+currentStep];
}
el("language").onchange=()=>{translate();if(pick()==="organizations")loadCatalog();};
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
  if(!paired) return;
  if(pick()==="organizations" && org()) {
    reviewedDomain=org();showReview();el("profile").hidden=true;el("institution-review").hidden=false;return;
  }
  if(pick()!=="default") return;
  if(!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}$/.test(chosenDomain())) {
    domainInput.setCustomValidity("Invalid domain");domainInput.reportValidity();domainInput.setCustomValidity("");return;
  }
  el("chosen-domain").textContent="nextlife."+chosenDomain();
  el("profile").hidden=true;el("credentials").hidden=false;step(1);el("username").focus();
};
el("institution-back").onclick=()=>{el("institution-review").hidden=true;el("profile").hidden=false;};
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
  progressing=true;el("start").disabled=true;
  reserveLandingTab();
  try {
    await json("/api/start",{domain:chosenDomain(),username,password});
    if (el("backup").checked) download(username,password);
    el("password").value=el("repeat").value="";
    copyRequest++;passwordFeedback=null;setPasswordVisible(false);
    el("credentials").hidden=true;step(2);
    await poll();
  }catch{
    finishLandingTab(false);
    progressing=false;el("start").disabled=false;
    notice(1);
  }
};
async function poll() {
  try{
    const {state}=await json("/api/status");
    if (state==="starting_landing" || state==="starting_core") {
      notice(state==="starting_landing"?2:3);
      setTimeout(poll,900);
    }else if(state==="awaiting_landing_confirmation"){
      el("approval").hidden=false;finishLandingTab(true);notice(4);
    }else if(state==="core_verified"){
      step(3);
      notice(5);
    }else if(state==="failed"){
      finishLandingTab(false);
      step(4); el("errors").hidden=false;
      el("report").textContent=JSON.stringify(await json("/api/report"),null,2);
      notice(6);
    }else if(state==="report_failed"){
      finishLandingTab(false);
      notice(7);
    }
  }catch{notice(8);}
}
async function confirm(opened){
  if (el("approval").hidden) return;
  el("approval").hidden=true;
  try {await json("/api/confirm",{opened});await poll();}
  catch{el("approval").hidden=false;notice(9);}
}
el("yes").onclick=()=>confirm(true);
el("no").onclick=()=>confirm(false);

translate();
