try {
  if (localStorage.getItem("theme") === "dark") {
    document.documentElement.dataset.bsTheme = "dark";
  }
} catch { /* Storage may be disabled. */ }
