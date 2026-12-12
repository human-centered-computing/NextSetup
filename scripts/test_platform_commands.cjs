"use strict";
const {test}=require("node:test"), assert=require("node:assert/strict");
const vm=require("node:vm"), fs=require("node:fs"), cp=require("node:child_process");
function page(){
 let target="mac";
 const fields={}, handlers={};
 const element=id=>fields[id]??={value:"",addEventListener(type,fn){handlers[id+":"+type]=fn}};
 const pick=async next=>{target=next;await handlers["platform-"+next+":change"]();};
 const src=fs.readFileSync("docs/setup.js","utf8");
 vm.runInNewContext(src,{
  document:{querySelector(){return {value:target}},getElementById:element},
  fetch:async()=>({ok:true,text:async()=>"param(\u0024ReleaseVersion)\nGet-FileHash file"}),
 });
 return {pick,element,handlers};
}
test("Mac to Windows swaps the command and does not run it",async()=>{
 const p=page();
 const mac=p.element("command").textContent;
 assert.match(mac,/bootstrap\/guided\.py/);
 assert.equal(cp.spawnSync("bash",["-n"],{input:mac}).status,0);
 await p.pick("windows");
 assert.match(p.element("command").textContent,/-ReleaseVersion \d+\.\d+\.\d+ -ArchiveSha256 [a-f0-9]{64}/);
 assert.doesNotMatch(p.element("command").textContent,/exec python3 bootstrap\/guided/);
});
test("Linux only emits a check for valid domain and interface and comments out apply",async()=>{
 const p=page();await p.pick("linux");
 assert.equal(p.element("copy").disabled,true);
 p.element("server-domain").value="example.org; echo nope";
 p.element("server-ip").value="10.0.0.4";
 await p.handlers["server-domain:input"]();
 assert.equal(p.element("command").textContent,"");
 p.element("server-domain").value="example.org";
 await p.handlers["server-domain:input"]();
 const command=p.element("command").textContent;
 assert.match(command,/setup-remote-linux\.py --domain example\.org --listen-ip 10\.0\.0\.4 --check/);
 assert.match(command,/^# python3 .+ --apply$/m);
 assert.doesNotMatch(command,/^python3 .+ --apply$/m);
 assert.equal(cp.spawnSync("bash",["-n"],{input:command}).status,0);
});
