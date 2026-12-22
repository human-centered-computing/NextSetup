'use strict';

const [token, ...parts] = location.hash.slice(1).split('&');
const selection = new URLSearchParams(parts.join('&'));
const selectedId = selection.get('service');
const selectedAction = selection.get('action');
history.replaceState(null, '', location.pathname);
const rows = document.querySelector('#services');
const message = document.querySelector('#message');
const refresh = document.querySelector('#refresh');
const matchedPair = /^[A-Za-z0-9_-]{43}$/.test(token);
const labels = {running: 'Çalışıyor', stopped: 'Durdu', unverified: 'Doğrulanamadı'};
const actions = {start: 'Başlat', stop: 'Durdur'};
let busy = false;
let focusedOnce = false;

function authorization() {
  return {'Authorization': 'Bearer ' + token};
}

function element(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}

function render(services) {
  let focus = null;
  const next = document.createDocumentFragment();
  for (const service of services) {
    const row = element('tr', '');
    const title = element('th', service.id);
    title.scope = 'row';
    const status = element('td', labels[service.state] || labels.unverified);
    const controls = element('td', '');
    for (const action of Object.keys(actions)) {
      if (service[action === 'start' ? 'canStart' : 'canStop'] !== true) continue;
      const button = element('button', actions[action]);
      button.type = 'button';
      button.addEventListener('click', () => operate(service.id, action));
      if (!focusedOnce && service.id === selectedId && action === selectedAction) {
        button.textContent = actions[action] + ' (seçili işlem)';
        focus = button;
      }
      controls.append(button);
    }
    if (service.reason === 'STOP_PROTECTED') controls.append(element('p', 'Durdurma korumalı.'));
    if (!controls.children.length) controls.append(element('span', 'İşlem yok'));
    row.append(title, status, controls);
    next.append(row);
  }
  rows.replaceChildren(next);
  if (focus) {
    focusedOnce = true;
    focus.focus();
  }
}

async function fetchStatus() {
  const response = await fetch('/api/services', {headers: authorization(), cache: 'no-store'});
  if (!response.ok) throw new Error();
  const data = await response.json();
  if (!Array.isArray(data.services)) throw new Error();
  render(data.services);
}

async function reload() {
  if (busy || !matchedPair) return;
  busy = true;
  refresh.disabled = true;
  try {
    await fetchStatus();
    message.textContent = 'Docker durumu alındı.';
  } catch {
    rows.replaceChildren();
    message.textContent = 'Docker durumu doğrulanamadı. Bu, servislerin durduğu anlamına gelmez.';
  } finally {
    refresh.disabled = false;
    busy = false;
  }
}

async function operate(id, action) {
  if (busy) return;
  if (action === 'stop' && !window.confirm(id + ' durdurulsun mu? Modül geçici olarak kullanılamaz; veriler silinmez.')) return;
  busy = true;
  refresh.disabled = true;
  for (const button of rows.querySelectorAll('button')) button.disabled = true;
  message.textContent = id + ' için işlem sürüyor…';
  try {
    const result = await fetch('/api/services/operation', {method: 'POST',
      headers: {...authorization(), 'Content-Type': 'application/json'},
      body: JSON.stringify({id, action, confirm: true})});
    const state = await result.json();
    if (!result.ok || !state.service) throw new Error();
    message.textContent = state.changed
      ? (action === 'start' ? id + ' çalışıyor.' : id + ' durdu. Veriler silinmedi.')
      : id + ' zaten istenen durumdaydı.';
  } catch {
    message.textContent = 'İşlem sonucu doğrulanamadı. Yeni işlem başlatmadan önce durumu kontrol edin.';
  } finally {
    try {
      await fetchStatus();
    } catch {
      rows.replaceChildren();
    }
    refresh.disabled = false;
    busy = false;
  }
}

refresh.addEventListener('click', reload);
if (matchedPair) reload();
else {
  refresh.disabled = true;
  message.textContent = 'Yetkili yerel NextSetup bağlantısı gerekiyor.';
}
