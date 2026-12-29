"use strict";
Chart.defaults.font.family = "Mukta, sans-serif"; Chart.defaults.font.size = 14; Chart.defaults.color = "#56656b"; Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.tooltip.backgroundColor = "#2a1736"; Chart.defaults.plugins.tooltip.padding = 10;
if (matchMedia("(prefers-reduced-motion:reduce)").matches) Chart.defaults.animation = false;
const shortDay = iso => new Date(iso + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const axes = (unit, stacked) => ({ x: { stacked, grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12 } }, y: { stacked, beginAtZero: true, border: { display: false }, grid: { color: "#dfe7ea" }, ticks: { maxTicksLimit: 6 }, title: { display: true, text: unit } } });
const live = {};
function draw(id, config) { live[id]?.destroy(); live[id] = new Chart(document.getElementById(id), config); }
function calorieChart(id, days, goal) {
  draw(id, { type: "bar", data: { labels: days.map(d => shortDay(d.date)), datasets: [
    { label: "Calories", pointStyle: "rectRounded", data: days.map(d => d.calories), backgroundColor: "#4a2263", borderRadius: 5, maxBarThickness: 44, order: 2 },
    { label: "Goal", pointStyle: "line", type: "line", data: days.map(() => goal), borderColor: "#c98a00", borderDash: [6, 5], borderWidth: 2, pointRadius: 0, pointHitRadius: 0, order: 1 }] },
    options: { scales: axes("kcal"), plugins: { legend: { position: "bottom", labels: { usePointStyle: true, pointStyleWidth: 22 } } } } });
}
