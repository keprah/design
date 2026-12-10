#!/usr/bin/env python3
"""Генератор сайта (EN + RU): главная и страницы кейсов  ->  корень репозитория

   python3 tools/build.py      — собрать всё:  index.html, cases/*.html,  ru/index.html, ru/cases/*.html
                                  + cases/ai-assistant.html — скрытая страница тестового задания (только RU, без ссылок с сайта)
   python3 build.py replica    — cases/_replica.html: шаблон Case_1440.png со своим наполнением (сверка с PNG)
   python3 build.py modal      — cases/_modal.html: модалка из Frame_1321316017.png (сверка с PNG)

Контент кейсов: cases_en.json / cases_ru.json (данные старого портфолио).
"""
import hashlib, json, html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)   # корень репозитория (tools/ лежит внутри него)
DATA = {
    "en": json.load(open(os.path.join(HERE, "cases_en.json"), encoding="utf-8")),
    "ru": json.load(open(os.path.join(HERE, "cases_ru.json"), encoding="utf-8")),
}
# пет-проекты: отдельные данные (только текст, без картинок на самих страницах), к кейсам не привязаны
PET_DATA = {
    "en": json.load(open(os.path.join(HERE, "pets_en.json"), encoding="utf-8")),
    "ru": json.load(open(os.path.join(HERE, "pets_ru.json"), encoding="utf-8")),
}
REMOTE = "https://keprah.github.io/portfolio/assets/img/"
EMAIL = "lifespacezero@gmail.com"
TELEGRAM = "https://t.me/ilya_nwy"
LINKEDIN = "https://www.linkedin.com/in/ilya-andreev-232864255"
CALENDLY = "https://calendly.com/lifespacezero/30min"

# размеры картинок на старом портфолио (ширина, высота)
DIM = {
    "crm_pc": (1500, 723), "crm_phone": (1500, 723), "crm_flow": (1500, 723), "crm_meet": (1408, 874),
    "fin_main": (1500, 877), "fin_sales": (1500, 877), "fin_plan": (1500, 877), "fin_anim": (1000, 562),
    "fin_proto": (1500, 895), "fin_wire": (1500, 382), "fin_layout": (1500, 723), "ds_vars": (1500, 828),
    "res_hero": (1500, 669), "res_anim": (880, 495), "res_concept": (1500, 1005), "res_screens": (1500, 719), "res_variants": (1500, 579),
    "tur_main": (980, 1100), "tur_ia": (1500, 825), "tur_wire": (1500, 825), "tur_mood": (1500, 844),
    "tur_tour": (1500, 911), "tur_pc": (1424, 1100), "tur_phone": (1466, 1100),
}
# обложки кейсов (3:2) лежат в assets/cases/ в репозитории (из макета Home_1440): cover_*.webp 2400×1600 — заглавная
# картинка кейса, cover_*_s.webp 1200×800 — карточка на главной и в «Других кейсах». Запасного адреса (data-remote) у них нет.
COVERS = {"crm": "cover_crm", "dashboard": "cover_dashboard", "tourism": "cover_tourism",
          "design-system": "cover_delivery", "restaurant": "cover_restaurant"}
LOCAL = set()
for _k in COVERS.values():
    DIM[_k] = (2400, 1600)
    DIM[_k + "_s"] = (1200, 800)
    LOCAL.update((_k, _k + "_s"))
# обложки пет-проектов — только карточки на главной (из макета Home_1440, 524×320 → 1572×960); на страницах пет-проектов картинок нет
PET_COVERS = {"sampler": "cover_sampler", "radio": "cover_radio"}
for _k in PET_COVERS.values():
    DIM[_k + "_s"] = (1572, 960)
    LOCAL.add(_k + "_s")
# картинки страницы «Онлайн-радио» (из макета Case_1440 и PDF каруселей; лежат в репозитории, запасного адреса нет):
#   radio_hero — обложка 1184×633, radio_studio / sc / ig / site — рамки 700×467 (3:2), radio_ill1–4 и radio_ann1–7 — квадраты 304,
#   radio_merch1–6 — товары на прозрачном фоне, рендер 2× (в CSS-пикселях вдвое меньше: ширина слайда = ширина файла / 2, высота 362)
RADIO_IMG = {"radio_hero": (2368, 1266), "radio_studio": (918, 612), "radio_sc": (1400, 933), "radio_ig": (1400, 934), "radio_site": (1400, 933),
             "radio_merch1": (746, 724), "radio_merch2": (830, 724), "radio_merch3": (740, 724),
             "radio_merch4": (656, 724), "radio_merch5": (656, 724), "radio_merch6": (608, 724)}
RADIO_IMG.update({f"radio_ill{i}": (912, 912) for i in range(1, 5)})
RADIO_IMG.update({f"radio_ann{i}": (912, 912) for i in range(1, 8)})
DIM.update(RADIO_IMG)
LOCAL.update(RADIO_IMG)
# картинки страницы «Аудио-сэмплер» (из макета Case_1440, лежат в репозитории): sampler_hero — обложка 1184×633 (в макете картинка 1184×945 обрезана по центру, файл уже обрезан),
# sampler_git — скриншот репозитория 700×476 (файл 2×), sampler_reverb — зацикленное видео 1400×646 (mp4, без звука) и его постер
SAMPLER_IMG = {"sampler_hero": (1970, 1053), "sampler_git": (1400, 952), "sampler_reverb_poster": (1400, 646)}
DIM.update(SAMPLER_IMG)
LOCAL.update(SAMPLER_IMG)
VIDEO = {"sampler_reverb": (1400, 646),                  # assets/cases/<ключ>.mp4 + <ключ>_poster.webp
         "sampler_demo": (1920, 1006)}                    # полное видео в плеере по кнопке Play на обложке

ORDER =["crm", "dashboard", "tourism", "design-system", "restaurant"]   # в портфолио только эти пять кейсов (те же, что на главной)
SLUG = {"crm": "sales-crm", "dashboard": "financial-dashboard", "tourism": "travel-website",
        "design-system": "design-system", "restaurant": "restaurant-website"}
HOME_CARDS = ORDER                                      # на главной: два широких кейса, под ними три
PETS = ["sampler", "radio"]                             # пет-проекты (блок на главной между «Опытом» и «Обо мне»)
PET_SLUG = {"sampler": "ios-sampler", "radio": "online-radio"}   # страницы лежат рядом с кейсами: cases/<slug>.html
# Скрытая страница тестового задания «AI-ассистент для корпоративной системы»: одна, только на русском, лежит рядом с кейсами
# (cases/ai-assistant.html), ни главная, ни кейсы на неё не ссылаются, в <head> стоит noindex. Тело страницы — tools/ai_assistant.html,
# стили — ai-case.css, сфера-маскот — orb.css + orb.js, картинки и ролики — assets/cases/ai_*.
AI_PAGE = "ai-assistant"

