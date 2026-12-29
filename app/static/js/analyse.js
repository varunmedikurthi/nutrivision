"use strict";
(() => {
  const COLORS = ["#f0b429", "#7fb56d", "#df7459", "#ab92d0", "#6fc3d6", "#f29ac0", "#c5d86d", "#e8c9a0"];
  let file = null, analysis = null, items = [], url = null, stream = null, mode = null, line = null, uid = 0, run = 0, dirty = false;
  const show = (id, v) => { $("#" + id).hidden = !v; }, stage = $("#stage"), over = $("#over");

  /* ---------- choosing a photo ---------- */
  $("#choose").onclick = $("#other").onclick = () => $("#file").click();
  $("#file").onchange = e => { if (e.target.files[0]) preview(e.target.files[0]); e.target.value = ""; };
  const drop = $("#drop");
  ["dragover", "dragenter"].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => { if (e.dataTransfer.files[0]) preview(e.dataTransfer.files[0]); });
  addEventListener("paste", e => { const f = [...e.clipboardData?.files || []].find(x => x.type.startsWith("image/")); if (f && !analysis) preview(f); });
  function preview(f) {
    if (!/\.(jpe?g|png)$/i.test(f.name)) return toast("Use a JPG, JPEG or PNG photo.", true);
    if (f.size > 10 * 2 ** 20) return toast("That photo is over 10 MB. Choose a smaller one.", true);
    reset(); file = f; url = URL.createObjectURL(f); $("#photo").src = url;
    show("start", false); show("cam", false); show("work", true); show("photo-side", true); show("preview-actions", true); show("again", true);
    $("#go").focus();
  }
  function reset() {
    run++; analysis = null; items = []; line = null; setMode(null); if (url) URL.revokeObjectURL(url); url = null; file = null; dirty = false;
    ["results", "tools", "busy", "heat", "again", "work", "scale"].forEach(i => show(i, false)); $("#t-heat").setAttribute("aria-pressed", "false"); show("start", true); paint();
  }
  $("#again").onclick = async () => { if (!dirty || await confirmDialog("Leave this meal?", "It has not been saved.", "Leave without saving")) reset(); };
  addEventListener("beforeunload", e => { if (dirty) e.preventDefault(); });

  /* ---------- camera ---------- */
  $("#camera").onclick = async () => {
    try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1600 } } }); }
    catch (e) { return toast(!navigator.mediaDevices ? "The camera needs HTTPS or localhost. Choose a photo instead." : e.name === "NotAllowedError" ? "Camera access is blocked. Allow it in your browser, or choose a photo." : "No camera was found. Choose a photo instead.", true); }
    $("#video").srcObject = stream; show("start", false); show("cam", true); $("#shoot").focus();
  };
  const stopCam = () => { stream?.getTracks().forEach(t => t.stop()); stream = null; show("cam", false); };
  $("#camstop").onclick = () => { stopCam(); show("start", true); };
  addEventListener("pagehide", stopCam);
  $("#shoot").onclick = () => {
    const v = $("#video"); if (!v.videoWidth) return;
    const c = h("canvas"); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext("2d").drawImage(v, 0, 0);
    c.toBlob(b => { stopCam(); preview(new File([b], "camera.jpg", { type: "image/jpeg" })); }, "image/jpeg", .92);
  };

  /* ---------- analysis ---------- */
  const wrap = i => ({ ...i, id: ++uid, color: COLORS[(uid - 1) % COLORS.length], original: i.food.food_id });
  $("#go").onclick = async () => {
    const mine = ++run, form = new FormData(); form.append("image", file, file.name);
    show("busy", true); $("#go").disabled = true; uid = 0;
    try {
      const r = await api("/analyze-food", { method: "POST", form });
      if (mine !== run) return;
      analysis = r.analysis; items = r.items.map(wrap); $("#heat").src = r.heatmap; dirty = items.length > 0;
      show("preview-actions", false); show("tools", true); show("results", true); verdict(r.state); render();
    } catch (e) { if (mine === run) toast(e.message, true); }
    finally { if (mine === run) show("busy", false); $("#go").disabled = false; }
  };
  function verdict(state) {
    const n = items.length, doubt = items.filter(i => i.state !== "confident").length;
    $("#verdict").textContent = state === "not_food" ? "No food was found in this photo. If there is some, box it on the photo or add it by name."
      : state === "unknown" ? "The model does not recognise this well. It may be a food it was not trained on. Check the guess below, or choose the right food."
      : `Found ${n} ${n === 1 ? "food" : "foods"}. ` + (doubt ? `The model is unsure about ${doubt === n ? (n === 1 ? "it" : "all of them") : doubt}, so check the name.` : "Check the names and weights before saving.");
  }
  $("#manual").onclick = async () => { const f = await pickFood(); if (!f) return; reset(); show("start", false); show("work", true); show("photo-side", false); show("results", true); show("again", true); $("#verdict").textContent = "Set each weight, then save the meal."; addFood(f); };
  $("#add").onclick = async () => { const f = await pickFood("Add a food"); if (f) addFood(f); };
  function addFood(f) { items.push(wrap({ food: f, confidence: null, alternatives: [], boxes: [], count: 1, weight: f.serving.grams, weight_source: "assumed" })); dirty = true; render(); }

  /* ---------- result list ---------- */
  const nut = i => Object.fromEntries(Object.entries(i.food.per_100g).map(([k, v]) => [k, v * i.weight / 100]));
  function setFood(i, f) { if (i.weight_source === "assumed") i.weight = f.serving.grams * i.count; i.food = f; dirty = true; render(); }
  const sourceText = i => i.weight_source === "assumed" ? `Assumed: ${i.count > 1 ? i.count + " × " : ""}${i.food.serving.label}` : i.weight_source === "reference" ? `Estimated from your reference, likely ${i.low} to ${i.high} g` : "Weight you entered";
  function render() {
    $("#items").replaceChildren(...items.map(i => {
      const changed = i.food.food_id !== i.original, k = h("span", { class: "kcal num" }), src = h("span", { class: "small muted" }), mac = h("div", { class: "macro num" });
      const refresh = () => { const n = nut(i); k.replaceChildren(fmt(n.calories), h("span", {}, " kcal")); src.textContent = sourceText(i); mac.replaceChildren(...MACROS.map(m => h("div", {}, h("b", {}, g1(n[m.key])), m.name))); totals(); };
      const w = h("input", { type: "number", id: "w" + i.id, min: "1", max: "5000", step: "any", inputmode: "decimal", value: String(i.weight), oninput() { i.weight = w.valueAsNumber || 0; i.weight_source = "manual"; dirty = true; refresh(); } });
      const el = h("div", { class: "item" },
        h("div", { class: "item-top" }, h("button", { class: "name", title: "Change food", async onclick() { const f = await pickFood("Change food"); if (f) setFood(i, f); } }, i.boxes.length ? h("span", { class: "swatch", style: { background: i.color } }) : null, i.food.name, h("span", { class: "sr" }, ", change food")), k),
        i.confidence == null ? h("span", { class: "small muted" }, "Added by you") : changed ? h("span", { class: "small muted" }, "You changed the model's guess") :
          h("div", { class: "meter" }, h("span", {}, `${Math.round(i.confidence * 100)}% sure`), h("i", { style: { "--v": i.confidence * 100 + "%", "--c": i.state === "confident" ? "#2f6b3c" : "#c98a00" } })),
        i.confidence != null && !changed && i.state !== "confident" && i.alternatives.length ? h("div", {}, h("p", { class: "small", style: { "margin-bottom": "7px" } }, "Or is it one of these?"), h("div", { class: "chips" }, i.alternatives.map(a => h("button", { class: "chip", onclick: () => setFood(i, a.food) }, a.food.name)))) : null,
        h("div", { class: "row between" }, h("div", { class: "grams" }, h("label", { for: "w" + i.id, class: "sr" }, "Weight of " + i.food.name + " in grams"), w, h("span", {}, "g")), src), mac,
        h("div", {}, h("button", { class: "link small", "aria-label": "Remove " + i.food.name, onclick() { items = items.filter(x => x !== i); render(); } }, "Remove")));
      refresh(); return el;
    }), ...(items.length ? [] : [h("p", { class: "muted" }, "No foods yet.")]));
    totals(); paint();
  }
  function totals() {
    const t = items.map(nut).reduce((a, n) => { for (const k in n) a[k] = (a[k] || 0) + n[k]; return a; }, { calories: 0, protein: 0, carbohydrates: 0, fat: 0, fibre: 0 });
    $("#sum").replaceChildren(h("div", { class: "item-top" }, h("h2", {}, "Whole meal, estimated"), kcal(t.calories)), h("div", { class: "macro num" }, MACROS.map(m => h("div", {}, h("b", {}, g1(t[m.key])), m.name))));
    $("#savebtn").disabled = !items.length;
  }

  /* ---------- drawing on the photo ---------- */
  function paint(temp) {
    over.replaceChildren(); $("#tags").replaceChildren();
    const rect = (b, c, dash) => s("rect", { x: b[0] * 1000, y: b[1] * 1000, width: (b[2] - b[0]) * 1000, height: (b[3] - b[1]) * 1000, class: "box", stroke: c, ...(dash ? { "stroke-dasharray": "8 6" } : {}) });
    for (const i of items) i.boxes.forEach((b, n) => { over.append(rect(b, i.color)); if (!n) $("#tags").append(h("span", { class: "tag", style: { left: b[0] * 100 + "%", top: b[1] * 100 + "%", background: i.color } }, i.food.name + (i.count > 1 ? ` × ${i.count}` : ""))); });
    if (temp) over.append(rect(temp, "#fff", true));
    if (line) over.append(...["#2a1736", "#fff"].map((c, n) => s("line", { x1: line[0] * 1000, y1: line[1] * 1000, x2: line[2] * 1000, y2: line[3] * 1000, stroke: c, class: "box", style: `stroke-width:${n ? 3 : 7}` })));
  }
  function setMode(m) {
    mode = mode === m ? null : m;
    $("#t-box").setAttribute("aria-pressed", mode === "box"); $("#t-line").setAttribute("aria-pressed", mode === "line"); stage.classList.toggle("draw", !!mode);
    show("hint", !!mode); $("#hint").textContent = mode === "box" ? "Drag a box around one food on the photo." : "Drag a line across something whose size you know, such as your plate from edge to edge.";
    if (mode !== "line") { show("scale", false); if (line) { line = null; paint(); } }
  }
  $("#t-box").onclick = () => setMode("box"); $("#t-line").onclick = () => setMode("line");
  $("#t-heat").onclick = e => { const on = $("#heat").hidden; show("heat", on); e.currentTarget.setAttribute("aria-pressed", on); };
  const pos = e => { const r = stage.getBoundingClientRect(), c = v => Math.min(1, Math.max(0, v)); return [c((e.clientX - r.left) / r.width), c((e.clientY - r.top) / r.height)]; };
  let from = null;
  stage.addEventListener("pointerdown", e => { if (!mode || !analysis || !$("#busy").hidden) return; e.preventDefault(); stage.setPointerCapture(e.pointerId); from = pos(e); });
  stage.addEventListener("pointermove", e => { if (!from) return; const p = pos(e); if (mode === "line") { line = [...from, ...p]; paint(); } else paint(order(from, p)); });
  stage.addEventListener("pointercancel", () => { from = null; paint(); });
  stage.addEventListener("pointerup", async e => {
    if (!from) return; const a = from, p = pos(e); from = null;
    if (mode === "line") { line = [...a, ...p]; paint(); show("scale", true); return; }
    const box = order(a, p); if (box[2] - box[0] < .04 || box[3] - box[1] < .04) { paint(); return toast("Draw a bigger box around the food.", true); }
    const mine = run; show("busy", true);
    try {
      const r = await api("/analyze-region", { method: "POST", json: { analysis, box } }); if (mine !== run) return;
      items.push(wrap(r.item)); dirty = true; setMode(null); render();
      toast(r.state === "not_food" ? "That area does not look like food. Check the name." : r.state === "confident" ? "Added " + r.item.food.name : "Added a guess. Check the name.");
    } catch (x) { if (mine === run) { paint(); toast(x.message, true); } } finally { if (mine === run) show("busy", false); }
  });
  const order = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])];
  $("#ref").onchange = e => { $("#cm").value = e.target.value; if (!e.target.value) $("#cm").focus(); };
  $("#scale").onsubmit = async e => {
    e.preventDefault(); const seen = items.filter(i => i.proof);
    if (!seen.length) return toast("There is no recognised food on the photo to weigh.", true);
    try {
      const r = await api("/estimate-portion", { method: "POST", json: { analysis, line, length_cm: $("#cm").valueAsNumber || 0, items: seen.map(i => ({ proof: i.proof, food_id: i.food.food_id })) } });
      seen.forEach((i, n) => Object.assign(i, r.items[n], { weight_source: "reference" })); dirty = true; setMode(null); render(); toast("Weights estimated from your reference");
    } catch (x) { toast(x.message, true); }
  };

  /* ---------- saving ---------- */
  const hr = new Date().getHours(); $("#type").value = hr < 11 ? "breakfast" : hr < 16 ? "lunch" : hr < 19 ? "snack" : "dinner";
  $("#date").value = $("#date").max = isoDate();
  $("#save").onsubmit = async e => {
    e.preventDefault(); $("#savebtn").disabled = true;
    try {
      await api("/meals", { method: "POST", json: { analysis, type: $("#type").value, date: $("#date").value, items: items.map(i => ({ food_id: i.food.food_id, weight: i.weight, weight_source: i.weight_source, proof: i.proof })) } });
      dirty = false; location.href = "/dashboard";
    } catch (x) { toast(x.message, true); $("#savebtn").disabled = false; }
  };
})();
