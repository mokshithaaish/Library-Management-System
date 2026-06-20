// Auto-dismiss flash messages after 5 seconds
document.addEventListener("DOMContentLoaded", function () {
  const flashes = document.querySelectorAll(".flash");
  flashes.forEach((f) => {
    setTimeout(() => {
      f.style.transition = "opacity 0.3s, transform 0.3s";
      f.style.opacity = "0";
      f.style.transform = "translateX(20px)";
      setTimeout(() => f.remove(), 300);
    }, 5000);
  });
});

// Tab switching — works for any .tabs / .tab-panel pair on the page
function switchTab(tabGroup, tabName) {
  document.querySelectorAll(`[data-tab-group="${tabGroup}"] .tab-link`).forEach((el) => {
    el.classList.toggle("active", el.dataset.tab === tabName);
  });
  document.querySelectorAll(`[data-panel-group="${tabGroup}"] .tab-panel`).forEach((el) => {
    el.classList.toggle("active", el.dataset.tab === tabName);
  });
}

// Confirm before delete actions
function confirmDelete(message) {
  return confirm(message || "Are you sure you want to delete this? This cannot be undone.");
}