# ---------------------------------------------------------------------------------------------
#  Тексты интерфейса
# ---------------------------------------------------------------------------------------------
T = {
    "en": dict(
        lang="en", name="Ilya Andreev", initials="IA", brand_aria="Ilya Andreev — home",
        touch="Get in touch", flag_label="Language: English",
        title_home="Ilya Andreev — Product Designer",
        desc_home="Product Designer specializing in enterprise systems (B2B/B2E): CRM, dashboards, admin panels and back-office services.",
        title_suffix="Ilya Andreev",
        status="Open to offers", hero_title="Product Designer",
        hero_sub='Interfaces and design systems<br class="br-m"> for B2B and B2C products',
        cases_aria="Selected cases",
        story_aria="Recommendation", story_name="Roman Runzhin", story_role="CDTO at Keep Calm",
        story_quote='You can count on Ilya. He has a deep understanding<br class="br-d"> of the tasks at hand, works independently, and<br class="br-d"> consistently delivers high-quality results.',
        work_h="Work experience",
        work_sub='<span class="hl">Over 4 years</span> I translate business requirements into clear UX scenarios<br class="br-d"> and functional interface solutions',
        cv="Download CV (pdf)",
        jobs=[("Product / DS Designer", "2024–2026", "Keep Calm Agency",
               "Designed marketplaces, CRMs and dashboards for real estate, restaurants and construction,<br class=\"br-d\"> and led the design system in Figma."),
              ("Product Designer", "2023–2024", "Mage Studio",
               "Designed websites and online stores for clients:<br class=\"br-d\"> information architecture and<br class=\"br-d\"> interactive prototypes."),
              ("Product Designer", "2022–2024", "Schneider Consult",
               "Improved the UX of a retail company's<br class=\"br-d\"> e-commerce: found conversion barriers<br class=\"br-d\"> and evolved the client's design system.")],
        remote="Remote",
        about_h="About me",
        about_text='My name is Ilya. I\'m a product designer specializing in UX design of complex,<br class="br-d"> <span class="nw">data-heavy</span> interfaces. I\'ve worked on building and maintaining CRM systems,<br class="br-d"> admin panels and data monitoring systems. I also have experience in e-commerce products,<br class="br-d"> marketing and graphic design.',
        pets_aria="Side projects", pets_h="Side projects",
        pets_sub='In my free time I develop my skills and try<br class="br-d"> new tools and approaches in my work.',
        contacts="Contacts", book="Book a call", close="Close",
        more="Other cases", more_pets="Other side projects", type="Type", website="Website", nda="Confidentiality",
        before="Before", after="After", nav_aria="Case sections", prev="Previous slide", next="Next slide", slide="Slide",
        lang_en="English", lang_ru="Русский",
        player_watch="Watch video", player_label="Video", player_play="Play", player_pause="Pause",
        player_mute="Mute", player_unmute="Unmute", player_seek="Seek", player_time="Time",
    ),
    "ru": dict(
        lang="ru", name="Илья Андреев", initials="IA", brand_aria="Илья Андреев — на главную",
        touch="Связаться", flag_label="Язык: русский",
        title_home="Илья Андреев — продуктовый дизайнер",
        desc_home="Продуктовый дизайнер, специализируюсь на корпоративных системах (B2B/B2E): CRM, дашборды, админ-панели и бэк-офисные сервисы.",
        title_suffix="Илья Андреев",
        status="Открыт к предложениям", hero_title="Product Designer",
        hero_sub='Интерфейсы и <span class="nw">дизайн-системы</span><br class="br-m"> для B2B и B2C продуктов',
        cases_aria="Избранные кейсы",
        story_aria="Рекомендация", story_name="Роман Рунжин", story_role="CDTO в Keep Calm",
        story_quote='На Илью можно положиться.<br class="br-m"> Он глубоко<br class="br-t"> разбирается<br class="br-d"> в задачах,<br class="br-m"> работает<br class="br-t"> самостоятельно<br class="br-m"> и стабильно выдаёт<br class="br-d br-t"> качественный<br class="br-m"> результат.',
        work_h="Опыт работы",
        work_sub='<span class="hl">Более 4 лет</span> перевожу бизнес-требования<br class="br-m"> в понятные<br class="br-d br-t"> <span class="nw">UX-сценарии</span> и работающие<br class="br-m"> интерфейсные решения',
        cv="Скачать резюме (pdf)",
        jobs=[("Product / DS Designer", "2024–2026", "Keep Calm Agency",
               "Проектировал маркетплейсы, CRM,<br class=\"br-m\"> дашборды<br class=\"br-d br-t\"> для недвижимости,<br class=\"br-m\"> ресторанов и<br class=\"br-d br-t\"> строительства,<br class=\"br-m\"> вёл дизайн-систему на Figma."),
              ("Product Designer", "2023–2024", "Mage Studio",
               "Проектировал веб-сайты и интернет-<br class=\"br-d br-t br-m\">магазины для заказчиков:<br class=\"br-m\"> информационная<br class=\"br-d br-t\"> архитектура,<br class=\"br-m\"> интерактивные прототипы."),
              ("Product Designer", "2022–2024", "Schneider Consult",
               "Улучшал UX e-commerce розничной<br class=\"br-m\"> компании:<br class=\"br-d br-t\"> искал барьеры конверсии<br class=\"br-m\"> и развивал дизайн-<br class=\"br-d br-t\">систему клиента.")],
        remote="Удаленно",
        about_h="Обо мне",
        about_text='Меня зовут Илья. Я продуктовый дизайнер,<br class="br-t br-m"> специализируюсь на <span class="nw">UX-проектировании</span><br class="br-m"> сложных<br class="br-d br-t"> интерфейсов с большим объёмом<br class="br-m"> данных. Работал над<br class="br-t"> созданием и<br class="br-m"> поддержкой CRM систем,<br class="br-d"> <span class="nw">админ-панелей,</span><br class="br-t br-m"> систем мониторинга данных. Имею опыт<br class="br-m"> работы<br class="br-t"> в <span class="nw">e-com</span> продуктах, маркетинге<br class="br-d br-m"> и графическом дизайне.',
        pets_aria="Пет-проекты", pets_h="Пет-проекты",
        pets_sub='В свободное время развиваю<br class="br-m"> навыки, тестирую новые<br class="br-d br-t"> инструменты<br class="br-m"> и подходы в работе.',
        contacts="Контакты", book="Записаться на звонок", close="Закрыть",
        more="Другие кейсы", more_pets="Другие пет-проекты", type="Тип", website="Сайт", nda="Ограничения публикации",
        before="Было", after="Стало", nav_aria="Разделы кейса", prev="Предыдущий слайд", next="Следующий слайд", slide="Слайд",
        lang_en="English", lang_ru="Русский",
        player_watch="Смотреть видео", player_label="Видео", player_play="Воспроизвести", player_pause="Пауза",
        player_mute="Выключить звук", player_unmute="Включить звук", player_seek="Перемотка", player_time="Время",
    ),
}

