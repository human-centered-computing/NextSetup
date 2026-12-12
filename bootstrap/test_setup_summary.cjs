"use strict";
const test=require("node:test"), assert=require("node:assert/strict");
const build=require("./setup-summary.js");
test("only trusted categorical data is present in a handoff",()=>{
 const text=JSON.stringify(build("local","my-secret.example.com","arbitrary secret", "a token","a password"));
 assert.equal(text.includes("secret"),false);
 assert.equal(text.includes("a token"),false);
 assert.equal(text.includes("a password"),false);
 assert.equal(text.includes("127.0.0.1"),false);
});
test("remote and missing packages are blocked",()=>{
 assert.match(build("remote","default","core_verified",null,"confirmed").blocked[0],/remote/);
 assert.match(build("local","harran.edu.tr",null,"PACKAGE_MISSING").blocked[0],/missing/);
});
test("checks and browser confirmation are not conflated",()=>{
 assert.match(build("local","default","core_verified",null,"pending").next[0],/sign-in/);
 assert.equal(build("local","default","core_verified",null,"confirmed").done.length,2);
});

test("AI command includes a public module and approval, never a private setup link",()=>{
 const command=build.buildAISetupCommand("http://127.0.0.1:1234/#private");
 assert.match(command,/Modules\/NextSetup\/README\.md/);
 assert.match(command,/before I approve/);
 assert.match(command,/remote server/);
 assert.doesNotMatch(command,/127\.0\.0\.1|#private/);
});

test("new selections produce a new command without sharing a private domain",()=>{
 const local=build.buildAISetupCommand({target:"local",language:"tr",profile:"institution",country:"tr",publicInstitution:"harran.edu.tr"});
 const remote=build.buildAISetupCommand({target:"remote",language:"tr",profile:"institution",country:"tr",publicInstitution:"harran.edu.tr"});
 const custom=build.buildAISetupCommand({target:"local",language:"de",profile:"default",customDomainChosen:true,domain:"internal.example"});
 assert.match(local,/Target: local/);
 assert.match(local,/Public catalog institution: harran\.edu\.tr/);
 assert.match(remote,/Target: remote/);
 assert.doesNotMatch(remote,/harran\.edu\.tr/);
 assert.match(custom,/Use this language: de/);
 assert.match(custom,/custom domain was entered/);
 assert.doesNotMatch(custom,/internal\.example/);
});

test("local HTTPS handoff checks reality before asking for scoped approval",()=>{
 const {buildLocalHttpsCommand}=require("./setup-summary.js");
 assert.match(buildLocalHttpsCommand("tr"),/onayımı almadan/);
 assert.match(buildLocalHttpsCommand("tr"),/NextLife hem NextID/);
 const other=buildLocalHttpsCommand("de");
 assert.match(other,/language: de/); assert.match(other,/read-only/);
 assert.match(other,/do not disable TLS checks/);
 assert.doesNotMatch(buildLocalHttpsCommand("en injected-secret"),/injected-secret/);
});

test("remote guidance and safe recovery use only allowlisted details", () => {
  const command = build.buildAISetupCommand({target:"remote", state:"failed"});
  assert.match(command, /remote-linux\.md/);
  assert.match(command, /Current setup status: failed/);
  assert.match(command, /read-only checks/);
  assert.doesNotMatch(build.buildAISetupCommand({state:"untrusted raw error"}), /untrusted raw error/);
  assert.match(build("local", "harran.edu.tr", "waiting", null, null, "running").next[0], /do not start another/);
});
