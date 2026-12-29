"use strict";
(() => {
  const day = $("#day"), days = $("#days"); day.value = day.max = isoDate();
  const rows = [{ key: "calories", name: "Calories", unit: "kcal", color: "#4a2263" }, ...MACROS.map(m => ({ ...m, name: m.name === "Carbs" ? "Carbohydrates" : m.name, unit: "g" }))];
  async function load() {
    if (!day.value) return;
    let d; try { d = await api(`/nutrition-summary?date=${day.value}&days=${days.value}`); } catch (e) { return toast(e.message, true); }
    $("#daytitle").textContent = niceDate(d.date);
    $("#daytable").replaceChildren(...rows.map(r => h("tr", {}, h("td", {}, h("span", { class: "swatch", style: { background: r.color } }), r.name), h("td", { class: "r" }, `${fmt(d.day[r.key])} ${r.unit}`), h("td", { class: "r" }, `${fmt(d.goals[r.key])} ${r.unit}`), h("td", { class: "r" }, Math.round(100 * d.day[r.key] / d.goals[r.key]) + "%"))));
    const t = ["breakfast", "lunch", "snack", "dinner"];
    draw("bymeal", { type: "bar", data: { labels: t.map(cap), datasets: [{ label: "Calories", data: t.map(k => d.by_meal_type[k].calories), backgroundColor: "#4a2263", borderRadius: 5, maxBarThickness: 54 }] }, options: { scales: axes("kcal"), plugins: { legend: { display: false } } } });
    calorieChart("cal", d.days, d.goals.calories);
    $("#avg").textContent = d.days_logged ? `Average ${fmt(d.average.calories)} kcal over ${d.days_logged} logged ${d.days_logged === 1 ? "day" : "days"}.` : "No meals logged in this period.";
    draw("macro", { type: "bar", data: { labels: d.days.map(x => shortDay(x.date)), datasets: MACROS.map(m => ({ label: m.name, data: d.days.map(x => x[m.key]), backgroundColor: m.color, borderColor: "#fff", borderWidth: { top: 2 }, maxBarThickness: 44 })) }, options: { interaction: { mode: "index" }, scales: axes("grams", true), plugins: { legend: { position: "bottom", labels: { boxWidth: 14, boxHeight: 10 } } } } });
    $("#top").replaceChildren(...(d.top_foods.length ? d.top_foods.map(f => h("tr", {}, h("td", {}, f.name), h("td", { class: "r" }, f.times), h("td", { class: "r" }, fmt(f.calories)))) : [h("tr", {}, h("td", { colspan: "3", class: "muted" }, "Save a meal in this period to see its foods here."))]));
  }
  day.addEventListener("change", load); days.addEventListener("change", load); load();
})();
