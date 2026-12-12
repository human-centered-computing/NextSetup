"use strict";
const $=id=>document.getElementById(id);
const repo="https://github.com/human-centered-computing/NextSetup";
const tag="hc-nextsetup-v0.2.5";
const archive="hc-nextsetup-0.2.5-guided.tar.gz";
const sha="29bac8efd7ba0be77a51fb0e3cbef11de98a1b09db1eda3d3592e6287db6bd9b";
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
$("command").textContent=[
  '(',
  'set -e',
  'command -v python3 >/dev/null 2>&1 || { echo "Python 3 gerekli."; exit 1; }',
  'setup_dir="$(mktemp -d)"',
  'cd "$setup_dir"',
  'curl -fLSs --proto "=https" --proto-redir "=https" "'+repo+'/releases/download/'+tag+'/'+archive+'" -o "'+archive+'"',
  'printf "%s  %s\\n" "'+sha+'" "'+archive+'" > SHA256SUMS',
  'if command -v shasum >/dev/null 2>&1; then shasum -a 256 -c SHA256SUMS; else sha256sum -c SHA256SUMS; fi',
  'tar -xzf "'+archive+'"',
  'cd NextSetup && exec python3 bootstrap/guided.py',
  ')',
].join("\n");
$("compose").href=repo+"/releases/tag/"+tag;
$("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText($("command").textContent);$("copied").textContent="Kopyalandı.";}
 catch{$("copied").textContent="Komutu seçip elle kopyalayın.";}
});
update();