# короткие названия (как на карточках), текст карточки и alt обложки
CASE_TXT = {
    "en": {
        "crm": ("Sales CRM", "Designed an internal tool for the sales team: from first inquiry to offers and financial calculations.", "Sales CRM: meeting schedule on a tablet"),
        "dashboard": ("Financial dashboard", "Designed a financial monitoring module: plan vs. actual, periods and data versions in one interface.", "Financial monitoring dashboard on a monitor"),
        "tourism": ("Travel company website", "Rebuilt the information architecture, developed the design concept and 30+ responsive layouts.", "Travel company website: Lake Baikal page on a monitor"),
        "design-system": ("Design system", "Migrated SaaS delivery storefronts to components and variables.", "Delivery app: cart screen on a phone"),
        "restaurant": ("Restaurant website", "Designed a website focused on delivery and table booking.", "Restaurant website on a tablet"),
    },
    "ru": {
        "crm": ("CRM для отдела продаж", "Спроектировал внутренний сервис для отдела продаж: от первого обращения до офферов и финансовых расчётов.", "CRM для отдела продаж: график встреч на планшете"),
        "dashboard": ("Финансовый дашборд", "Спроектировал модуль финансового мониторинга: план и факт, периоды и версии данных в одном интерфейсе.", "Финансовый дашборд на мониторе"),
        "tourism": ("Сайт туристической компании", "Пересобрал информационную архитектуру, разработал дизайн-концепцию и более 30 адаптивных макетов.", "Сайт туристической компании: страница про Байкал на мониторе"),
        "design-system": ("Дизайн-система", "Перевёл клиентские витрины SaaS-платформы доставки на компоненты и переменные.", "Приложение доставки: экран корзины на телефоне"),
        "restaurant": ("Сайт для ресторана", "Спроектировал сайт с фокусом на доставку и бронированием столов.", "Сайт ресторана на планшете"),
    },
}
# заголовок карточки (главная и «Другие кейсы»), если он не совпадает с названием кейса
CARD_TITLE = {"en": {"design-system": "Delivery service"}, "ru": {"design-system": "Сервис доставки"}}

