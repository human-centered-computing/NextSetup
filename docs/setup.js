"use strict";
const $=id=>document.getElementById(id);
const pin="2b932b0641d981085b995093a4e0baa246c9abc0";
const base="https://github.com/human-centered-computing/NextSetup";
const names={default:"muratdelen.com",harran:"harran.edu.tr",sanliurfa:"sanliurfa.bel.tr"};
const profile=()=>document.querySelector('input[name="profile"]:checked').value;
const valid=d=>d.length<=253 && d.split(".").length>=2 && d.split(".").every(s=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(s)) && !/^\d+$/.test(d.split(".").pop());
const domain=()=>profile()==="default"?$("domain").value.trim().toLowerCase()||names.default:names[profile()];
function update(){
  $("help").hidden=!$("docker-not-ready").checked;
  $("profiles").hidden=!$("docker-ready").checked;
  $("domainbox").hidden=profile()!=="default";
  $("result").hidden=true; $("copied").textContent="";
  const d=domain();
  $("verify").disabled=!valid(d);
  $("addresses").textContent=valid(d)?`Planlanan adresler: nextlife.${d} ve nextid.${d}`:"Geçerli bir alan adı girin.";
}
document.addEventListener("input",event=>{if(event.target.matches('input'))update();});
$("docker-continue").addEventListener("click",()=>{
  $("docker-ready").checked=true;
  update();
  $("profile-title").focus();
});
$("verify").addEventListener("click",()=>{
  if(!$("docker-ready").checked || !valid(domain())) return;
  const p=profile();
  $("result").hidden=false;
  $("pilot").hidden=p!=="default";
  $("state").textContent=p==="default"?"Tam 16 modüllü kurulum henüz doğrulanmadı. Aşağıda yerel çekirdek pilotu var.":p==="harran"?"Tam Harran kurulumu henüz doğrulanmadı. Yayınlandığında ayarlar yetkili NextConfig erişimiyle alınacak. Bu sayfa kurum erişimini doğrulamaz.":"Şanlıurfa Belediyesi şu anda pasif şablon; kurucu çalıştırılmaz.";
});
$("command").textContent=[
  `git clone --no-checkout ${base}.git nextsetup-test &&`,
  "cd nextsetup-test &&",
  `git checkout --detach ${pin} &&`,
  'test_dir="$(mktemp -d)" &&',
  '(umask 077; openssl req -x509 -newkey rsa:2048 -nodes -days 1 -keyout "$test_dir/key.pem" -out "$test_dir/cert.pem" -subj /CN=nextlife.example.test -addext subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test) &&',
  'bash scripts/setup.sh --profile default --domain example.test --test --state "$test_dir/state" --ca-file "$test_dir/cert.pem" --cert "$test_dir/cert.pem" --key "$test_dir/key.pem"'
].join("\n");
$("compose").href=`${base}/blob/${pin}/examples/default/domain/compose.yaml`;
$("copy").addEventListener("click",async()=>{
 try {await navigator.clipboard.writeText($("command").textContent);$("copied").textContent="Kopyalandı.";}
 catch {$("copied").textContent="Komutu seçip elle kopyalayın.";}
});
update();
