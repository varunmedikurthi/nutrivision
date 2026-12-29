"use strict";
$("#auth").addEventListener("submit", async e => {
  e.preventDefault();
  const f = e.target, btn = $("button", f), data = Object.fromEntries(new FormData(f));
  showFieldErrors(); $("#form-err").textContent = ""; btn.disabled = true;
  try {
    await api("/" + f.dataset.mode, { method: "POST", json: data });
    const next = new URLSearchParams(location.search).get("next") || "";
    location.href = /^\/[a-z]/.test(next) ? next : "/dashboard"; // only paths on this site
  } catch (err) {
    showFieldErrors(err.fields);
    if (!Object.keys(err.fields).length) $("#form-err").textContent = err.message;
    btn.disabled = false;
  }
});