esc = html.escape
TR = dict(zip("абвгдежзийклмнопрстуфхцчшщъыьэюя", ["a", "b", "v", "g", "d", "e", "zh", "z", "i", "i", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


def slugify(s):
    s = "".join(TR.get(ch, ch) for ch in s.lower().replace("ё", "е"))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "section"


# ---------------------------------------------------------------------------------------------
#  Пути между языками
# ---------------------------------------------------------------------------------------------
def pre(lang, kind):
    """префикс до корня сайта: кейс/главная × en/ru"""
    return "../" * ((lang == "ru") + (kind == "case"))


def page_url(lang, kind, slug=None, *, from_lang, from_kind):
    """относительный URL страницы (lang, kind, slug) из страницы (from_lang, from_kind)"""
    p = pre(from_lang, from_kind)
    path = ("ru/" if lang == "ru" else "") + ("index.html" if kind == "home" else f"cases/{slug}.html")
    return p + path


def alt_urls(lang, kind, slug):
    return (page_url("en", kind, slug, from_lang=lang, from_kind=kind),
            page_url("ru", kind, slug, from_lang=lang, from_kind=kind))


# ---------------------------------------------------------------------------------------------
#  Картинки, фигуры, слайдеры
# ---------------------------------------------------------------------------------------------
def img_tag(key, alt, p, *, eager=False):
    w, h = DIM[key]
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    remote = "" if key in LOCAL else f' data-remote="{REMOTE}{key}.webp"'
    return (f'<img src="{p}assets/cases/{key}.webp"{remote} '
            f'width="{w}" height="{h}" alt="{esc(alt)}" {load}>')


def ratio(keys):
    """aspect-ratio рамки: у самой «высокой» картинки группы, чтобы остальные не обрезались"""
    k = min(keys, key=lambda k: DIM[k][0] / DIM[k][1])
    return f"{DIM[k][0]}/{DIM[k][1]}"


CHEV_L = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15.5 5 8.5 12l7 7"/></svg>'
CHEV_R = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8.5 5l7 7-7 7"/></svg>'
MAIL_SVG = '<svg width="20" height="16" viewBox="0 0 20 16" aria-hidden="true"><path fill="currentColor" d="M2 0h16a2 2 0 012 2v.5l-10 6.4L0 2.5V2a2 2 0 012-2zM0 5l9.5 6a1 1 0 001 0L20 5v9a2 2 0 01-2 2H2a2 2 0 01-2-2z"/></svg>'
X_SVG = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M.75.75l12.5 12.5M13.25.75L.75 13.25"/></svg>'


def figure_html(fig, p):
    """fig: k — картинка, c — подпись (она же alt), alt — свой alt (если подписи нет)"""
    k, c = fig["k"], fig.get("c", "")
    alt = fig.get("alt", c)
    cap = f"<figcaption>{esc(c)}</figcaption>" if c else ""
    cls = "fig" + (" fig--line" if fig.get("line") else "") + (" fig--crop" if fig.get("crop") else "")
    return (f'<figure class="{cls}" style="--ar:{fig.get("crop") or ratio([k])}">'
            f'<div class="fig__frame">{img_tag(k, alt, p)}</div>{cap}</figure>')


def video_html(v, p):
    """зацикленное видео без звука вместо картинки: автозапуск (muted + playsinline), постер — первый кадр; play/pause и prefers-reduced-motion — в case.js"""
    k, c = v["k"], v.get("c", "")
    w, h = VIDEO[k]
    cap = f"<figcaption>{esc(c)}</figcaption>" if c else ""
    return (f'<figure class="fig fig--video" style="--ar:{w}/{h}"><div class="fig__frame">'
            f'<video data-loop autoplay muted loop playsinline preload="metadata" disablepictureinpicture width="{w}" height="{h}" '
            f'poster="{p}assets/cases/{k}_poster.webp" role="img" aria-label="{esc(v.get("alt", c))}">'
            f'<source src="{p}assets/cases/{k}.mp4" type="video/mp4"></video></div>{cap}</figure>')


PLAY_SVG = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M6.84 5.6v12.8a1 1 0 0 0 1.52.85l10.4-6.4a1 1 0 0 0 0-1.7L8.36 4.75A1 1 0 0 0 6.84 5.6z"/></svg>'
PAUSE_SVG = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M7 5h3.4v14H7zM13.6 5H17v14h-3.4z"/></svg>'
VOL_SVG = ('<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M4 9.5v5h3.6l4.4 3.6V5.9L7.6 9.5H4z"/>'
           '<path fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" d="M15.4 9.2a4 4 0 0 1 0 5.6M17.6 6.8a7.4 7.4 0 0 1 0 10.4"/></svg>')
MUTE_SVG = ('<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M4 9.5v5h3.6l4.4 3.6V5.9L7.6 9.5H4z"/>'
            '<path fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" d="M15.6 9.6l4.8 4.8M20.4 9.6l-4.8 4.8"/></svg>')


def player_html(k, label, L, p):
    """плеер для полного видео: <dialog> поверх страницы, открывается кнопкой Play на обложке или ссылкой #video.
       Видео не грузится, пока плеер закрыт (src подставляет case.js); перемотка, звук, закрытие — свои кнопки"""
    w, h = VIDEO[k]
    t = lambda key: esc(L[key])
    return f"""
  <dialog class="player" id="video-player" data-hash="video" data-src="{p}assets/cases/{k}.mp4" aria-label="{esc(label)}">
    <button class="player__close" type="button" data-player-close aria-label="{t("close")}">{X_SVG}</button>
    <div class="player__box" style="--ar:{w}/{h};--arn:{w / h:.4f}">
      <div class="player__stage" tabindex="-1" autofocus>
        <video class="player__video" playsinline preload="none" disablepictureinpicture width="{w}" height="{h}" poster="{p}assets/cases/{k}_poster.webp"></video>
        <span class="player__spin" aria-hidden="true"></span>
        <button class="player__big" type="button" data-player-toggle tabindex="-1" aria-label="{t("player_play")}">{PLAY_SVG}</button>
      </div>
      <div class="player__bar">
        <button class="player__btn" type="button" data-player-toggle aria-label="{t("player_play")}" data-label-play="{t("player_play")}" data-label-pause="{t("player_pause")}">
          <span class="i-play">{PLAY_SVG}</span><span class="i-pause">{PAUSE_SVG}</span></button>
        <span class="player__time" data-player-cur role="timer" aria-label="{t("player_time")}">0:00</span>
        <input class="player__seek" type="range" min="0" max="1000" step="1" value="0" aria-label="{t("player_seek")}" data-player-seek>
        <span class="player__time" data-player-dur>0:00</span>
        <button class="player__btn" type="button" data-player-mute aria-label="{t("player_mute")}" data-label-mute="{t("player_mute")}" data-label-unmute="{t("player_unmute")}">
          <span class="i-vol">{VOL_SVG}</span><span class="i-muted">{MUTE_SVG}</span></button>
      </div>
    </div>
  </dialog>
"""


def slide_html(f, p, style):
    """слайд карусели; style первого fig: "" — слайд 700 с подписью (кейсы), "sq" — квадрат 304, "merch" — товар на прозрачном фоне"""
    c = f.get("c", "")
    cap = f"<figcaption>{esc(c)}</figcaption>" if c else ""
    st = ""
    if style == "merch":     # ширина слайда = ширина файла (рендер 2×) / 2; высота у всех одна
        w, h = DIM[f["k"]]
        st = f' style="--sw:{w / 2:g}px;--sar:{w}/{h}"'
    return (f'<figure class="slide"{st}><div class="slide__frame">{img_tag(f["k"], f.get("alt", c), p)}</div>{cap}</figure>')


def slider_html(figs, label, p, L):
    keys = [f["k"] for f in figs]
    style = figs[0].get("s", "")
    slides = "".join(slide_html(f, p, style) for f in figs)
    bars = "".join(f'<button type="button" aria-label="{L["slide"]} {i + 1}" aria-current="{"true" if i == 0 else "false"}"></button>'
                   for i in range(len(figs)))
    cls = "slider" + (f" slider--{style}" if style else "")
    return (f'<div class="{cls}" data-slider style="--ar:{ratio(keys)}" role="group" aria-roledescription="carousel" aria-label="{esc(label)}">'
            f'<div class="slider__track" tabindex="0">{slides}</div>'
            f'<div class="slider__ctrl"><div class="slider__bars">{bars}</div>'
            f'<div class="slider__arrows"><button class="arrow" type="button" data-prev aria-label="{L["prev"]}">{CHEV_L}</button>'
            f'<button class="arrow" type="button" data-next aria-label="{L["next"]}">{CHEV_R}</button></div></div></div>')


def ul_html(items, after=0):
    """after — отступ до следующего абзаца в px (если больше обычного; в макете сэмплера после первого списка 24, а не 16)"""
    return (f'<ul style="margin-bottom:{after}px">' if after else "<ul>") + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"


def block_html(blocks, label, p, L):
    """блоки секции -> html (подряд идущие fig превращаются в слайдер)"""
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        if b["t"] == "fig":
            j = i
            while j < len(blocks) and blocks[j]["t"] == "fig" and blocks[j].get("s", "") == b.get("s", ""):   # другая карусель (поле s) — отдельная группа
                j += 1
            figs = blocks[i:j]
            out.append(figure_html(figs[0], p) if len(figs) == 1 else slider_html(figs, label, p, L))
            i = j
            continue
        if b["t"] == "video":
            out.append(video_html(b, p))
        elif b["t"] == "p":
            out.append("<p>" + esc(b["v"]).replace("\n", "<br>") + "</p>")    # \n в тексте — перенос строки внутри абзаца (как в макете)
        elif b["t"] == "ul":
            out.append(ul_html(b["v"], b.get("after", 0)))
        elif b["t"] == "ba":
            out.append(f'<div class="ba"><div><h3>{L["before"]}</h3>' + ul_html(b["was"]) +
                       f'</div><div><h3>{L["after"]}</h3>' + ul_html(b["now"]) + "</div></div>")
        i += 1
    return "".join(out)


def sections_html(blocks, p, L):
    secs, cur = [], None
    for b in blocks:
        if b["t"] == "h":
            cur = {"h": b["v"], "nav": b.get("nav", b["v"]), "blocks": []}     # nav — короткое название пункта меню, если оно не совпадает с заголовком
            secs.append(cur)
        elif cur is not None:
            cur["blocks"].append(b)
    used, out, nav = set(), [], []
    for s in secs:
        sid = base = slugify(s["h"])
        n = 2
        while sid in used:
            sid = f"{base}-{n}"; n += 1
        used.add(sid)
        nav.append((sid, s["nav"]))
        out.append(f'<section class="sec" id="{sid}"><h2 class="sec__h">{esc(s["h"])}</h2>'
                   f'{block_html(s["blocks"], s["h"], p, L)}</section>')
    return "".join(out), nav


# ---------------------------------------------------------------------------------------------
#  Общие куски страницы
# ---------------------------------------------------------------------------------------------
def asset(name, p):
    """адрес CSS/JS с версией (хеш содержимого): GitHub Pages кеширует файлы на ~10 минут, и без версии после выкладки
    браузер мог получить новый HTML со старым styles.css — вёрстка «разъезжалась» до обновления кеша.
    Правишь CSS/JS — запусти python3 tools/build.py, чтобы версия в HTML обновилась."""
    v = hashlib.md5(open(os.path.join(ROOT, name), "rb").read()).hexdigest()[:8]
    return f"{p}{name}?v={v}"


def head_html(L, kind, title, desc, p):
    ru = L["lang"] == "ru"
    preload = "".join(f'<link rel="preload" href="{p}fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n'
                      for f in (["geist-cyrillic-400-normal", "geist-latin-400-normal", "geist-cyrillic-500-normal", "geist-latin-500-normal",
                                 "playfair-display-cyrillic-400-normal", "playfair-display-latin-400-normal"] if ru else
                                ["geist-latin-400-normal", "geist-latin-500-normal", "playfair-display-latin-400-normal"]))
    if kind != "case":  # Geist Light (300) нужен только главной
        preload += "".join(f'<link rel="preload" href="{p}fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n'
                           for f in (["geist-cyrillic-300-normal", "geist-latin-300-normal"] if ru else ["geist-latin-300-normal"]))
    case_css = f'<link rel="stylesheet" href="{asset("case.css", p)}">\n' if kind == "case" else ""
    case_js = f'<script src="{asset("case.js", p)}"></script>\n' if kind == "case" else ""
    return f"""<!DOCTYPE html>
<html lang="{L["lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{preload}<link rel="stylesheet" href="{asset("styles.css", p)}">
{case_css}<script src="{asset("site.js", p)}"></script>
{case_js}</head>
<body{' class="case-page"' if kind == "case" else ""}>
"""


def header_html(L, kind, slug, p):
    lang = L["lang"]
    en_url, ru_url = alt_urls(lang, kind, slug)
    home = "#top" if kind == "home" else p + ("ru/index.html" if lang == "ru" else "index.html")
    # главная в языке страницы: из case-страницы это ../index.html (в том же языковом каталоге)
    if kind == "case":
        home = "../index.html"
    cur_en = ' aria-current="true"' if lang == "en" else ""
    cur_ru = ' aria-current="true"' if lang == "ru" else ""
    flag = "gb" if lang == "en" else "ru"
    return f"""
<header class="header">
  <div class="header__in">
    <a class="brand" href="{home}" aria-label="{esc(L["brand_aria"])}">
      <span class="avatar" aria-hidden="true"><img src="{p}assets/avatar-ilya.webp" width="36" height="36" alt=""><i class="avatar__dot"></i></span>
      <span class="brand__name">{esc(L["name"])}</span>
    </a>
    <div class="header__actions">
      {'' if kind == "home" else f'<a class="btn" href="#contacts" data-contact>{esc(L["touch"])}</a>'}
      <div class="langmenu">
        <button class="flag" type="button" aria-label="{esc(L["flag_label"])}" aria-haspopup="true" aria-expanded="false" aria-controls="langpop"><img src="{p}assets/flag-{flag}.png" width="20" height="20" alt=""></button>
        <div class="langpop" id="langpop" hidden>
          <a href="{en_url}" lang="en" hreflang="en"{cur_en}><img src="{p}assets/flag-gb.png" width="20" height="20" alt="">English</a>
          <a href="{ru_url}" lang="ru" hreflang="ru"{cur_ru}><img src="{p}assets/flag-ru.png" width="20" height="20" alt="">Русский</a>
        </div>
      </div>
    </div>
  </div>
</header>
"""


def chips_html(p):
    return (f'<a class="chip" href="{TELEGRAM}" target="_blank" rel="noopener"><img src="{p}assets/icon-telegram.png" width="24" height="24" alt="">Telegram</a>\n'
            f'      <a class="chip" href="{LINKEDIN}" target="_blank" rel="noopener"><img src="{p}assets/icon-linkedin.png" width="24" height="24" alt="">LinkedIn</a>')


def strip_br(text, drop=("br-t", "br-m")):
    """убирает из текста ручные переносы для указанных диапазонов (остальные остаются)"""
    def f(m):
        cls = [c for c in m.group(1).split() if c not in drop]
        return f'<br class="{" ".join(cls)}">' if cls else ""
    return re.sub(r'<br class="([^"]*)">', f, text)


def about_html(L, p, kind="home"):
    # переносы br-t / br-m сняты с макетов главной (текст 15 px, Light); на страницах кейсов у блока другой кегль —
    # там на планшете и мобильном текст переносится сам
    text = strip_br(L["about_text"]) if kind == "case" else L["about_text"]
    return f"""
  <!-- ============ About me ============ -->
  <section class="about" id="contacts">
    <h2 class="h2">{esc(L["about_h"])}</h2>
    <p class="about__text">{text}</p>

    <h3 class="about__h3">{esc(L["contacts"])}</h3>
    <a class="mail" href="mailto:{EMAIL}">
      {MAIL_SVG}
      {EMAIL}
    </a>
    <div class="links">
      {chips_html(p)}
    </div>
  </section>
"""


def modal_html(L, p):
    return f"""
<dialog class="modal" id="contact-modal" aria-labelledby="contact-title">
  <button class="modal__close" type="button" data-modal-close aria-label="{esc(L["close"])}">{X_SVG}</button>
  <h2 class="modal__title" id="contact-title">{esc(L["contacts"])}</h2>
  <a class="mail" href="mailto:{EMAIL}">{MAIL_SVG}{EMAIL}</a>
  <div class="links">
    {chips_html(p)}
  </div>
  <a class="modal__cta" href="{CALENDLY}" target="_blank" rel="noopener">{esc(L["book"])}</a>
</dialog>
"""


def footer_html(L, kind, slug):
    lang = L["lang"]
    en_url, ru_url = alt_urls(lang, kind, slug)
    cur_en = ' aria-current="true"' if lang == "en" else ""
    cur_ru = ' aria-current="true"' if lang == "ru" else ""
    return f"""
<footer class="footer">
  <div class="footer__in">
    <span>© 2026</span>
    <span class="lang"><a href="{en_url}" lang="en" hreflang="en"{cur_en}>EN</a> / <a href="{ru_url}" lang="ru" hreflang="ru"{cur_ru}>RU</a></span>
  </div>
</footer>
"""


def tail_html(L, kind, slug, p):
    return about_html(L, p, kind) + "\n</main>\n" + footer_html(L, kind, slug) + modal_html(L, p) + "\n</body>\n</html>\n"


# ---------------------------------------------------------------------------------------------
#  Карточки кейсов (главная и «Другие кейсы»): обложка = заглавная картинка страницы кейса
# ---------------------------------------------------------------------------------------------
# ручные переносы в текстах карточек главной: ≥1232 (Home_1440) · 600–959 (Home_768) · 385–480 (Home_390)
CARD_BR = {
    "ru": {"crm": 'Спроектировал внутренний сервис для<br class="br-m"> отдела продаж:<br class="br-w br-t"> от первого обращения<br class="br-m"> до офферов и финансовых расчётов.',
           "dashboard": 'Спроектировал модуль финансового<br class="br-m"> мониторинга:<br class="br-w br-t"> план и факт, периоды<br class="br-m"> и версии данных в одном интерфейсе.',
           "tourism": 'Пересобрал информационную<br class="br-m"> архитектуру,<br class="br-w"> разработал<br class="br-t br-m"> дизайн-концепцию и более 30<br class="br-w br-m"> адаптивных макетов.',
           "design-system": 'Перевёл клиентские витрины SaaS-<br class="br-w br-m">платформы доставки<br class="br-t"> на компоненты<br class="br-w br-m"> и переменные.',
           "restaurant": 'Спроектировал сайт с фокусом на<br class="br-m"> доставку<br class="br-w br-t"> и бронированием столов.'},
}


def card_html(cid, L, p, href, home=False):
    lang = L["lang"]
    c = next(c for c in DATA[lang] if c["id"] == cid)
    h1, text, alt = CASE_TXT[lang][cid]
    h1 = CARD_TITLE[lang].get(cid, h1)
    k = COVERS[cid] + "_s"
    w, h = DIM[k]
    text_html = (CARD_BR.get(lang, {}).get(cid) if home else None) or esc(text)
    im = img_tag(k, alt, p)
    return (f'<li><a class="card" href="{href}"><span class="card__media">{im}</span>'
            f'<span class="card__body"><span class="card__title">{esc(h1)}</span>'
            f'<span class="card__text">{text_html}</span></span></a></li>')


def more_html(cid, L, p):
    i = ORDER.index(cid)
    others = [ORDER[(i + k) % len(ORDER)] for k in range(1, len(ORDER))]     # все остальные кейсы по кругу
    return (f'<section class="more" aria-label="{esc(L["more"])}"><h2 class="h2">{esc(L["more"])}</h2>'
            '<ul class="more__grid">' + "".join(card_html(o, L, p, f"{SLUG[o]}.html") for o in others) + "</ul></section>")


def facts_html(c, L):
    rows = [(L["type"], " · ".join(c["kind"]))] + [(k, v) for k, v in c["meta"]]
    out = ['<dl class="facts">']
    for k, v in rows:
        out.append(f'<div class="facts__row"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>')
    if c.get("link"):
        l = c["link"]
        out.append(f'<div class="facts__row"><dt>{L["website"]}</dt><dd><a href="{esc(l["href"])}" target="_blank" rel="noopener">{esc(l["label"])} ↗</a></dd></div>')
    for l in c.get("links", []):      # собственные ссылки проекта (сайт, соцсети) — у пет-проектов
        out.append(f'<div class="facts__row"><dt>{esc(l["k"])}</dt><dd><a href="{esc(l["href"])}" target="_blank" rel="noopener">{esc(l["label"])} ↗</a></dd></div>')
    out.append("</dl>")
    if c.get("nda"):
        out.append(f'<p class="note"><strong>{L["nda"]}</strong>{esc(c["nda"])}</p>')
    return "".join(out)


# ---------------------------------------------------------------------------------------------
#  Пет-проекты: карточки на главной и текстовые страницы (без картинок и без ссылок на кейсы)
# ---------------------------------------------------------------------------------------------
# текст карточки и alt обложки (название берётся из pets_*.json)
PET_TXT = {
    "en": {"sampler": ("Developed an iOS app for recording, loading, playing back and processing samples in real time.",
                       "Sampler app on an iPhone held in both hands"),
           "radio": ("Developed the branding, website and graphics for social media and streaming platforms.",
                     "Tape Town online radio on a smartphone screen")},
    "ru": {"sampler": ("Разработал iOS приложение с возможностью записи, загрузки, воспроизведения и обработки семплов в реальном времени",
                       "Приложение-сэмплер на iPhone в руках"),
           "radio": ("Разработал брендинг, сайт и графические материалы для социальных сетей и стриминговых платформ",
                     "Онлайн-радио Tape Town на экране смартфона")},
}
# ручные переносы в текстах карточек: ≥1232 (Home_1440) · 600–959 · 385–480; между ними текст переносится сам
PET_BR = {
    "ru": {"sampler": 'Разработал iOS приложение с<br class="br-m"> возможностью<br class="br-t"> записи, загрузки,<br class="br-w br-m"> воспроизведения и обработки<br class="br-t br-m"> семплов в реальном времени',
           "radio": 'Разработал брендинг, сайт и<br class="br-m"> графические материалы<br class="br-w br-t"> для<br class="br-m"> социальных сетей и<br class="br-m"> стриминговых платформ'},
}


def pet_card_html(pid, L, p, href=None):
    lang = L["lang"]
    c = next(c for c in PET_DATA[lang] if c["id"] == pid)
    text, alt = PET_TXT[lang][pid]
    text_html = PET_BR.get(lang, {}).get(pid) or esc(text)
    href = href or f"cases/{PET_SLUG[pid]}.html"      # на главной — из корня; на страницах пет-проектов передаётся ссылка рядом
    return (f'<li><a class="card" href="{href}"><span class="card__media">{img_tag(PET_COVERS[pid] + "_s", alt, p)}</span>'
            f'<span class="card__body"><span class="card__title">{esc(c["title"])}</span>'
            f'<span class="card__text">{text_html}</span></span></a></li>')


def pets_more_html(pid, L, p):
    """«Другие пет-проекты» под страницей пет-проекта с обложкой (кейсов здесь нет)"""
    others = [o for o in PETS if o != pid]
    h = esc(L["more_pets"]).replace("пет-проекты", '<span class="nw">пет-проекты</span>')    # не рвём слово по дефису
    return (f'<section class="more more--pets" aria-label="{esc(L["more_pets"])}"><h2 class="h2">{h}</h2>'
            '<ul class="more__grid">' + "".join(pet_card_html(o, L, p, f"{PET_SLUG[o]}.html") for o in others) + "</ul></section>")


def build_pet(pid, lang):
    """страница пет-проекта. Без поля hero — только текст (заголовок, описание, факты, разделы), с hero — как страница кейса:
       обложка, меню, разделы с картинками и каруселями, без блока фактов; внизу «Другие пет-проекты». Ссылок на кейсы нет."""
    L = T[lang]
    c = next(c for c in PET_DATA[lang] if c["id"] == pid)
    slug = PET_SLUG[pid]
    p = pre(lang, "case")
    hero = c.get("hero")
    secs, nav = sections_html(list(c["blocks"]), p, L)
    page = head_html(L, "case", f'{c["title"]} · {L["title_suffix"]}', c["lead"], p)
    page += header_html(L, "case", slug, p)
    hero_html = ""
    if hero:
        vid = hero.get("video")      # ключ из VIDEO: на обложке кнопка Play, по клику (или по ссылке #video) открывается плеер
        play = (f'<button class="play-cover" type="button" data-player-open aria-haspopup="dialog" aria-controls="video-player" aria-label="{esc(L["player_watch"])}">'
                f'<span class="play-cover__icon">{PLAY_SVG}</span></button>') if vid else ""
        hero_html = f"""
  <figure class="case-hero">
    <div class="case-hero__frame">{img_tag(hero["k"], hero["alt"], p, eager=True)}{play}</div>
  </figure>
{player_html(vid, f'{L["player_label"]}: {c.get("h1", c["title"])}', L, p) if vid else ""}"""
    page += f"""
<main id="top">

  <header class="case-head{" case-head--c" if c.get("narrow_lead") else ""}">
    <h1 class="case-title">{esc(c.get("h1", c["title"]))}</h1>
    <p class="case-lead">{esc(c["lead"])}</p>
  </header>
{hero_html}
  <div class="case-body{"" if hero else " case-body--text"}{" case-body--tight" if c.get("tight_lists") else ""}"{f' style="--main-w:{c["main_w"]}px"' if c.get("main_w") else ""}>
    <nav class="case-nav" aria-label="{esc(L["nav_aria"])}"><ul>{''.join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in nav)}</ul></nav>
    <div class="case-content">
      {"" if hero else facts_html(c, L)}
      {secs}
    </div>
  </div>
{pets_more_html(pid, L, p) if hero else ""}"""
    page += tail_html(L, "case", slug, p)
    out = os.path.join(ROOT, "ru" if lang == "ru" else "", "cases")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, slug + ".html"), "w", encoding="utf-8").write(page)
    return len(nav)


# ---------------------------------------------------------------------------------------------
#  Страница кейса
# ---------------------------------------------------------------------------------------------
def build_case(cid, lang):
    L = T[lang]
    c = next(c for c in DATA[lang] if c["id"] == cid)
    slug = SLUG[cid]
    p = pre(lang, "case")
    h1 = CASE_TXT[lang][cid][0]
    cover = COVERS[cid]                                 # заглавная картинка — обложка кейса (та же, что на карточке главной)
    blocks = list(c["blocks"])
    secs, nav = sections_html(blocks, p, L)
    page = head_html(L, "case", f'{c["title"]} · {L["title_suffix"]}', c["lead"], p)
    page += header_html(L, "case", slug, p)
    page += f"""
<main id="top">

  <header class="case-head">
    <h1 class="case-title">{esc(h1)}</h1>
    <p class="case-lead">{esc(c["lead"])}</p>
  </header>

  <figure class="case-hero">
    <div class="case-hero__frame">{img_tag(cover, CASE_TXT[lang][cid][2], p, eager=True)}</div>
  </figure>

  <div class="case-body">
    <nav class="case-nav" aria-label="{esc(L["nav_aria"])}"><ul>{''.join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in nav)}</ul></nav>
    <div class="case-content">
      {facts_html(c, L)}
      {secs}
    </div>
  </div>

  {more_html(cid, L, p)}
"""
    page += tail_html(L, "case", slug, p)
    out = os.path.join(ROOT, "ru" if lang == "ru" else "", "cases")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, slug + ".html"), "w", encoding="utf-8").write(page)
    return len(nav), page.count('class="slider"')


