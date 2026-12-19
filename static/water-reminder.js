const waterReminder = document.getElementById("water-reminder");
async function refreshReminder() {
  if (document.hidden) return;
  try {
    const response = await fetch(waterReminder.dataset.status, {
      cache: "no-store", mode: "same-origin", redirect: "error"
    });
    waterReminder.hidden = !response.ok || !(await response.json()).due;
  } catch {
    waterReminder.hidden = true;
  }
}
refreshReminder();
setInterval(refreshReminder, 60000);
document.addEventListener("visibilitychange", refreshReminder);
