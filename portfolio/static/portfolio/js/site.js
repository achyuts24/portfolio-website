(function () {
  // Mobile menu
  var toggle = document.querySelector(".nav-toggle");
  var links = document.getElementById("nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    links.addEventListener("click", function (e) {
      if (e.target.closest("a")) {
        links.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  // "Ask my assistant" buttons open the Chatbase chat window
  document.querySelectorAll("[data-open-chat]").forEach(function (button) {
    button.addEventListener("click", function () {
      var bubble = document.getElementById("chatbase-bubble-button");
      if (bubble) { bubble.click(); return; }
      try { if (window.chatbase) { window.chatbase.open(); } } catch (err) { /* widget not loaded yet */ }
    });
  });
})();
