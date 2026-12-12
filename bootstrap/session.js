"use strict";
const token = location.hash.slice(1);
const status = document.getElementById("status");
const approve = document.getElementById("approve");
const start = document.getElementById("start");
let started = false;
const paired = /^[A-Za-z0-9_-]{43}$/.test(token);
if (paired) history.replaceState(null, "", "/");
else status.textContent = "Bu oturumu Terminal’in verdiği özel bağlantıyla açın.";
const messages = {
  working:"Default çekirdek testi kuruluyor. Bu pencereyi açık bırakın.",
  ready:"Çekirdek test servisleri doğrulandı. Kurulum konteyneri artık çalışmıyor. Test adresi: https://nextlife.example.test",
  failed:"Kurulum tamamlanmadı. Ayrıntılar Terminal’de belirtilen yerel test günlüğünde."
};
async function check() {
  try {
    const response=await fetch("/api/status",{headers:{Authorization:"Bearer "+token}});
    if (!response.ok) throw Error();
    const {state}=await response.json();
    status.textContent=messages[state]||"Durum bekleniyor.";
    if (state==="working") setTimeout(check,1200);
  } catch {status.textContent="Kurulum oturumuna ulaşılamadı.";}
}
approve.addEventListener("change",()=>{ start.disabled=!paired || started || !approve.checked; });
start.addEventListener("click",async()=>{
  if (!paired || started || !approve.checked) return;
  started=true;start.disabled=true;approve.disabled=true;
  try {
    const response=await fetch("/api/start",{method:"POST",
      headers:{Authorization:"Bearer "+token,"Content-Type":"application/json"},
      body:JSON.stringify({profile:"default",domain:"example.test",confirm:true})});
    if (response.status!==202 && response.status!==409) throw Error();
    await check();
  } catch {status.textContent="Kurulum isteği doğrulanamadı. Yeniden denemeden önce Terminal’i kontrol edin.";}
});
