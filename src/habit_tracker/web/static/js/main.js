// Start the app: wire the tab bar, show Today, reload when the page is seen again
// (and once a minute while open, so Today moves to the new Day after midnight).

(function () {
  "use strict";

  document.querySelectorAll(".tab-button").forEach((button) => {
    button.addEventListener("click", () => App.show(button.dataset.tab));
  });

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") App.reload();
  });

  setInterval(() => {
    if (document.visibilityState === "visible" && App.current === "today" && !document.querySelector(".sheet")) {
      App.reload();
    }
  }, 60 * 1000);

  App.show("today");
})();
