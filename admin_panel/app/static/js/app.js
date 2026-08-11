function toast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  const text = document.createElement("span");
  text.textContent = message;
  const close = document.createElement("button");
  close.className = "toast-close";
  close.innerHTML = "&times;";
  close.addEventListener("click", () => el.remove());
  el.appendChild(text);
  el.appendChild(close);
  container.appendChild(el);
  setTimeout(() => el.remove(), 4500);
}

async function api(url, options = {}) {
  const opts = { headers: {}, ...options };
  if (opts.body && typeof opts.body !== "string") {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(opts.body);
  }
  const resp = await fetch(url, opts);
  let data = null;
  const text = await resp.text();
  if (text) {
    try { data = JSON.parse(text); } catch (e) { data = null; }
  }
  if (resp.status === 401) {
    window.location.href = "/login";
    throw new Error("Sessiya tugagan");
  }
  if (!resp.ok) {
    const message = data && data.detail ? data.detail : `Xatolik (${resp.status})`;
    throw new Error(message);
  }
  return data;
}

function fmtMoney(value) {
  return new Intl.NumberFormat("uz-UZ").format(value || 0) + " so'm";
}

function fmtDate(value) {
  if (!value) return "—";
  const parts = String(value).split("-");
  if (parts.length !== 3) return value;
  return `${parts[2]}.${parts[1]}.${parts[0]}`;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str == null ? "" : String(str);
  return div.innerHTML;
}

function openModal(id) { document.getElementById(id).classList.add("open"); }
function closeModal(id) { document.getElementById(id).classList.remove("open"); }

function confirmDialog(message, onConfirm) {
  const overlay = document.getElementById("confirm-overlay");
  const text = document.getElementById("confirm-text");
  if (!overlay) return;
  text.textContent = message;
  overlay.classList.add("open");
  const confirmBtn = document.getElementById("confirm-yes");
  const cancelBtn = document.getElementById("confirm-no");
  const cleanup = () => overlay.classList.remove("open");
  confirmBtn.onclick = () => { cleanup(); onConfirm(); };
  cancelBtn.onclick = cleanup;
}

function createPagination(page, pages, onChange) {
  const wrap = document.createElement("div");
  wrap.className = "pagination";
  const prev = document.createElement("button");
  prev.className = "page-btn";
  prev.textContent = "‹ Oldingi";
  prev.disabled = page <= 1;
  prev.addEventListener("click", () => page > 1 && onChange(page - 1));
  const next = document.createElement("button");
  next.className = "page-btn";
  next.textContent = "Keyingi ›";
  next.disabled = page >= pages;
  next.addEventListener("click", () => page < pages && onChange(page + 1));
  const info = document.createElement("span");
  info.className = "page-info";
  info.textContent = `${page} / ${pages}`;
  wrap.append(prev, info, next);
  return wrap;
}

function debounce(fn, ms = 300) {
  let timer;
  return function (...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), ms);
  };
}

async function logout() {
  try { await api("/api/auth/logout", { method: "POST" }); } catch (e) {}
  window.location.href = "/login";
}

function initLayout() {
  const burger = document.getElementById("burger");
  const sidebar = document.getElementById("sidebar");
  if (burger && sidebar) {
    burger.addEventListener("click", () => sidebar.classList.toggle("open"));
  }
  const refreshing = document.getElementById("refresh-today");
  if (refreshing) {
    refreshing.addEventListener("click", () => window.location.reload());
  }
}

document.addEventListener("DOMContentLoaded", initLayout);