# ---------------------------------------------------------------------------------------------
#  Главная
# ---------------------------------------------------------------------------------------------
def build_home(lang):
    L = T[lang]
    p = pre(lang, "home")
    cards = "\n".join(card_html(cid, L, p, f"cases/{SLUG[cid]}.html", home=True) for cid in HOME_CARDS)
    jobs = "".join(f"""
      <li class="job">
        <span class="job__dot" aria-hidden="true"></span>
        <div class="job__body">
          <h3 class="job__role">{esc(role)}</h3>
          <p class="job__meta"><span>{years}</span><i aria-hidden="true">•</i><span>{esc(co)}</span><i aria-hidden="true">•</i><span>{esc(L["remote"])}</span></p>
          <p class="job__text">{txt}</p>
        </div>
      </li>""" for role, years, co, txt in L["jobs"])
    pets = "\n".join(pet_card_html(pid, L, p) for pid in PETS)
    page = head_html(L, "home", L["title_home"], L["desc_home"], p)
    page += header_html(L, "home", None, p)
    page += f"""
<main id="top">

  <!-- ============ Hero ============ -->
  <section class="hero">
    <p class="status"><i class="status__dot" aria-hidden="true"></i>{esc(L["status"])}</p>
    <h1 class="hero__title">{esc(L["hero_title"])}</h1>
    <p class="hero__sub">{L["hero_sub"]}</p>
    <a class="btn btn--lg" href="#contacts" data-contact>{esc(L["touch"])}</a>
  </section>

  <!-- ============ Cases ============ -->
  <section class="cases" aria-label="{esc(L["cases_aria"])}">
    <ul class="cases__grid">
{cards}
    </ul>
  </section>

  <!-- ============ Story / recommendation ============ -->
  <section class="story" aria-label="{esc(L["story_aria"])}">
    <img class="story__avatar" src="{p}assets/avatar-roman-runzhin.webp" width="120" height="120" alt="{esc(L["story_name"])}" loading="lazy">
    <p class="story__name">{esc(L["story_name"])}</p>
    <p class="story__role">{esc(L["story_role"])}</p>
    <blockquote class="story__quote">
      <p>{L["story_quote"]}</p>
    </blockquote>
  </section>

  <!-- ============ Work experience ============ -->
  <section class="work" id="experience">
    <h2 class="h2">{esc(L["work_h"])}</h2>
    <p class="work__sub">{L["work_sub"]}</p>
    <a class="cv" href="{p}assets/Ilya-Andreev-CV.pdf" download="Ilya-Andreev-CV.pdf">
      <img src="{p}assets/icon-doc.png" width="17" height="24" alt="">
      {esc(L["cv"])}
    </a>

    <ol class="timeline">{jobs}
    </ol>
  </section>

  <!-- ============ Side projects ============ -->
  <section class="pets" id="pets" aria-label="{esc(L["pets_aria"])}">
    <h2 class="h2">{esc(L["pets_h"])}</h2>
    <p class="work__sub pets__sub">{L["pets_sub"]}</p>
    <div class="cases cases--pets">
      <ul class="cases__grid">
{pets}
      </ul>
    </div>
  </section>
"""
    page += tail_html(L, "home", None, p)
    out = os.path.join(ROOT, "ru" if lang == "ru" else "")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)


