"use strict";
function buildSetupSummary(target, profile, state, readiness, review, sourceState) {
  const report = {
    schemaVersion: 1,
    target: target === "remote" ? "remote" : "local",
    profile: profile === "harran.edu.tr" ? "harran" : profile === "default" ? "default" : "institution-reference",
    done: [], next: [], blocked: [], approvalRequired: [],
    instructions: "https://github.com/human-centered-computing/nexthumanai/blob/main/Modules/NextSetup/README.md"
  };
  if (report.target === "remote") {
    report.blocked.push("This wizard does not connect to remote servers. Remote Harran is not verified.");
    report.next.push("For NextLife Default only, open https://github.com/human-centered-computing/NextSetup/blob/main/docs/installer/remote-linux.md and run on the authorized Linux server.");
    report.next.push("Verify authorized SSH access, server Docker Compose, DNS, HTTPS, firewall and backups.");
    report.approvalRequired.push("Approve the exact target and changes only after a remote release is validated.");
  } else if (report.profile === "harran" && sourceState && sourceState !== "waiting") {
    if (sourceState === "browser_review_pending") {
      report.done.push("The development core responded to local checks.");
      report.next.push("Verify sign-in and check NextMonitor in the browser.");
    } else if (sourceState === "running") {
      report.next.push("Wait for the running installation; do not start another.");
    } else {
      report.blocked.push("The local Harran installation stopped before verification.");
      report.next.push("Ask for the visible error label and diagnose before retrying.");
    }
  } else if (readiness === "SELECTED_RUNTIME_NOT_VERIFIED") {
    report.done.push("Reviewed module selection; no installation was started.");
    report.blocked.push("No verified runtime is available for the selected modules in this wizard.");
    report.next.push("Verify a release that matches the reviewed selection before attempting installation.");
  } else if (report.profile !== "default") {
    const reasons={
      REFERENCE_ONLY:"This institution is listed as a reference.",
      NEXTCONFIG_UNAVAILABLE:"Private NextConfig access could not be verified.",
      PACKAGE_MISSING:"The Harran installation package is missing.",
      PACKAGE_INVALID:"The installation package did not pass validation.",
      PACKAGE_INCOMPLETE:"Required images are missing from the package.",
      RUNTIME_NOT_VERIFIED:"The installable runtime has not been verified."
    };
    report.done.push("Institution profile selected; no institution services started.");
    report.blocked.push(Object.prototype.hasOwnProperty.call(reasons, readiness) ? reasons[readiness] : "The institution release has not been verified.");
    report.next.push(readiness==="NEXTCONFIG_UNAVAILABLE"?"Verify GitHub CLI read access to NextConfig on this computer.":"Check the authorized installation release before retrying.");
  } else if (state === "core_verified") {
    report.done.push("The Default core passed local service checks.");
    if (review === "confirmed") report.done.push("The operator confirmed browser sign-in and sign-out.");
    else report.next.push("Open NextLife and confirm browser sign-in and sign-out.");
    report.next.push("Continue installation or updates in NextSetup. NextMonitor observes service status only.");
  } else if (state === "failed" || state === "report_failed") {
    report.blocked.push("NextSetup did not complete local validation.");
    report.next.push("Check the setup screen and correct the failure before retrying.");
  } else if (state === "starting_core" || state === "starting_landing") {
    report.next.push("Wait for NextSetup validation before continuing.");
  } else if (state === "awaiting_landing_confirmation") {
    report.done.push("The local landing page started.");
    report.approvalRequired.push("Confirm the landing page opened before starting the remaining services.");
  } else {
    report.next.push("Review the selected local profile and the changes shown in NextSetup.");
    report.approvalRequired.push("Approve setup before starting Docker services.");
  }
  return report;
}
function buildAISetupCommand(context = {}) {
  const choices = [];
  if (context.target === "local" || context.target === "remote") choices.push("Target: " + context.target);
  if (["en","tr","de","ar","ku","es","zh-CN","ja"].includes(context.language))
    choices.push("Use this language: " + context.language);
  if (context.target === "local") {
    if (context.profile === "default") {
      choices.push("Profile: NextLife Default");
      if (context.customDomainChosen === true)
        choices.push("A custom domain was entered. Do not repeat the question if already confirmed locally; never read or disclose an unshared domain.");
    } else if (context.profile === "institution") {
      const country=typeof context.country==="string" && /^[a-z]{2}$/.test(context.country) ? context.country : "";
      const domain=typeof context.publicInstitution==="string" && /^(?:[a-z0-9-]+\.)+[a-z]{2,}$/.test(context.publicInstitution) && context.publicInstitution.length<=253 ? context.publicInstitution : "";
      if (country) choices.push("Catalog country: " + country);
      if (domain) choices.push("Public catalog institution: " + domain);
    }
  }
  return [
    "Use the latest NextHumanAI NextSetup module:",
    "https://github.com/human-centered-computing/nexthumanai/blob/main/Modules/NextSetup/README.md",
    ...(choices.length ? ["Already selected:", ...choices] : []),
    "Read the module and current official NextSetup release. Ask only for missing target (this computer or a remote server), profile and supported configuration choices. Honor the selections above unless I change them.",
    ...([0,1,2,3,4].includes(context.step) ? ["Setup step index: " + context.step + " (0 is profile selection)."] : []),
    ...(["starting_landing","starting_core","awaiting_landing_confirmation","core_verified","failed","report_failed","running","browser_review_pending","port_occupied","local_hosts_required","docker_network_capacity"].includes(context.state) ? ["Current setup status: " + context.state + ". Do not restart a running installation."] : []),
    "If I report a problem, ask only for missing details such as the visible error, system and failed step. Start with read-only checks. Explain the cause, the proposed fix and how to undo it.",
    ...(context.target === "remote" ? ["Use the supported NextLife Default Linux path only: https://github.com/human-centered-computing/NextSetup/blob/main/docs/installer/remote-linux.md. Do not switch from an institutional profile to Default without asking me."] : []),
    "Show the exact proposed commands and effects before I approve them. Only proceed with a validated installation path after my approval. If you cannot access the machine, give me the supported commands and wait for the results.",
    "At the end, show verified work, the prioritized next actions, blockers and any approvals needed. Never ask me to paste passwords, tokens, private setup links or raw logs."
  ].join("\n");
}
function buildLocalHttpsCommand(locale) {
  const supported = new Set(["en", "tr", "de", "ar", "ku", "es", "zh-CN", "ja"]);
  const language = supported.has(locale) ? locale : "en";
  const guide = "https://github.com/human-centered-computing/nexthumanai/blob/main/Modules/NextSetup/README.md";
  return language === "tr" ? [
    "NextHumanAI: Bu bilgisayardaki NextLife yerel HTTPS sorununu teşhis et.",
    "NextSetup rehberi: " + guide,
    "İşletim sistemini, tarayıcıyı ve hata kodunu yalnızca eksikse sor. Önce Docker servisini ve 80/443 portlarını, adresin bu bilgisayara çözümlenmesini, sertifikanın alan adı, geçerlilik ve güven durumunu salt okunur olarak ayrı ayrı denetle.",
    "Değişiklik gerekiyorsa tam olarak neyin değişeceğini ve nasıl geri alınacağını göster; onayımı almadan uygulama. Yalnız doğrulanmış yerel sertifikayı kullan. HTTPS doğrulamasını kapatma, canlı DNS'e veya uzak sistemlere dokunma.",
    "Bu bilgisayara erişimin yoksa güvenli adımları ver. Onarım sonrası hem NextLife hem NextID'yi tarayıcıda doğrula; test etmediğin şeyi başarılı gösterme. Parola, özel anahtar, oturum bağlantısı veya ham kayıt isteme."
  ].join("\n") : [
    "NextHumanAI: Diagnose NextLife's local HTTPS problem on this computer. Reply in language: " + language,
    "NextSetup guide: " + guide,
    "Ask for the OS, browser and error code only if missing. First check Docker, ports 80/443, loopback host resolution, and certificate names, expiry and trust separately, read-only.",
    "Before changing anything show the exact scope and undo steps and obtain my approval. Trust only the verified local certificate; do not disable TLS checks, change public DNS or act on remote systems.",
    "If you cannot access this computer, give safe supported steps. Verify both NextLife and NextID in the browser after any repair. Never ask for passwords, private keys, private setup links or raw logs."
  ].join("\n");
}
if (typeof module === "object" && module.exports) {
  module.exports = buildSetupSummary;
  module.exports.buildAISetupCommand = buildAISetupCommand;
  module.exports.buildLocalHttpsCommand = buildLocalHttpsCommand;
}
