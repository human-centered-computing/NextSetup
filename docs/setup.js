"use strict";
const $=id=>document.getElementById(id);
const repo="https://github.com/human-centered-computing/NextSetup";
const tag="hc-nextsetup-v0.2.1";
const archive="hc-nextsetup-0.2.1-guided.tar.gz";
const sha="48f01e0ab1447a29915054fbf476a1babb82190fd743f16c25d1e83463f81cd7";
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

const harranTag="hc-nextsetup-v0.2.2";
const harranArchive="hc-nextsetup-0.2.2-guided.tar.gz";
const harranSha="027d6c7b4d5a9501efd0b414ae86706b83b33c0d5d29fcf4f297cca291290dc5";
const defaultCommand=$("command").textContent;
$("harran-command").textContent=defaultCommand
  .replaceAll(archive,harranArchive)
  .replace("/releases/download/"+tag+"/","/releases/download/"+harranTag+"/")
  .replace(sha,harranSha)
  .replace("exec python3 bootstrap/guided.py","exec bash scripts/start-harran-mac.sh");
$("harran-copy").addEventListener("click",async()=>{
  try{await navigator.clipboard.writeText($("harran-command").textContent);$("harran-copied").textContent="Harran komutu kopyalandı.";}
  catch{$("harran-copied").textContent="Harran komutunu seçip elle kopyalayın.";}
});
