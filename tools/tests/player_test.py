"""Плеер полного видео на странице «Аудио-сэмплер»: кнопка Play на обложке, ссылка #video, перемотка, звук, закрытие.
Видео нужно отдавать по HTTP с поддержкой Range (как GitHub Pages), поэтому тест сам поднимает маленький сервер из корня репозитория.
Запуск: python3 tools/tests/player_test.py   (ожидаем FAILED: [])"""
import http.server, os, re, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=ROOT, **kw)
    def log_message(self, *a): pass

    def send_head(self):
        path = self.translate_path(self.path)
        rng = self.headers.get("Range")
        if not rng or not os.path.isfile(path): return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)", rng)
        size = os.path.getsize(path); s = int(m.group(1) or 0); e = min(int(m.group(2)) if m.group(2) else size - 1, size - 1)
        f = open(path, "rb"); f.seek(s)
        self.send_response(206); self.send_header("Content-Type", self.guess_type(path)); self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {s}-{e}/{size}"); self.send_header("Content-Length", str(e - s + 1)); self.end_headers()
        self._left = e - s + 1
        return f

    def copyfile(self, src, dst):
        left = getattr(self, "_left", None)
        try:
            if left is None: return super().copyfile(src, dst)
            while left > 0:
                b = src.read(min(65536, left))
                if not b: break
                dst.write(b); left -= len(b)
        except (BrokenPipeError, ConnectionResetError): pass
        finally: self._left = None


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}/"
failed = []


def check(name, cond, info=""):
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  {info}"))
    if not cond: failed.append(name)