# ---------------------------------------------------------------------------------------------
#  Сверка с макетами
# ---------------------------------------------------------------------------------------------
PX = "data:image/gif;base64,R0lGODlhAQABAIAAAMzMzAAAACH5BAAAAAAALAAAAAABAAEAAAICRAEAOw=="


def build_replica():
    """Шаблон Case_1440.png с его плейсхолдерами — для калибровки отступов."""
    L = T["en"]
    p = "../"
    crm = next(c for c in DATA["en"] if c["id"] == "crm")
    p1, p2 = crm["blocks"][4]["v"], crm["blocks"][5]["v"]

    def sec(sid, ps):
        return f'<section class="sec" id="{sid}"><h2 class="sec__h">Context</h2><p>{esc(ps[0])}</p><p>{esc(ps[1])}</p></section>'

    def slide(cap):
        return (f'<figure class="slide"><div class="slide__frame"><img src="{PX}" width="1080" height="807" alt=""></div>'
                f'<figcaption>{cap}</figcaption></figure>')
    cap = "CDTO at Keep Calm"
    slider = ('<div class="slider" data-slider style="--ar:3/2"><div class="slider__track" tabindex="0">' +
              slide(cap) + slide(cap) + slide(cap) +
              '</div><div class="slider__ctrl"><div class="slider__bars"><button type="button" aria-current="true"></button><button type="button" aria-current="false"></button><button type="button" aria-current="false"></button></div>'
              f'<div class="slider__arrows"><button class="arrow" type="button" data-prev>{CHEV_L}</button><button class="arrow" type="button" data-next>{CHEV_R}</button></div></div></div>')
    nav = ["Context", "The challenge", "Approach", "The flow", "On mobile"]
    secs = (sec("a", (p1, p2)) +
            f'<section class="sec" id="b"><h2 class="sec__h">Context</h2><p>{esc(p1)}</p><p>{esc(p2)}</p>{slider}</section>' +
            sec("c", (p1, p2)))
    page = head_html(L, "case", "Replica", "", p)
    page = page.replace("</head>", "<style>.sec p+p{margin-top:0}</style></head>")
    page += header_html(L, "case", "sales-crm", p)
    page += f"""
<main id="top">
  <header class="case-head"><h1 class="case-title">Sales CRM</h1><p class="case-lead">{esc(crm["lead"])}</p></header>
  <figure class="case-hero"><div class="case-hero__frame"></div></figure>
  <div class="case-body">
    <nav class="case-nav"><ul>{''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in zip('abcde', nav))}</ul></nav>
    <div class="case-content">{secs}</div>
  </div>
  {more_html('crm', L, p)}
"""
    page += tail_html(L, "case", "sales-crm", p)
    open(os.path.join(ROOT, "cases", "_replica.html"), "w", encoding="utf-8").write(page)


