"use strict";
const $=id=>document.getElementById(id);
const pin="bbf44a2434c4ea967f0f14f217f8965ad345a6b1";
const repo="https://github.com/human-centered-computing/NextSetup";
const raw=`https://raw.githubusercontent.com/human-centered-computing/NextSetup/${pin}/bootstrap/compose.yaml`;
function update(){
  $("help").hidden=!$("docker-not-ready").checked;
  $("bootstrap").hidden=!$("docker-ready").checked;
  $("copied").textContent="";
}
for(const id of ["docker-ready","docker-not-ready"]) $(id).addEventListener("change",update);
$("docker-continue").addEventListener("click",()=>{
  $("docker-ready").checked=true;
  update();
  $("bootstrap-title").focus();
});
$("command").textContent='setup_dir="$(mktemp -d)" && curl -fLSs --proto "=https" '+raw+' -o "$setup_dir/compose.yaml" && docker compose -f "$setup_dir/compose.yaml" up -d --no-build';
$("compose").href=`${repo}/blob/${pin}/bootstrap/compose.yaml`;
$("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText($("command").textContent);$("copied").textContent="Kopyalandı.";}
 catch{$("copied").textContent="Komutu seçip elle kopyalayın.";}
});
update();
