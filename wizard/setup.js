"use strict";
const form = document.querySelector("form");
const result = document.querySelector("#result");
const domain = document.querySelector("#domain");
const guide = document.querySelector("#guide");
const chosen = () => new FormData(form).get("profile");
form.addEventListener("input", () => {
  document.querySelector("#domainbox").hidden = chosen() !== "default";
  result.hidden = true;
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const profile = chosen();
  const submittedDomain = profile === "default" ? domain.value : "";
  const button = form.querySelector("button");
  const title = document.querySelector("#heading");
  const summary = document.querySelector("#summary");
  const next = document.querySelector("#next");
  button.disabled = true; guide.hidden = true;
  summary.textContent = ""; next.textContent = "";
  title.textContent = "Doğrulanıyor…"; result.hidden = false;
  try {
    const response = await fetch("/api/verify", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({profile, domain:submittedDomain})});
    const data = await response.json();
    if (profile !== chosen() || (profile === "default" && submittedDomain !== domain.value)) return;
    if (!response.ok) throw new Error(data.error);
    title.textContent = data.label + " · " + data.domain;
    summary.textContent = data.dockerStatus;
    next.textContent = data.pilotAvailable ? "Bu adım yalnızca çekirdek testi içindir. Tam 16 modüllü kurulum henüz doğrulanmadı." :
      profile === "harran" ? "Tam Harran kurulumu henüz doğrulanmadı. Bu ekran kurum hesabınızı veya erişiminizi doğrulamadı." :
      profile === "sanliurfa" ? "Profil yalnızca şablon. Kurulum başlamayacak." : "Docker hazır olduğunda tekrar doğrulayın.";
    guide.hidden = !data.pilotAvailable;
  } catch (error) {
    title.textContent = "Doğrulanamadı"; summary.textContent = error.message;
  } finally { button.disabled = false; }
});
