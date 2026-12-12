"use strict";
function buildSetupSummary(target, profile, state, readiness, review) {
  const report = {
    schemaVersion: 1,
    target: target === "remote" ? "remote" : "local",
    profile: profile === "harran.edu.tr" ? "harran" : profile === "default" ? "default" : "institution-reference",
    done: [], next: [], blocked: [], approvalRequired: [],
    instructions: "https://github.com/human-centered-computing/nexthumanai/blob/main/Modules/NextSetup/README.md"
  };
  if (report.target === "remote") {
    report.blocked.push("This release does not install on remote servers.");
    report.next.push("Verify authorized SSH access, server Docker Compose, DNS, HTTPS, firewall and backups.");
    report.approvalRequired.push("Approve the exact target and changes only after a remote release is validated.");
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
    report.next.push("Verify NextMonitor independently before installing optional modules.");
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
    "Show the exact proposed commands and effects before I approve them. Only proceed with a validated installation path after my approval. If you cannot access the machine, give me the supported commands and wait for the results.",
    "At the end, show verified work, the prioritized next actions, blockers and any approvals needed. Never ask me to paste passwords, tokens, private setup links or raw logs."
  ].join("\n");
}
if (typeof module === "object" && module.exports) {
  module.exports = buildSetupSummary;
  module.exports.buildAISetupCommand = buildAISetupCommand;
}