def build_modal():
    """Модалка отдельно, в рамке 352×307 (без подложки) — для сверки с Frame_1321316017.png."""
    L, p = T["en"], "../"
    body = modal_html(L, p).replace('<dialog class="modal" id="contact-modal"',
                                    '<dialog class="modal" open style="position:absolute;inset:0 auto auto 0;margin:0;animation:none;box-shadow:none;height:307px;max-height:none;max-width:none"')
    page = head_html(L, "case", "Modal", "", p).replace('<body class="case-page">', '<body style="margin:0;overflow:hidden;background:#fff">') + body + "</body></html>"
    open(os.path.join(ROOT, "cases", "_modal.html"), "w", encoding="utf-8").write(page)


# ---------------------------------------------------------------------------------------------
#  Скрытая страница тестового задания
# ---------------------------------------------------------------------------------------------
def build_ai_assistant():
    """cases/ai-assistant.html: отдельная страница без шапки с языком и «Get in touch», без «Обо мне», футера и ссылок на другие
       страницы (site.js не подключаем). Для поисковиков закрыта: noindex, nofollow."""
    p = "../"
    title = "AI-ассистент для корпоративной системы · Илья Андреев"
    desc = "Первый экран AI-ассистента, встроенного в интерфейс корпоративной системы"
    fonts = ["geist-cyrillic-400-normal", "geist-cyrillic-500-normal", "playfair-display-cyrillic-400-normal"]
    preload = "".join(f'<link rel="preload" href="{p}fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n' for f in fonts)
    head = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{preload}<link rel="stylesheet" href="{asset("styles.css", p)}">
