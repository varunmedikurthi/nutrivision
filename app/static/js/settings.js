"use strict";
$("#goals").addEventListener("submit", async e => {
  e.preventDefault(); showFieldErrors();
  const json = { name: $("#name").value };
  for (const k of ["calorie_goal", "protein_goal", "carbohydrate_goal", "fat_goal", "fibre_goal"]) json[k] = $("#" + k).valueAsNumber || 0;
  try { await api("/me", { method: "PATCH", json }); toast("Changes saved"); } catch (err) { showFieldErrors(err.fields); toast(err.message, true); }
});
$("#logout").addEventListener("click", async () => { try { await api("/logout", { method: "POST" }); location.href = "/"; } catch (e) { toast(e.message, true); } });
$("#del").addEventListener("submit", async e => {
  e.preventDefault(); showFieldErrors();
  if (!$("#password").value) return showFieldErrors({ password: "Enter your password to delete the account." });
  if (!await confirmDialog("Delete your account?", "All your meals and photos will be removed. This cannot be undone.", "Delete account")) return;
  try { await api("/me", { method: "DELETE", json: { password: $("#password").value } }); location.href = "/"; } catch (err) { showFieldErrors(err.fields); if (!Object.keys(err.fields).length) toast(err.message, true); }
});
