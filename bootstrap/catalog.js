"use strict";
const $ = (id) => document.getElementById(id);
const terms = {
en: ["Profile review only. This version does not install NextLife or start modules.", "Country", "Search by institution or domain", "Catalog unavailable", "No matching institutions"],
tr: ["Bu sürüm yalnızca profilleri inceler. NextLife veya modüller kurulmaz.", "Ülke", "Kurum adı veya alan adıyla ara", "Katalog yüklenemedi", "Eşleşen kurum yok"],
de: ["Nur Profilansicht. NextLife und Module werden nicht installiert.", "Land", "Nach Einrichtung oder Domain suchen", "Katalog nicht verfügbar", "Keine passenden Einrichtungen"],
ar: ["عرض الملفات فقط. لا يتم تثبيت NextLife أو أي وحدات.", "الدولة", "ابحث عن مؤسسة أو نطاق", "الدليل غير متاح", "لا توجد مؤسسات مطابقة"],
ku: ["Tenê nîşandana profîlan. NextLife an modul nayên sazkirin.", "Welat", "Li sazî an domainê bigere", "Katalog ne amade ye", "Saziyek nehat dîtin"],
es: ["Solo consulta de perfiles. No se instala NextLife ni módulos.", "País", "Buscar por institución o dominio", "Catálogo no disponible", "No hay coincidencias"],
"zh-CN": ["仅查看配置。不会安装 NextLife 或其他模块。", "国家", "按机构或域名搜索", "目录不可用", "无匹配机构"],
ja: ["プロファイルの確認専用です。NextLife やモジュールはインストールされません。", "国", "機関名またはドメインで検索", "カタログを利用できません", "一致する機関がありません"],
};
let data, version=0;
function render() {
  $("list").replaceChildren(); $("review").hidden=true;
  if (!data) return;
  const term=$("search").value.trim().toLowerCase();
  for (const p of data.profiles.filter(p=>p.country===$("country").value && (p.name+" "+p.domain).toLowerCase().includes(term))) {
    const li=document.createElement("li"), b=document.createElement("button");
    b.textContent=p.name+" · "+p.domain;
    b.onclick=()=>{ $("name").textContent=p.name; $("domain").textContent=p.domain; $("details").textContent=p.description; $("review").hidden=false; };
    li.append(b); $("list").append(li);
  }
  $("status").textContent=$("list").children.length ? "" : terms[$("language").value][4];
}
async function load() {
  const selected=$("country").value, locale=$("language").value, seq=++version;
  document.documentElement.lang=locale;
  document.documentElement.dir=locale==="ar"?"rtl":"ltr";
  ["scope","country-label","search-label"].forEach((id,i)=>$(id).textContent=terms[locale][i]);
  data=undefined; render();
  try {
    const r=await fetch("/api/profiles?locale="+encodeURIComponent(locale));
    if (!r.ok) throw new Error();
    const result=await r.json();
    if (seq!==version) return;
    data=result;
    $("country").replaceChildren(...data.countries.map(c=>new Option(c.name,c.id)));
    $("country").value=data.countries.some(c=>c.id===selected)?selected:data.defaultCountry;
    render();
  } catch { if (seq===version) $("status").textContent=terms[locale][3]; }
}
$("language").onchange=load; $("country").onchange=render; $("search").oninput=render; load();
