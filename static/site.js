const theme = document.querySelector("#theme");
const root = document.documentElement;
theme.setAttribute("aria-pressed", root.dataset.bsTheme === "dark");
theme.addEventListener("click", () => {
  const dark = root.dataset.bsTheme !== "dark";
  root.dataset.bsTheme = dark ? "dark" : "light";
  theme.setAttribute("aria-pressed", dark);
  try { localStorage.setItem("theme", root.dataset.bsTheme); } catch {}
});
document.querySelectorAll(".reveal").forEach(button => {
  const input = button.previousElementSibling;
  button.addEventListener("click", () => {
    input.type = input.type === "password" ? "text" : "password";
    button.setAttribute("aria-pressed", input.type === "text");
  });
});
document.querySelector(".problem")?.focus();
document.querySelectorAll(".entry").forEach(form => {
  const loading = form.querySelector(".loading");
  form.addEventListener("submit", () => { loading.hidden = false; });
  window.addEventListener("pageshow", () => { loading.hidden = true; });
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    const details = document.querySelector(".notifications[open]");
    if (details) {
      details.open = false;
      details.querySelector("summary").focus();
    }
  }
});
window.lucide?.createIcons({attrs: {"aria-hidden": "true", "stroke-width": 1.8}});
