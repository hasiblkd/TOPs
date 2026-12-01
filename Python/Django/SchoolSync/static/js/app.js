document.addEventListener("DOMContentLoaded", () => {
  const htmlEl = document.documentElement;
  const savedTheme = localStorage.getItem("schoolsync-theme") || htmlEl.getAttribute("data-theme") || "light";
  htmlEl.setAttribute("data-theme", savedTheme);

  const toggleBtn = document.getElementById("theme-toggle");
  const updateIcon = (theme) => {
    if (!toggleBtn) return;
    toggleBtn.innerHTML = theme === "dark"
      ? '<i class="bi bi-sun-fill"></i>'
      : '<i class="bi bi-moon-stars-fill"></i>';
  };
  updateIcon(savedTheme);

  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
      htmlEl.setAttribute("data-theme", next);
      localStorage.setItem("schoolsync-theme", next);
      updateIcon(next);
    });
  }

  const mobileBtn = document.getElementById("sidebar-toggle");
  const sidebar = document.getElementById("ss-sidebar");
  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Animated KPI counters
  document.querySelectorAll("[data-counter]").forEach((el) => {
    const target = parseFloat(el.getAttribute("data-counter")) || 0;
    const isInt = Number.isInteger(target);
    let current = 0;
    const steps = 18;
    const inc = target / steps;
    const timer = setInterval(() => {
      current += inc;
      if (current >= target) {
        el.textContent = isInt ? target.toLocaleString() : target.toFixed(1);
        clearInterval(timer);
      } else {
        el.textContent = isInt ? Math.floor(current).toLocaleString() : current.toFixed(1);
      }
    }, 22);
  });
});
