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
function buildAISetupCommand() {
  return [
    "Use the latest NextHumanAI NextSetup module:",
    "https://github.com/human-centered-computing/nexthumanai/blob/main/Modules/NextSetup/README.md",
    "Read the module and current official NextSetup release. Ask whether to install on my computer or a remote server, then ask only for missing profile and supported configuration choices.",
    "Show the exact proposed commands and effects before I approve them. Only proceed with a validated installation path after my approval. If you cannot access the machine, give me the supported commands and wait for the results.",
    "At the end, show verified work, the prioritized next actions, blockers and any approvals needed. Never ask me to paste passwords, tokens, private setup links or raw logs."
  ].join("\n");
}
if (typeof module === "object" && module.exports) {
  module.exports = buildSetupSummary;
  module.exports.buildAISetupCommand = buildAISetupCommand;
}
