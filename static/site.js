// Small progressive enhancements. Everything still works without JavaScript.
(function () {
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Hero photo: drifts slower than the page and softly fades as you scroll,
  //    so the text appears to slide over it.
  var hero = document.querySelector("[data-hero]");
  var photo = document.querySelector("[data-hero-photo]");
  if (hero && photo && !reduceMotion) {
    var img = photo.querySelector("img");
    var ticking = false;
    var update = function () {
      ticking = false;
      var end = hero.offsetTop + hero.offsetHeight;
      var p = Math.min(Math.max(window.scrollY / end, 0), 1);
      var eased = 1 - Math.pow(1 - p, 2);
      photo.style.transform = "translateY(" + (eased * 70).toFixed(1) + "px)";
      photo.style.opacity = (1 - eased * 0.55).toFixed(3);
      if (img) img.style.transform = "translateY(" + (-eased * 8).toFixed(2) + "%) scale(" + (1 + eased * 0.06).toFixed(4) + ")";
    };
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }

  // 1b. Layered photo stage: the landscape rises faster than the page while the person
  //     sinks slowly behind the text; the bottom fade swallows him into the page.
  var stage = document.querySelector("[data-stage]");
  if (stage && !reduceMotion) {
    var bgLayer = stage.querySelector('[data-layer="bg"]');
    var personLayer = stage.querySelector('[data-layer="person"]');
        var pending = false;
    var render = function () {
      pending = false;
      var h = stage.offsetHeight;
      var p = Math.min(Math.max(window.scrollY / h, 0), 1);
      bgLayer.style.transform = "translate3d(0," + (-p * h * 0.18).toFixed(1) + "px,0) scale(" + (1 + p * 0.06).toFixed(4) + ")";
      personLayer.style.transform = "translate3d(0," + (p * h * 0.34).toFixed(1) + "px,0) scale(" + (1 - p * 0.04).toFixed(4) + ")";
      stage.style.setProperty("--fade", (40 + p * 40).toFixed(1) + "%");
    };
    window.addEventListener("scroll", function () {
      if (!pending) { pending = true; window.requestAnimationFrame(render); }
    }, { passive: true });
    window.addEventListener("resize", render);
    render();
  }

  // 1c. Interactive figures from this site: size the frame to its content (no inner scrollbar).
  document.querySelectorAll(".figure iframe").forEach(function (fr) {
    var fit = function () {
      try {
        var doc = fr.contentDocument;
        if (!doc || !doc.documentElement) return;
        fr.style.height = Math.ceil(doc.documentElement.scrollHeight) + "px";
      } catch (e) { /* other website: keep the height set in the editor */ }
    };
    fr.addEventListener("load", function () {
      fit();
      try { new ResizeObserver(fit).observe(fr.contentDocument.documentElement); } catch (e) {}
    });
  });

  // 2. Topic filter: matching project tiles stay bright, the others are greyed out.
  var tiles = Array.prototype.slice.call(document.querySelectorAll(".project-grid .tile"));
  if (tiles.length) {
    var note = document.querySelector(".filter-note");
    var links = Array.prototype.slice.call(document.querySelectorAll("a.interest"));
    var allLink = document.querySelector(".filter-all");
    var isHome = document.body.classList.contains("page-home");

    var apply = function (tag) {
      var name = "";
      tiles.forEach(function (t) {
        var tags = (t.getAttribute("data-tags") || "").split(" ");
        t.classList.toggle("is-dim", !!tag && tags.indexOf(tag) === -1);
      });
      links.forEach(function (a) {
        var on = a.getAttribute("data-tag") === tag;
        if (on) { a.setAttribute("aria-pressed", "true"); name = a.textContent; }
        else a.removeAttribute("aria-pressed");
      });
      if (allLink) { if (tag) allLink.removeAttribute("aria-current"); else allLink.setAttribute("aria-current", "true"); }
      if (note) { note.hidden = !tag; note.querySelector(".filter-name").textContent = name; }
    };

    links.forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        var tag = a.getAttribute("data-tag");
        var current = new URLSearchParams(location.search).get("topic");
        var next = current === tag ? null : tag;
        history.replaceState(null, "", next ? "?topic=" + next : location.pathname);
        apply(next);
        if (isHome && next) {
          document.getElementById("projects").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth" });
        }
      });
    });
    document.querySelectorAll(".filter-clear, .filter-all").forEach(function (a) {
      a.addEventListener("click", function (e) { e.preventDefault(); history.replaceState(null, "", location.pathname); apply(null); });
    });
    apply(new URLSearchParams(location.search).get("topic"));
  }

  // 3. Type filter on the publications page.
  var typeLinks = document.querySelectorAll(".type-filter a");
  if (typeLinks.length) {
    typeLinks.forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        var t = a.getAttribute("data-type");
        typeLinks.forEach(function (x) { if (x === a) x.setAttribute("aria-current", "true"); else x.removeAttribute("aria-current"); });
        document.querySelectorAll(".output").forEach(function (o) { o.hidden = !!t && o.getAttribute("data-type") !== t; });
        document.querySelectorAll(".year-group").forEach(function (g) { g.hidden = !g.querySelector(".output:not([hidden])"); });
      });
    });
  }

  // 4. Copy BibTeX to the clipboard.
  document.querySelectorAll(".copy-bib").forEach(function (b) {
    b.addEventListener("click", function () {
      var text = b.parentElement.querySelector("code").textContent;
      var done = function () { b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1500); };
      if (navigator.clipboard) { navigator.clipboard.writeText(text).then(done, function () {}); }
    });
  });
})();
