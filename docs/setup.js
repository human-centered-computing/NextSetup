"use strict";
const $=id=>document.getElementById(id);
const repo="https://github.com/human-centered-computing/NextSetup";
const tag="hc-nextsetup-v0.1.0";
const archive="hc-nextsetup-0.1.0-linux-amd64.tar.gz";
const sha="9ff6761cfd20725a0546f7623533e75d5d37e87d43cd27068943d64ef54a2c17";
const image="ghcr.io/human-centered-computing/hc-nextsetup:0.1.0";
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
  'if [ "$(uname -m)" != x86_64 ]; then printf "%s\\n" "hc-nextsetup 0.1.0: x86_64 gerekli."; exit 1; fi',
  'setup_dir="$(mktemp -d)"',
  'cd "$setup_dir"',
  'curl -fLSs --proto "=https" --proto-redir "=https" "'+repo+'/releases/download/'+tag+'/'+archive+'" -o "'+archive+'"',
  'printf "%s  %s\\n" "'+sha+'" "'+archive+'" > SHA256SUMS',
  'if command -v shasum >/dev/null 2>&1; then shasum -a 256 -c SHA256SUMS; else sha256sum -c SHA256SUMS; fi',
  'docker load -i "'+archive+'"',
  'docker run -d --pull=never --name hc-nextsetup --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev,size=1m,mode=1777 --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:18620:18620 "'+image+'"',
  ')',
].join("\n");
$("compose").href=repo+"/releases/tag/"+tag;
$("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText($("command").textContent);$("copied").textContent="Kopyalandı.";}
 catch{$("copied").textContent="Komutu seçip elle kopyalayın.";}
});
update();
