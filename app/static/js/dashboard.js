"use strict";
(async () => {
  try {
    const today = isoDate(), [sum, hist] = await Promise.all([api(`/nutrition-summary?days=7&date=${today}`), api("/meal-history?size=4")]);
    thali($("#thali"), sum.day, sum.goals);
    const left = sum.goals.calories - sum.day.calories;
    $("#left").textContent = !sum.day.calories ? "Nothing logged yet today." : left >= 0 ? `${fmt(left)} kcal left of your goal.` : `${fmt(-left)} kcal over your goal.`;
    calorieChart("week", sum.days, sum.goals.calories);
    $("#recent").replaceChildren(...(hist.meals.length ? hist.meals.map(m => h("li", { class: "meal" }, mealThumb(m),
      h("div", {}, h("b", {}, m.items.map(i => i.food.name).join(", ")), h("div", { class: "small muted" }, `${cap(m.type)}, ${niceDate(m.date).toLowerCase().replace(/^\w/, c => niceDate(m.date) === "Today" || niceDate(m.date) === "Yesterday" ? c : c.toUpperCase())}`)), kcal(m.totals.calories)))
      : [h("li", { class: "empty" }, h("p", {}, "Your saved meals will show up here. Start with a photo of your next one."), h("a", { class: "btn tight", href: "/analyse" }, "Analyse a meal"))]));
  } catch (e) { toast(e.message, true); }
})();