<link rel="stylesheet" href="{asset("case.css", p)}">
<link rel="stylesheet" href="{asset("orb.css", p)}">
<link rel="stylesheet" href="{asset("ai-case.css", p)}">
<script src="{asset("case.js", p)}"></script>
<script src="{asset("orb.js", p)}" defer></script>
</head>
<body class="case-page">

"""
    body = open(os.path.join(HERE, "ai_assistant.html"), encoding="utf-8").read()
    body = re.sub(r"^<!--.*?-->\n", "", body, count=1, flags=re.S).replace("{{P}}", p)
    out = os.path.join(ROOT, "cases")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, AI_PAGE + ".html"), "w", encoding="utf-8").write(head + body.rstrip("\n") + "\n\n</body>\n</html>\n")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    os.makedirs(os.path.join(ROOT, "cases"), exist_ok=True)
    if arg == "replica":
        build_replica(); print("replica built")
    elif arg == "modal":
        build_modal(); print("modal built")
    else:
        keep = {SLUG[c] + ".html" for c in ORDER} | {PET_SLUG[c] + ".html" for c in PETS} | {AI_PAGE + ".html"}
        for lang in ("en", "ru"):
            build_home(lang)
            for cid in ORDER:
                print(lang, cid, build_case(cid, lang))
            for pid in PETS:
                print(lang, "pet", pid, build_pet(pid, lang))
            # страницы кейсов, которых больше нет в ORDER, удаляем
            d = os.path.join(ROOT, "ru" if lang == "ru" else "", "cases")
            for f in os.listdir(d):
                if f.endswith(".html") and not f.startswith("_") and f not in keep:
                    os.remove(os.path.join(d, f)); print("удалён", lang, f)
        build_ai_assistant(); print("cases/" + AI_PAGE + ".html")
