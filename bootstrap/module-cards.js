"use strict";
// NextDesign's active module catalog + shell fallback sections, 9a55a2b.
const nextSetupModuleCards=(()=>{
  const groups=[
    ["identity","Identity & Access","Kimlik ve Yetki",["NextID:ID","NextRole:RL","NextOrg:OR"]],
    ["participation","Data & Participation","Veri ve Katılım",["NextVoice:VC","NextProject:PR","NextResult:RS","NextVote:VT","NextAgora:AG"]],
    ["operations","Operations","Operasyon",["NextSupport:SP","NextNotify:NF","NextStorage:ST"]],
    ["analysis","Analysis & System","Analiz ve Sistem",["NextLife:LF","NextDesign:ND","NextLog:LG","NextAI:AI","NextHuman:NH","NextContribution:CT"]],
    ["developer","Developer","Geliştirici",["NextDeveloper:DV"]],
    ["governance","Security & Governance","Güvenlik ve Yönetişim",["NextShield:SH","NextLedger:NL"]]
  ];
  const phase=[
    ["not_started","waiting","Not started","Başlamadı"],
    ["error","failed","Error","Hata"],
    ["fetching","downloading","Downloading","İndiriliyor"],
    ["installing","starting","Installing","Kuruluyor"],
    ["checking","checking","Checking","Denetleniyor"],
    ["healthy","ready","Healthy","Sağlıklı"]
  ];
  const blockers={
    REGISTRY_IMAGE_UNVERIFIED:["GitHub registry image not verified","GitHub imajı doğrulanmadı"],
    JAVA_RUNTIME_UNVERIFIED:["Java image and runtime not verified","Java imajı ve çalışma testi doğrulanmadı"]
  };
  function model(progress, locale){
    const local=locale==="tr", index=local?1:0;
    const facts=new Map(progress.map(item=>[item.module,item]));
    return groups.map(([id,en,tr,products])=>({
      id, title:local?tr:en,
      cards:products.filter(product=>facts.has(product.split(":")[0])).map(product=>{
        const [name,icon]=product.split(":");
        const item=facts.get(name);
        const state=phase.find(row=>row[0]===item.phase)||phase[1];
        return {name,icon,state:state[1],label:state[index+2],
          blocker:Object.hasOwn(blockers,item.blocker)?blockers[item.blocker][index]:null};
      })
    })).filter(group=>group.cards.length);
  }
  function render(target, progress, locale){
    const create=(tag,cls,text)=>{
      const node=target.ownerDocument.createElement(tag);
      if(cls)node.className=cls;
      if(text)node.textContent=text;
      return node;
    };
    target.replaceChildren(...model(progress,locale).map(group=>{
      const section=create("section","module-category");
      const title=create("h4","module-category-title",group.title);
      title.id=target.id+"-"+group.id;
      section.setAttribute("aria-labelledby",title.id);
      const list=create("ul","module-cards");
      group.cards.forEach(({name,icon,state,label,blocker})=>{
        const card=create("li","module-card");
        const head=create("div","module-card-head");
        const initials=create("span","module-card-icon",icon);
        initials.setAttribute("aria-hidden","true");
        head.append(initials,create("strong","module-card-title",name));
        const badge=create("span","progress-badge",label);
        badge.dataset.state=state;
        card.append(head,badge);
        if(blocker)card.append(create("p","module-card-note",blocker));
        list.append(card);
      });
      section.append(title,list);
      return section;
    }));
  }
  return {model,render};
})();
if(typeof module!=="undefined")module.exports=nextSetupModuleCards;
