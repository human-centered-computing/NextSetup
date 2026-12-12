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
const profileOptions = el("profile-options");
function syncProfile(){el("next").disabled=!paired || pick()!=="default";}
profileOptions.addEventListener("change",syncProfile);
syncProfile();
const headers = {Authorization:"Bearer "+token};
let progressing = false;
const labelIds=["language-label","next","username-label","password-label","repeat-label","suggest","start","landing-link","yes","no","backup-label"];
let currentStep=0, currentNotice=null;
function notice(index){currentNotice=index;translate();}
function translate(){
  const lang=el("language").value, words=guidedLocales[lang] || guidedLocales.en;
  document.documentElement.lang=lang;
  document.documentElement.dir=lang==="ar"?"rtl":"ltr";
  labelIds.forEach((id,i)=>{el(id).textContent=words[i]});
  ["profile-legend","default-state","harran-state","sanliurfa-state"].forEach((id,i)=>{el(id).textContent=(guidedProfiles[lang]||guidedProfiles.en)[i]});
  el("language").setAttribute("aria-label",words[0]);
  for (const [index,id] of ["intro","local-warning","approval-help"].entries()) el(id).textContent=words[16+index];
  if(currentNotice!==null) el("status").textContent=(guidedMessages[lang]||guidedMessages.en)[currentNotice];
  el("heading").textContent=(currentStep===4?"":(currentStep+1)+". ")+words[11+currentStep];
}
el("language").onchange=translate;
function step(number){currentStep=number;translate();}
translate();
async function json(path, body) {
  const response=await fetch(path, body === undefined ? {headers} : {
    method:"POST",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify(body)
  });
  if (!response.ok) throw new Error();
  return response.json();
}
el("next").onclick=()=>{
  if(!paired || pick()!=="default") return;
  el("profile").hidden=true;el("credentials").hidden=false;step(1);el("username").focus();
};
el("suggest").onclick=()=>{
  const bytes = crypto.getRandomValues(new Uint8Array(24));
  const value = "Aa9!" + Array.from(bytes,b=>b.toString(16).padStart(2,"0")).join("");
  el("password").value=el("repeat").value=value;
};
function download(username,password) {
  const url=URL.createObjectURL(new Blob(["Username: "+username+"\nPassword: "+password+"\n"],{type:"text/plain"}));
  const a=document.createElement("a");
  a.href=url;a.download="nextlife-admin.txt";document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),30_000);
}
el("account").onsubmit=async(event)=>{
  event.preventDefault();
  if (!paired || progressing) return;
  const username=el("username").value, password=el("password").value;
  if (password!==el("repeat").value) {notice(0);return;}
  progressing=true;el("start").disabled=true;
  try {
    await json("/api/start",{username,password});
    if (el("backup").checked) download(username,password);
    el("password").value=el("repeat").value="";
    el("credentials").hidden=true;step(2);
    await poll();
  }catch{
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
      el("approval").hidden=false;notice(4);
    }else if(state==="core_verified"){
      step(3);
      notice(5);
    }else if(state==="failed"){
      step(4); el("errors").hidden=false;
      el("report").textContent=JSON.stringify(await json("/api/report"),null,2);
      notice(6);
    }else if(state==="report_failed"){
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
