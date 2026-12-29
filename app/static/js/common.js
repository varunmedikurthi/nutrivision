"use strict";
/* Shared helpers. Text always goes in through textContent, never innerHTML, so user data cannot inject markup. */
const $ = (s, r = document) => r.querySelector(s);

function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === "class") e.className = v;
    else if (k === "style") for (const [a, b] of Object.entries(v)) e.style.setProperty(a, b);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && typeof v !== "string") e[k] = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat().filter(k => k != null && k !== false));
  return e;
}
function s(tag, props = {}, ...kids) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(props)) e.setAttribute(k, v);
  e.append(...kids);
  return e;
}

class ApiError extends Error {
  constructor(message, status, fields) { super(message); this.status = status; this.fields = fields || {}; }
}
async function api(path, { method = "GET", json, form } = {}) {
  const headers = { Accept: "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = $("meta[name=csrf-token]").content;
  if (json) headers["Content-Type"] = "application/json";
  let r;
  try {
    r = await fetch("/api" + path, { method, headers, body: json ? JSON.stringify(json) : form, credentials: "same-origin" });
  } catch { throw new ApiError("Could not reach the server. Check your connection and try again.", 0); }
  const data = await r.json().catch(() => ({}));
  if (r.status === 401 && !path.startsWith("/login")) location.href = "/login?next=" + encodeURIComponent(location.pathname);
  if (!r.ok) throw new ApiError(data.error || "Something went wrong. Try again.", r.status, data.fields);
  return data;
}

let toastTimer;
function toast(text, bad) {
  $(".toast")?.remove();
  document.body.append(h("div", { class: "toast" + (bad ? " bad" : ""), role: bad ? "alert" : "status" }, text));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $(".toast")?.remove(), bad ? 6000 : 3500);
}
function showFieldErrors(fields = {}) {
  document.querySelectorAll(".err[id$='-err']").forEach(e => { e.textContent = ""; });
  document.querySelectorAll("[aria-invalid]").forEach(e => e.removeAttribute("aria-invalid"));
  Object.entries(fields).forEach(([k, m], i) => {
    const input = document.getElementById(k), err = document.getElementById(k + "-err");
    if (err) err.textContent = m;
    if (input) { input.setAttribute("aria-invalid", "true"); input.setAttribute("aria-describedby", k + "-err"); if (!i) input.focus(); }
  });
}

const fmt = n => Math.round(n).toLocaleString("en-IN");
const g1 = n => (n < 10 ? Math.round(n * 10) / 10 : Math.round(n)) + " g";
const isoDate = (d = new Date()) => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const niceDate = iso => {
  const t = isoDate(), y = isoDate(new Date(Date.now() - 864e5));
  return iso === t ? "Today" : iso === y ? "Yesterday" : new Date(iso + "T00:00").toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
};
const cap = t => t[0].toUpperCase() + t.slice(1);
const MACROS = [
  { key: "protein", name: "Protein", color: "#df7459" }, { key: "carbohydrates", name: "Carbs", color: "#f0b429" },
  { key: "fat", name: "Fat", color: "#ab92d0" }, { key: "fibre", name: "Fibre", color: "#7fb56d" }];

