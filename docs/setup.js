"use strict";
const $=id=>document.getElementById(id);
const repo="https://github.com/human-centered-computing/NextSetup";
const tag="hc-nextsetup-v0.2.5";
const archive="hc-nextsetup-0.2.5-guided.tar.gz";
const multiTargetIsPublished=false;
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
const fetchBundle=[
  '(',
  'set -e',
  'command -v python3 >/dev/null 2>&1 || { echo "Python 3 gerekli."; exit 1; }',
  'setup_dir="$(mktemp -d)"',
  'cd "$setup_dir"',
  'curl -fLSs --proto "=https" --proto-redir "=https" "'+repo+'/releases/download/'+tag+'/'+archive+'" -o "'+archive+'"',
  'printf "%s  %s\\n" "'+sha+'" "'+archive+'" > SHA256SUMS',
  'if command -v shasum >/dev/null 2>&1; then shasum -a 256 -c SHA256SUMS; else sha256sum -c SHA256SUMS; fi',
  'tar -xzf "'+archive+'"',
  'cd NextSetup',
].join("\n");
const notes={
 mac:"Docker ve Python 3 açıkken Mac Terminal’de çalıştırın. Mac’te yerel Default ve Harran geliştirme kurulumu bu yoldan açılır.",
 windows:"Windows PowerShell’de çalıştırın. WSL2 ve Docker Desktop Linux entegrasyonu gerekir. Windows Harran kurulumu doğrulanmadı.",
 linux:"Komutu yetkili uzak Linux/amd64 sunucusundaki SSH oturumunda çalıştırın. Önce yalnızca NextLife Default ön kontrolleri yapılır. Harran desteklenmez. Gerekli DNS ve sertifika adımları Linux rehberinde."
};
if(multiTargetIsPublished){$("platform-picker").hidden=false;$("docker-title").textContent="2. Docker hazır mı?";}
const platform=()=>document.querySelector("input[name=platform]:checked").value;
let windowsScript=null, commandGeneration=0;
function validateRemote(domain,ip){
  const d=/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$/;
  const octets=ip.split(".");
  return d.test(domain)&&octets.length===4&&octets.every(x=>/^(?:0|[1-9][0-9]{0,2})$/.test(x)&&Number(x)<=255)&&
    Number(octets[0])>0&&Number(octets[0])<224&&Number(octets[0])!==127&&!(octets[0]==="169"&&octets[1]==="254");
}
async function renderCommand(){
  const request=++commandGeneration, target=platform();
  $("platform-note").textContent=notes[target];
  $("server-fields").hidden=target!=="linux";
  $("copied").textContent="";
  $("local-next").hidden=target==="linux";
  $("copy").disabled=true; $("command").textContent="";
  if(target==="mac") {
    $("command").textContent=fetchBundle+"\nexec python3 bootstrap/guided.py\n)";
  }else if(target==="windows"){
    try {
      if(!windowsScript){
        const response=await fetch("./start-windows.ps1?v="+encodeURIComponent(tag),{cache:"no-cache"});
        if(!response.ok)throw Error();
        windowsScript=await response.text();
        if(!windowsScript.includes("ReleaseVersion")||!windowsScript.includes("Get-FileHash"))throw Error();
      }
      if(request!==commandGeneration)return;
      const version=tag.replace(/^hc-nextsetup-v/,"");
      $("command").textContent="& {\n"+windowsScript+"\n} -ReleaseVersion "+version+" -ArchiveSha256 "+sha;
    }catch{
      if(request===commandGeneration)$("platform-note").textContent+=" Windows başlatıcı henüz bu sayfada yayımlanmadı.";
      return;
    }
  }else {
    const domain=$("server-domain").value.trim().toLowerCase(), ip=$("server-ip").value.trim();
    if(!validateRemote(domain,ip))return;
    const install="python3 scripts/setup-remote-linux.py --domain "+domain+" --listen-ip "+ip;
    $("command").textContent=fetchBundle.replace(/^\(\nset -e\n/,"setup_dir=\"$(mktemp -d)\"\n(\nset -e\n").replace(/\nsetup_dir="\$\(mktemp -d\)"/,"")+"\n) && cd \"$setup_dir/NextSetup\""+" && test -f scripts/setup-remote-linux.py &&\n"+
      install+" --check\n# Kurulum için kontrolleri gözden geçirin. Aynı arşivde --check yerine --apply kullanın.\n# "+install+" --apply";
  }
  $("copy").disabled=false;
}
for(const id of ["platform-mac","platform-windows","platform-linux"])$(id).addEventListener("change",renderCommand);
for(const id of ["server-domain","server-ip"])$(id).addEventListener("input",renderCommand);
$("compose").href=repo+"/releases/tag/"+tag;
$("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText($("command").textContent);$("copied").textContent="Kopyalandı.";}
 catch{$("copied").textContent="Komutu seçip elle kopyalayın.";}
});
update();

renderCommand();