STATE = """()=>{const d=document.getElementById('video-player'),v=d.querySelector('video');
  return {open:d.open,hash:location.hash,src:!!v.getAttribute('src'),paused:v.paused,t:v.currentTime,dur:v.duration,muted:v.muted,
          cls:d.className,scrollY:Math.round(scrollY),modal:document.body.classList.contains('is-modal')}}"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"], ignore_default_args=["--hide-scrollbars"])
    for lang, page in (("ru", "ru/cases/ios-sampler.html"), ("en", "cases/ios-sampler.html")):
        print("==", page)
        ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page()
        errs = []; mp4 = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("request", lambda r: mp4.append(r.url) if "sampler_demo.mp4" in r.url else None)
        pg.goto(BASE + page); pg.wait_for_timeout(500)
        check(f"{lang}: кнопка Play на обложке", pg.locator(".case-hero .play-cover").count() == 1)
        check(f"{lang}: пока плеер закрыт, видео не грузится", not mp4, mp4)
        pg.evaluate("scrollTo(0,120)")
        before = pg.evaluate("()=>{const r=e=>Math.round(document.querySelector(e).getBoundingClientRect().left*10)/10;return [r('.brand'),r('.case-title'),r('.footer__in')]}")
        pg.click(".play-cover"); pg.wait_for_timeout(2000)
        s = pg.evaluate(STATE)
        after = pg.evaluate("()=>{const r=e=>Math.round(document.querySelector(e).getBoundingClientRect().left*10)/10;return [r('.brand'),r('.case-title'),r('.footer__in')]}")
        check(f"{lang}: клик открывает плеер и добавляет #video", s["open"] and s["hash"] == "#video" and s["modal"], s)
        check(f"{lang}: видео играет", s["src"] and not s["paused"] and s["t"] > 0.5 and s["dur"] > 60, s)
        check(f"{lang}: страница за плеером не сдвигается", before == after, (before, after))
        check(f"{lang}: видео запрошено при открытии плеера", len(mp4) >= 1)
        # перемотка
        pg.evaluate("(()=>{const s=document.querySelector('[data-player-seek]');s.value=500;s.dispatchEvent(new Event('input',{bubbles:true}))})()")
        pg.wait_for_timeout(1200)
        s = pg.evaluate(STATE)
        check(f"{lang}: перемотка ползунком (≈50%)", abs(s["t"] / s["dur"] - 0.5) < 0.03, s)
        pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(200)
        s2 = pg.evaluate(STATE)
        check(f"{lang}: стрелка вправо перематывает на 5 с", 4 < s2["t"] - s["t"] < 8, (s["t"], s2["t"]))
        # звук и пауза
        pg.click("[data-player-mute]"); pg.wait_for_timeout(150)
        check(f"{lang}: кнопка звука выключает звук", pg.evaluate(STATE)["muted"] and "is-muted" in pg.evaluate(STATE)["cls"])
        pg.click("[data-player-mute]"); pg.wait_for_timeout(150)
        check(f"{lang}: и включает обратно", not pg.evaluate(STATE)["muted"])
        pg.click(".player__bar [data-player-toggle]"); pg.wait_for_timeout(200)
        check(f"{lang}: кнопка паузы", pg.evaluate(STATE)["paused"])
        pg.keyboard.press("Space"); pg.wait_for_timeout(300)
        check(f"{lang}: пробел снова запускает", not pg.evaluate(STATE)["paused"])
        # закрытие крестиком
        pg.click("[data-player-close]"); pg.wait_for_timeout(500)
        s = pg.evaluate(STATE)
        check(f"{lang}: крестик закрывает, убирает #video и возвращает на то же место кейса", not s["open"] and s["hash"] == "" and s["scrollY"] == 120 and not s["modal"], s)
        check(f"{lang}: после закрытия видео остановлено и сброшено", not s["src"] and s["paused"], s)
        pg.go_forward(); pg.wait_for_timeout(600)
        check(f"{lang}: «Вперёд» снова открывает плеер", pg.evaluate(STATE)["open"])
        pg.go_back(); pg.wait_for_timeout(500)
        check(f"{lang}: «Назад» закрывает плеер, а не уводит с кейса", not pg.evaluate(STATE)["open"] and BASE + page in pg.url, pg.url)
        pg.click(".play-cover"); pg.wait_for_timeout(800); pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
        s = pg.evaluate(STATE)
        check(f"{lang}: Esc закрывает", not s["open"] and s["hash"] == "", s)
        pg.click(".play-cover"); pg.wait_for_timeout(800); pg.mouse.click(20, 450); pg.wait_for_timeout(500)
        s = pg.evaluate(STATE)
        check(f"{lang}: клик мимо видео закрывает", not s["open"] and s["hash"] == "", s)
        check(f"{lang}: нет ошибок скриптов", not errs, errs)
        ctx.close()

        # прямая ссылка: открывается сразу, закрытие ведёт на кейс
        ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page()
        pg.goto(BASE + page + "#video"); pg.wait_for_timeout(1500)
        s = pg.evaluate(STATE)
        check(f"{lang}: по ссылке #video плеер открыт сразу", s["open"] and s["src"], s)
        pg.click("[data-player-close]"); pg.wait_for_timeout(500)
        s = pg.evaluate(STATE)
        check(f"{lang}: из прямой ссылки закрытие приводит на кейс (адрес без #video, остаёмся на странице)", not s["open"] and s["hash"] == "" and pg.url == BASE + page, (s, pg.url))
        ctx.close()

    # мобильный: кнопка и плеер помещаются
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = ctx.new_page()
    pg.goto(BASE + "ru/cases/ios-sampler.html"); pg.wait_for_timeout(500)
    pg.tap(".play-cover"); pg.wait_for_timeout(1500)
    r = pg.evaluate("""()=>{const q=s=>{const e=document.querySelector(s).getBoundingClientRect();return [e.left,e.top,e.right,e.bottom]};
      return {box:q('.player__box'),bar:q('.player__bar'),close:q('.player__close'),sw:document.documentElement.scrollWidth,vw:innerWidth,vh:innerHeight}}""")
    check("390: плеер по ширине экрана без горизонтальной прокрутки", r["box"][0] >= 0 and r["box"][2] <= r["vw"] and r["sw"] == r["vw"], r)
    check("390: полоса управления и крестик на экране", r["bar"][3] <= r["vh"] and r["close"][2] <= r["vw"], r)
    ctx.close()
    b.close()

print("FAILED:", failed)