/* The day as a thali seen from above: one katori per nutrient, filled by area. */
function thali(el, day, goals) {
  const at = [[122, 122], [318, 122], [122, 318], [318, 318]], R = 62;
  let svg = $("svg", el);
  if (!svg) {
    svg = s("svg", { viewBox: "0 0 440 440", role: "img" },
      s("circle", { cx: 220, cy: 220, r: 214, fill: "#c9d4d8" }), s("circle", { cx: 220, cy: 220, r: 204, fill: "#e6edef" }), s("circle", { cx: 220, cy: 220, r: 196, fill: "none", stroke: "#cfdadd", "stroke-width": 2 }));
    MACROS.forEach((m, i) => {
      const [x, y] = at[i];
      svg.append(s("circle", { cx: x, cy: y, r: R + 6, fill: "#b4c2c7" }), s("circle", { cx: x, cy: y, r: R, fill: "#f7fafb" }),
        s("circle", { cx: x, cy: y, r: 0, fill: m.color, class: "fill", id: "f-" + m.key }), s("text", { x, y: y - 6, class: "lab" }, m.name), s("text", { x, y: y + 16, class: "val", id: "v-" + m.key }));
    });
    svg.append(s("text", { x: 220, y: 224, class: "big", id: "v-cal" }), s("text", { x: 220, y: 248, class: "lab", id: "v-goal" }));
    el.append(svg);
  }
  MACROS.forEach(m => {
    const p = Math.min(day[m.key] / goals[m.key], 1);
    requestAnimationFrame(() => $("#f-" + m.key, svg).style.setProperty("r", R * Math.sqrt(p) + "px"));
    $("#v-" + m.key, svg).textContent = `${Math.round(day[m.key])} / ${goals[m.key]} g`;
  });
  $("#v-cal", svg).textContent = fmt(day.calories);
  $("#v-goal", svg).textContent = `of ${fmt(goals.calories)} kcal`;
  svg.setAttribute("aria-label", `${fmt(day.calories)} of ${fmt(goals.calories)} kcal. ` + MACROS.map(m => `${m.name} ${Math.round(day[m.key])} of ${goals[m.key]} g`).join(", "));
}

function mealThumb(m) {
  return m.image ? h("img", { class: "thumb", src: m.image, alt: "", loading: "lazy", width: "76", height: "76" })
    : h("span", { class: "thumb", "aria-hidden": "true" }, "No photo");
}
function kcal(n) { return h("span", { class: "kcal num" }, fmt(n), h("span", {}, " kcal")); }

/* Search dialog over the nutrition table. Resolves to a food, or null when closed. */
let foodList;
async function pickFood(title = "Choose a food") {
  try { foodList ??= (await api("/foods")).foods; } catch (e) { toast(e.message, true); return null; }
  return new Promise(done => {
    const list = h("ul", { class: "picks" }), box = h("input", { type: "search", id: "foodq", autocomplete: "off", oninput: draw });
    let picked = null;
    const dlg = h("dialog", { "aria-labelledby": "picktitle", onclose() { dlg.remove(); done(picked); } },
      h("div", { class: "row between" }, h("h2", { id: "picktitle" }, title), h("button", { class: "link", onclick: () => dlg.close() }, "Close")),
      h("div", { class: "field", style: { "margin-top": "14px" } }, h("label", { for: "foodq" }, "Search by name"), box), list);
    function draw() {
      const words = box.value.toLowerCase().split(/\s+/).filter(Boolean);
      const hits = foodList.filter(f => words.every(w => f.name.toLowerCase().includes(w)));
      list.replaceChildren(...(hits.length ? hits.map(f => h("li", {}, h("button", { type: "button", onclick() { picked = f; dlg.close(); } }, h("span", {}, f.name), h("span", { class: "muted num small" }, fmt(f.per_100g.calories) + " kcal / 100 g"))))
        : [h("li", { class: "muted", style: { padding: "14px 6px" } }, "No food matches. Try a shorter word.")]));
    }
    document.body.append(dlg); draw(); dlg.showModal(); box.focus();
  });
}
function confirmDialog(title, text, action) {
  return new Promise(done => {
    let yes = false;
    const dlg = h("dialog", { "aria-labelledby": "ctitle", onclose() { dlg.remove(); done(yes); } }, h("h2", { id: "ctitle" }, title), h("p", { style: { margin: "10px 0 20px" } }, text),
      h("div", { class: "row" }, h("button", { class: "btn bad", onclick() { yes = true; dlg.close(); } }, action), h("button", { class: "btn line", onclick: () => dlg.close() }, "Cancel")));
    document.body.append(dlg); dlg.showModal();
  });
}
