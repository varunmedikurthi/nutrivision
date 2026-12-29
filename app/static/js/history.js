"use strict";
(() => {
  let page = 1;
  const list = $("#list");
  async function load() {
    const q = new URLSearchParams({ page, size: 10 });
    for (const [k, id] of [["from", "from"], ["to", "to"], ["type", "ftype"]]) if ($("#" + id).value) q.set(k, $("#" + id).value);
    let d; try { d = await api("/meal-history?" + q); } catch (e) { return toast(e.message, true); }
    if (page > 1 && !d.meals.length) { page--; return load(); }
    $("#count").textContent = d.total ? `${d.total} ${d.total === 1 ? "meal" : "meals"}` : "";
    list.replaceChildren(); let last;
    for (const m of d.meals) {
      if (m.date !== last) list.append(h("h2", { class: "day" }, niceDate(last = m.date)));
      list.append(card(m));
    }
    if (!d.meals.length) list.append(h("div", { class: "empty" }, h("p", {}, [...q.keys()].length > 2 ? "No meals match these filters. Try a wider date range." : "You have not saved a meal yet."), h("a", { class: "btn tight", href: "/analyse" }, "Analyse a meal")));
    $("#pager").replaceChildren(...(d.pages > 1 ? [h("button", { class: "btn line tight", disabled: page <= 1, onclick() { page--; load(); } }, "Newer"), h("span", {}, `Page ${page} of ${d.pages}`), h("button", { class: "btn line tight", disabled: page >= d.pages, onclick() { page++; load(); } }, "Older")] : []));
  }
  function card(m) {
    const box = h("article", { class: "panel", style: { margin: "14px 0" } });
    const why = i => [i.corrected_from ? `You corrected this from ${i.corrected_from}.` : i.confidence != null ? `Model ${Math.round(i.confidence * 100)}% sure.` : "Added by hand.",
      { assumed: "Assumed serving.", reference: "Weight from a reference object.", manual: "Weight you entered." }[i.weight_source]].join(" ");
    box.append(h("div", { class: "meal", style: { padding: "0 0 14px" } }, mealThumb(m), h("div", {}, h("h3", {}, cap(m.type)), h("div", { class: "small muted num" }, MACROS.map(x => `${x.name} ${g1(m.totals[x.key])}`).join(", "))), kcal(m.totals.calories)),
      h("div", { class: "scroll" }, h("table", {}, h("tbody", {}, m.items.map(i => h("tr", {}, h("td", {}, i.food.name, h("div", { class: "small muted" }, why(i))), h("td", { class: "r" }, g1(i.weight)), h("td", { class: "r" }, fmt(i.nutrients.calories) + " kcal"), h("td", { class: "r" }, h("button", { class: "link", "aria-label": "Edit " + i.food.name, onclick: () => edit(i, box) }, "Edit"))))))),
      h("button", { class: "link bad", style: { "margin-top": "10px" }, async onclick() {
        if (!await confirmDialog("Delete this meal?", "Its foods and photo will be removed. This cannot be undone.", "Delete meal")) return;
        try { await api("/meals/" + m.meal_id, { method: "DELETE" }); toast("Meal deleted"); load(); } catch (e) { toast(e.message, true); }
      } }, "Delete meal"));
    return box;
  }
  function edit(i, box) {
    let food = i.food;
    const name = h("button", { type: "button", class: "name", async onclick() { const f = await pickFood(); if (f) { food = f; name.textContent = f.name; } } }, food.name);
    const w = h("input", { type: "number", id: "ew", min: "1", max: "5000", step: "any", value: String(i.weight) }), err = h("p", { class: "err", role: "alert" });
    const dlg = h("dialog", { "aria-labelledby": "et", onclose: () => dlg.remove() }, h("form", { class: "stack", style: { gap: "16px" }, novalidate: true, async onsubmit(e) {
      e.preventDefault();
      try { const json = { food_id: food.food_id }; if (w.valueAsNumber !== i.weight) json.weight = w.valueAsNumber || 0; const r = await api("/meal-items/" + i.meal_item_id, { method: "PUT", json }); box.replaceWith(card(r.meal)); dlg.close(); toast("Changes saved"); } catch (x) { err.textContent = x.message; }
    } }, h("h2", { id: "et" }, "Edit food"), h("div", { class: "field" }, h("span", {}, "Food (select to change)"), name), h("div", { class: "field" }, h("label", { for: "ew" }, "Weight in grams"), w), err,
      h("div", { class: "row" }, h("button", { class: "btn" }, "Save changes"), h("button", { type: "button", class: "btn line", onclick: () => dlg.close() }, "Cancel"))));
    document.body.append(dlg); dlg.showModal();
  }
  $("#filters").addEventListener("change", () => { page = 1; load(); });
  $("#filters").addEventListener("submit", e => e.preventDefault());
  load();
})();
