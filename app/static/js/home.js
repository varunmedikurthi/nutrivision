"use strict";
(() => {
  const el = $("#hero-thali"), at = { dal_tadka: [122, 122], palak_paneer: [318, 122], raita: [122, 318], gulab_jamun: [318, 318] };
  const fill = { dal_tadka: "#e7a227", palak_paneer: "#4f7d3c", raita: "#faf6ea", gulab_jamun: "#f3d9a4" };
  const svg = s("svg", { viewBox: "0 0 440 440", role: "img", "aria-label": "A steel thali with rice, dal, palak paneer, raita and gulab jamun" },
    s("circle", { cx: 220, cy: 220, r: 214, fill: "#b4c2c7" }), s("circle", { cx: 220, cy: 220, r: 203, fill: "#e6edef" }), s("circle", { cx: 220, cy: 220, r: 194, fill: "none", stroke: "#cbd6da", "stroke-width": 2 }));
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const spot = (r, max) => { const a = rnd() * 6.283, d = Math.sqrt(rnd()) * (max - r); return [Math.cos(a) * d, Math.sin(a) * d]; };
  const rice = s("g", { class: "dish", id: "d-white_rice" }, s("circle", { cx: 220, cy: 220, r: 66, fill: "#fffdf5", stroke: "#ebe4cf", "stroke-width": 2 }));
  for (let i = 0; i < 120; i++) { const [x, y] = spot(6, 64), a = rnd() * 180; rice.append(s("ellipse", { cx: 220 + x, cy: 220 + y, rx: 6, ry: 2, fill: i % 3 ? "#f3ecd8" : "#e6dcc0", transform: `rotate(${a} ${220 + x} ${220 + y})` })); }
  for (const [k, [x, y]] of Object.entries(at)) {
    const g = s("g", { class: "dish", id: "d-" + k }, s("circle", { cx: x, cy: y, r: 66, fill: "#9fb0b6" }), s("circle", { cx: x, cy: y, r: 60, fill: "#d5dfe2" }), s("circle", { cx: x, cy: y, r: 54, fill: fill[k] }));
    if (k === "gulab_jamun") [[-19, -10], [20, 12]].forEach(([a, b]) => g.append(s("circle", { cx: x + a, cy: y + b, r: 22, fill: "#7c3a1c" }), s("circle", { cx: x + a - 7, cy: y + b - 8, r: 5, fill: "#a55a30" })));
    else for (let i = 0; i < (k === "palak_paneer" ? 6 : 24); i++) {
      const p = k === "palak_paneer", [a, b] = spot(p ? 16 : 4, 52);
      g.append(p ? s("rect", { x: x + a - 9, y: y + b - 9, width: 18, height: 18, rx: 3, fill: "#fbf3dc", transform: `rotate(${rnd() * 90} ${x + a} ${y + b})` })
        : s("circle", { cx: x + a, cy: y + b, r: 2 + rnd() * 2.4, fill: k === "raita" ? (i % 3 ? "#9cc07a" : "#df7459") : (i % 4 ? "#c97f14" : "#5a8a3a") }));
    }
    svg.append(g);
  }
  svg.append(rice); el.append(svg);
  document.querySelectorAll("#bill li[data-k]").forEach(li => {
    const dish = $("#d-" + li.dataset.k, svg), on = v => { li.classList.toggle("on", v); dish.classList.toggle("on", v); };
    [li, dish].forEach(e => { e.addEventListener("pointerenter", () => on(true)); e.addEventListener("pointerleave", () => on(false)); });
  });
})();
