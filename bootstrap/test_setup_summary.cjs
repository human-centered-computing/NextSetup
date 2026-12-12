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
