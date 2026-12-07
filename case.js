/* Страницы кейсов: слайдеры и подсветка пункта навигации (общее — в site.js). */
(function () {
  "use strict";

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  /* Слайдеры: прокрутка со scroll-snap, стрелки, полоски-индикаторы */
  function initSlider(root) {
    var track = root.querySelector(".slider__track");
    var slides = Array.prototype.slice.call(track.querySelectorAll(".slide"));
    var bars = Array.prototype.slice.call(root.querySelectorAll(".slider__bars button"));
    var prev = root.querySelector("[data-prev]");
    var next = root.querySelector("[data-next]");
    var current = 0, raf = 0;

    function left(i) { return slides[i].offsetLeft - slides[0].offsetLeft; }
    function go(i) {
      i = Math.max(0, Math.min(slides.length - 1, i));
      track.scrollTo({ left: left(i), behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    }
    function nearest() {
      var x = track.scrollLeft, best = 0, d = Infinity;
      slides.forEach(function (_, i) {
        var dd = Math.abs(left(i) - x);
        if (dd < d) { d = dd; best = i; }
      });
      return best;
    }
    function update() {
      raf = 0;
      current = nearest();
      bars.forEach(function (b, i) { b.setAttribute("aria-current", i === current ? "true" : "false"); });
      prev.disabled = current === 0;
      next.disabled = current === slides.length - 1;
    }
    track.addEventListener("scroll", function () { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    prev.addEventListener("click", function () { go(current - 1); });
    next.addEventListener("click", function () { go(current + 1); });
    bars.forEach(function (b, i) { b.addEventListener("click", function () { go(i); }); });
    track.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { e.preventDefault(); go(current + 1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); go(current - 1); }
    });
    window.addEventListener("resize", update);
    update();
  }

  /* Зацикленные видео-иллюстрации: играют, пока видны на экране; при «уменьшить движение» остаются на постере */
  function initVideos() {
    var videos = Array.prototype.slice.call(document.querySelectorAll("video[data-loop]"));
    if (!videos.length) return;
    var calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    videos.forEach(function (v) {
      v.muted = true;                       // без этого iOS и Chrome не дают автозапуск
      if (calm) { v.removeAttribute("autoplay"); v.pause(); }
    });
    if (calm) return;
    function play(v) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }   // экономия батареи или запрет автозапуска — остаётся постер
    if (!("IntersectionObserver" in window)) { videos.forEach(play); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) play(e.target); else e.target.pause(); });
    }, { threshold: 0.2 });
    videos.forEach(function (v) { io.observe(v); });
  }

  /* Навигация по разделам: подсвечиваем тот, что сейчас у верха экрана */
  function initSpy() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".case-nav a"));
    if (!links.length) return;
    var pairs = links.map(function (a) {
      return { a: a, s: document.getElementById(a.getAttribute("href").slice(1)) };
    }).filter(function (p) { return p.s; });
    var raf = 0;
    function update() {
      raf = 0;
      var line = window.innerHeight * 0.32, active = pairs[0];
      pairs.forEach(function (p) { if (p.s.getBoundingClientRect().top <= line) active = p; });
      pairs.forEach(function (p) { p.a.classList.toggle("is-active", p === active); });
      /* в горизонтальной ленте (планшет/мобильный) держим активный пункт в поле зрения */
      var ul = active.a.closest("ul");
      if (ul && ul.scrollWidth > ul.clientWidth) {
        var l = active.a.offsetLeft - (ul.clientWidth - active.a.offsetWidth) / 2;
        ul.scrollTo({ left: l });
      }
    }
    window.addEventListener("scroll", function () { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* Плеер полного видео (<dialog id="video-player">): открывается кнопкой Play на обложке или ссылкой «страница#video».
     Адрес — единственный источник правды: окно открыто ⇔ в адресе #video. Кнопка Play добавляет запись в историю,
     поэтому «Закрыть» / Esc / «Назад» возвращают на кейс; при заходе по прямой ссылке закрытие просто убирает #video.
     Видео подгружается только при открытии и сбрасывается при закрытии (не качаем 19 МБ зря). */
  function initPlayer() {
    var dlg = document.getElementById("video-player");
    if (!dlg) return;
    var openers = document.querySelectorAll("[data-player-open]");
    if (typeof dlg.showModal !== "function") {                 // нет <dialog> — нет и кнопки Play
      Array.prototype.forEach.call(openers, function (b) { b.parentNode.removeChild(b); });
      return;
    }
    var HASH = "#" + (dlg.getAttribute("data-hash") || "video");
    var SRC = dlg.getAttribute("data-src");
    var v = dlg.querySelector("video");
    var seek = dlg.querySelector("[data-player-seek]");
    var cur = dlg.querySelector("[data-player-cur]");
    var dur = dlg.querySelector("[data-player-dur]");
    var bar = dlg.querySelector(".player__bar");
    var barToggle = bar.querySelector("[data-player-toggle]");
    var muteBtn = dlg.querySelector("[data-player-mute]");
    var toggles = dlg.querySelectorAll("[data-player-toggle]");
    var opener = null, raf = 0;

    function noop() {}
    function fmt(s) {
      s = Math.max(0, Math.floor(s || 0));
      var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), r = s % 60;
      return (h ? h + ":" + (m < 10 ? "0" : "") : "") + m + ":" + (r < 10 ? "0" : "") + r;
    }
    function play() { var pr = v.play(); if (pr && pr.catch) pr.catch(noop); }   // со звуком без клика браузер не даст — тогда ждём Play
    function toggle() { if (v.paused || v.ended) play(); else v.pause(); }
    function seekBy(d) { if (isFinite(v.duration)) { v.currentTime = Math.min(v.duration, Math.max(0, v.currentTime + d)); paint(); } }

    /* ползунок, время и полоска «загружено» */
    function paint() {
      var d = v.duration, ok = isFinite(d) && d > 0, t = v.currentTime || 0, b = 0, i;
      if (ok) for (i = 0; i < v.buffered.length; i++) if (v.buffered.start(i) <= t + 0.1 && v.buffered.end(i) > b) b = v.buffered.end(i);
      var p = ok ? Math.min(1, t / d) : 0;
      seek.value = Math.round(p * 1000);
      seek.style.setProperty("--p", p * 100 + "%");
      seek.style.setProperty("--b", (ok ? Math.min(1, b / d) : 0) * 100 + "%");
      cur.textContent = fmt(t);
      dur.textContent = ok ? fmt(d) : "0:00";
      seek.setAttribute("aria-valuetext", fmt(t) + " / " + (ok ? fmt(d) : "0:00"));
    }
    function tick() { paint(); raf = v.paused ? 0 : requestAnimationFrame(tick); }   // плавный ход ползунка, пока играет
    function state() {
      var playing = !v.paused && !v.ended;
      dlg.classList.toggle("is-playing", playing);
      barToggle.setAttribute("aria-label", barToggle.getAttribute(playing ? "data-label-pause" : "data-label-play"));
      Array.prototype.forEach.call(toggles, function (b) { if (b !== barToggle) b.setAttribute("aria-label", barToggle.getAttribute("data-label-play")); });
      if (playing && !raf) raf = requestAnimationFrame(tick);
      paint();
    }
    function mutedState() {
      dlg.classList.toggle("is-muted", v.muted);
      muteBtn.setAttribute("aria-label", muteBtn.getAttribute(v.muted ? "data-label-unmute" : "data-label-mute"));
    }
    ["play", "pause", "ended", "playing"].forEach(function (ev) { v.addEventListener(ev, state); });
    ["timeupdate", "loadedmetadata", "durationchange", "progress", "seeked"].forEach(function (ev) { v.addEventListener(ev, paint); });
    v.addEventListener("volumechange", mutedState);
    ["waiting", "loadstart"].forEach(function (ev) { v.addEventListener(ev, function () { if (dlg.open && !v.paused) dlg.classList.add("is-loading"); }); });
    ["playing", "canplay", "pause", "error", "emptied"].forEach(function (ev) { v.addEventListener(ev, function () { dlg.classList.remove("is-loading"); }); });

    Array.prototype.forEach.call(toggles, function (b) { b.addEventListener("click", toggle); });
    v.addEventListener("click", toggle);
    muteBtn.addEventListener("click", function () { v.muted = !v.muted; });
    seek.addEventListener("input", function () {
      if (isFinite(v.duration)) { v.currentTime = seek.value / 1000 * v.duration; paint(); }
    });

    /* открыть / закрыть окно (без правки адреса) */
    function show() {
      if (dlg.open) return;
      var sbw = window.innerWidth - document.documentElement.clientWidth;      // как у модалки контактов: страница не «уезжает» без скроллбара
      if (sbw > 0) document.body.style.paddingRight = sbw + "px";
      document.body.classList.add("is-modal");
      dlg.showModal();
      v.muted = false;
      v.preload = "metadata";
      v.src = SRC;
      mutedState();
      state();
      play();
    }
    function hide() {
      if (!dlg.open) return;
      v.pause();
      v.removeAttribute("src");
      v.load();                                                // обрываем загрузку и сбрасываем позицию
      dlg.close();
    }
    dlg.addEventListener("close", function () {
      document.body.classList.remove("is-modal");
      document.body.style.paddingRight = "";
      dlg.classList.remove("is-playing", "is-loading");
      state();
      if (location.hash === HASH) requestClose();                // окно закрылось само (например, второй Esc), а #video остался
      if (opener && opener.focus) opener.focus();
      opener = null;
    });

    /* закрытие по действию пользователя: убираем #video из адреса */
    function requestClose() {
      if (history.state && history.state.player) history.back();             // запись добавили мы — возвращаемся на кейс
      else { history.replaceState(null, "", location.pathname + location.search); hide(); }   // зашли по прямой ссылке
    }
    function sync() { if (location.hash === HASH) show(); else hide(); }
    window.addEventListener("popstate", sync);
    window.addEventListener("hashchange", sync);

    Array.prototype.forEach.call(openers, function (b) {
      b.addEventListener("click", function () {
        opener = b;
        if (location.hash !== HASH) history.pushState({ player: 1 }, "", HASH);
        show();
      });
    });
    dlg.querySelector("[data-player-close]").addEventListener("click", requestClose);
    dlg.addEventListener("cancel", function (e) { e.preventDefault(); requestClose(); });   // Esc
    dlg.addEventListener("click", function (e) { if (e.target === dlg) requestClose(); });  // клик мимо видео
    dlg.addEventListener("keydown", function (e) {
      var tag = e.target.tagName;
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") { if (tag === "INPUT") return; seekBy(e.key === "ArrowLeft" ? -5 : 5); e.preventDefault(); }
      else if (e.key === "k" || e.key === "K") toggle();
      else if (e.key === "m" || e.key === "M") v.muted = !v.muted;
      else if (e.key === " " && tag !== "BUTTON" && tag !== "INPUT") { toggle(); e.preventDefault(); }
    });

    mutedState();
    state();
    if (location.hash === HASH) show();                         // зашли по ссылке «…#video»
  }

  ready(function () {
    Array.prototype.forEach.call(document.querySelectorAll("[data-slider]"), initSlider);
    initSpy();
    initVideos();
    initPlayer();
  });
})();
