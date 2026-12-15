const test=require("node:test");
const assert=require("node:assert/strict");
const {execFileSync}=require("node:child_process");
const {join}=require("node:path");
const {model}=require("./module-cards.js");

test("all 20 actual policy products appear once in the six NextDesign sections",()=>{
  const data=JSON.parse(execFileSync("python3",["-c",
    "import json; from module_selection import review; print(json.dumps(review([])))"],{cwd:__dirname}));
  const modelTr=model(data.progress,"tr");
  assert.deepEqual(modelTr.map(group=>group.title),[
    "Kimlik ve Yetki","Veri ve Katılım","Operasyon","Analiz ve Sistem","Geliştirici","Güvenlik ve Yönetişim"]);
  const cards=modelTr.flatMap(group=>group.cards);
  assert.equal(cards.length,20);
  assert.equal(new Set(cards.map(card=>card.name)).size,20);
  assert.deepEqual(cards.map(card=>card.name).sort(),data.required.sort());
  assert.ok(cards.every(card=>card.label==="Başlamadı"));
  assert.match(cards.find(card=>card.name==="NextShield").blocker,/Java/);
  assert.match(cards.find(card=>card.name==="NextAgora").blocker,/GitHub/);
  assert.equal(model(data.progress,"en")[0].title,"Identity & Access");
  assert.equal(model(data.progress,"en")[0].cards[0].label,"Not started");
});

test("offline preview is self-contained and does not expose setup actions",()=>{
  const html=execFileSync("python3",[join(__dirname,"render-module-preview.py"),"--language","en"],{encoding:"utf8"});
  assert.match(html,/0 \/ 20 healthy/);
  assert.match(html,/no services have started/);
  assert.doesNotMatch(html,/<form|<input|<iframe|<script src=|<link href=|\/api\/start/i);
});
