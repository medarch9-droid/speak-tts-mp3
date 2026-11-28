"""Speak TTS MP3 — خادم صغير يحوّل النص إلى صوت MP3 باستخدام edge-tts (مجاني).

يبني الصفحات بلغة الزائر على الخادم (أفضل لمحركات البحث):
  /            العربية          /en/  /fr/ ...  بقية اللغات
  /about /privacy /contact     ومثلها /en/about ...

إعدادات اختيارية تُضبط في Render ← Environment:
  SITE_URL                  رابط موقعك النهائي، مثل https://speakttsmp3.com
  SITE_EMAIL                بريد التواصل الذي يظهر في صفحة «اتصل بنا»
  ADSENSE_CLIENT            معرّف AdSense مثل ca-pub-1234567890123456 (يفعّل الإعلانات و ads.txt)
  GOOGLE_SITE_VERIFICATION  رمز التحقق من Google Search Console
"""
import html
import json
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

import edge_tts
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from voices import VOICES

ROOT = Path(__file__).parent
MAX_CHARS = 3000
VOICE_IDS = {v["id"] for lang in VOICES for v in lang["voices"]}
UI_LANGS = {"ar": "العربية", "en": "English", "zh": "中文", "es": "Español", "hi": "हिन्दी",
            "pt": "Português", "fr": "Français", "ru": "Русский", "tr": "Türkçe", "ur": "اردو"}
PAGES = ("about", "privacy", "contact")
CONTENT_LANGS = ("ar", "en")  # لغات صفحات «من نحن» و«الخصوصية» و«اتصل بنا»
PRIVACY_UPDATED = date(2026, 11, 28)

app = FastAPI(title="Speak TTS MP3", docs_url=None, redoc_url=None)


# ---------------------------------------------------------------- تحويل الصوت
class TTSRequest(BaseModel):
    text: str
    voice: str
    rate: int = 0   # نسبة مئوية من -50 إلى +50
    pitch: int = 0  # هرتز من -50 إلى +50


async def synthesize(text: str, voice: str, rate: int, pitch: int) -> bytes:
    fake = os.environ.get("FAKE_MP3")  # للاختبار المحلي فقط
    if fake:
        return Path(fake).read_bytes()
    comm = edge_tts.Communicate(
        text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz",
        proxy=os.environ.get("HTTPS_PROXY"),
    )
    audio = bytearray()
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/voices")
def voices():
    return {"max_chars": MAX_CHARS, "languages": VOICES}


# رسائل الخطأ ترجع رموزًا (empty, too_long...) وتترجمها الواجهة
@app.post("/api/tts")
async def tts(req: TTSRequest):
    text = re.sub(r"\s+", " ", req.text).strip()
    if not text:
        raise HTTPException(400, "empty")
    if len(text) > MAX_CHARS:
        raise HTTPException(400, "too_long")
    if req.voice not in VOICE_IDS:
        raise HTTPException(400, "bad_voice")
    rate = max(-50, min(50, req.rate))
    pitch = max(-50, min(50, req.pitch))
    try:
        audio = await synthesize(text, req.voice, rate, pitch)
    except Exception:
        raise HTTPException(502, "service")
    if not audio:
        raise HTTPException(502, "no_audio")
    return Response(audio, media_type="audio/mpeg",
                    headers={"Content-Disposition": 'attachment; filename="speak-tts.mp3"'})


# ---------------------------------------------------------------- الصفحات
@lru_cache
def tr(lang: str) -> dict:
    return json.loads((ROOT / "static" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))


@lru_cache
def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def fill(template: str, ctx: dict) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(ctx.get(m.group(1), "")), template)


def site_url(request: Request) -> str:
    url = os.environ.get("SITE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or str(request.base_url)
    return url.rstrip("/")


def home_path(lang: str) -> str:
    return "/" if lang == "ar" else f"/{lang}/"


def page_path(lang: str, page: str) -> str:
    return f"/{page}" if lang == "ar" else f"/{lang}/{page}"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def render(request: Request, lang: str, page: str | None) -> HTMLResponse:
    t, site = tr(lang), site_url(request)
    path_of = (lambda l: home_path(l)) if page is None else (lambda l: page_path(l, page))
    email = os.environ.get("SITE_EMAIL", "").strip()
    adsense = os.environ.get("ADSENSE_CLIENT", "").strip()
    verify = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()

    head_extra = ""
    if verify:
        head_extra += f'<meta name="google-site-verification" content="{esc(verify)}">\n'
    if adsense:
        head_extra += ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                       f'?client={esc(adsense)}" crossorigin="anonymous"></script>\n')

    ctx = {
        "lang": lang, "dir": t["dir"], "site": site, "year": date.today().year,
        "home": home_path(lang), "ui_label": esc(t["ui_label"]),
        "home_urls": json.dumps({l: home_path(l) for l in UI_LANGS}),
        "ui_options": "".join(
            f'<option value="{l}" data-url="{path_of(l)}"{" selected" if l == lang else ""}>{n}</option>'
            for l, n in UI_LANGS.items()),
        "head_extra": head_extra,
        **{f"url_{p}": page_path(lang, p) for p in PAGES},
        **{f"nav_{p}": esc(t["nav"][p]) for p in PAGES},
    }

    if page is None:
        title, desc = t["title"], t["tagline"]
        canonical = site + home_path(lang)
        alternates = [f'<link rel="alternate" hreflang="{l}" href="{site}{home_path(l)}">' for l in UI_LANGS]
        alternates.append(f'<link rel="alternate" hreflang="x-default" href="{site}/">')
        faq = [[q, a.replace("{max}", str(MAX_CHARS))] for q, a in t["faq"]]
        body = fill(read("templates/home.html"), {
            **{k: esc(v) for k, v in t.items() if isinstance(v, str)},
            "title_short": esc(t["title"].split(" — ", 1)[-1]), "max": MAX_CHARS,
            "steps_html": "".join(f"<li>{esc(s)}</li>" for s in t["steps"]),
            "faq_html": "\n    ".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>"
                                      for q, a in faq),
        })
        js_keys = ["over_limit", "normal", "play", "converting", "waking", "download_link", "male", "female",
                   "err_empty", "err_too_long", "err_bad_voice", "err_service", "err_no_audio",
                   "err_network", "err_load", "err_generic", "langs", "countries"]
        cfg = json.dumps({"lang": lang, "max": MAX_CHARS, "t": {k: t[k] for k in js_keys}},
                         ensure_ascii=False).replace("</", "<\\/")
        ld = json.dumps({"@context": "https://schema.org", "@type": "WebApplication", "name": "Speak TTS MP3",
                         "url": canonical, "description": desc, "applicationCategory": "MultimediaApplication",
                         "operatingSystem": "Any", "inLanguage": lang,
                         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
                        ensure_ascii=False).replace("</", "<\\/")
        faq_ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
            ensure_ascii=False).replace("</", "<\\/")
        ctx["scripts"] = (f'<script id="cfg" type="application/json">{cfg}</script>\n'
                          f'<script type="application/ld+json">{ld}</script>\n'
                          f'<script type="application/ld+json">{faq_ld}</script>\n'
                          '<script src="/static/app.js?v=2"></script>')
    else:
        content_lang = lang if lang in CONTENT_LANGS else "en"
        title = f'{t["nav"][page]} — Speak TTS MP3'
        desc = t["tagline"]
        # الصفحات غير المترجمة تشير إلى النسخة الإنجليزية الأصلية لتجنب المحتوى المكرر
        canonical = site + page_path(content_lang, page)
        alternates = [f'<link rel="alternate" hreflang="{l}" href="{site}{page_path(l, page)}">'
                      for l in CONTENT_LANGS]
        email_html = (f'<a href="mailto:{esc(email)}">{esc(email)}</a>' if email else "—")
        updated = (f"{PRIVACY_UPDATED.day}/{PRIVACY_UPDATED.month}/{PRIVACY_UPDATED.year}" if content_lang == "ar"
                   else PRIVACY_UPDATED.strftime("%B %-d, %Y"))
        inner = fill(read(f"content/{page}.{content_lang}.html"),
                     {"email_html": email_html, "site": esc(site), "updated": updated,
                      "url_contact": page_path(lang, "contact")})
        dir_attr = "rtl" if content_lang == "ar" else "ltr"
        body = (f'  <main class="card doc" lang="{content_lang}" dir="{dir_attr}">\n{inner}  </main>\n')
        ctx["scripts"] = ""

    ctx.update(title=esc(title), description=esc(desc), canonical=canonical,
               alternates="\n".join(alternates), main=body)
    return HTMLResponse(fill(read("templates/base.html"), ctx))


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    return f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {site_url(request)}/sitemap.xml\n"


@app.get("/sitemap.xml")
def sitemap(request: Request):
    site = site_url(request)
    urls = [home_path(l) for l in UI_LANGS] + [page_path(l, p) for p in PAGES for l in CONTENT_LANGS]
    body = "".join(f"<url><loc>{site}{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'
    return Response(xml, media_type="application/xml")


@app.get("/ads.txt", response_class=PlainTextResponse)
def ads_txt():
    client = os.environ.get("ADSENSE_CLIENT", "").strip()
    if not client:
        raise HTTPException(404)
    return f"google.com, {client.removeprefix('ca-')}, DIRECT, f08c47fec0942fa0\n"


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def home_ar(request: Request):
    return render(request, "ar", None)


@app.get("/ar/")
@app.get("/ar")
def ar_redirect():
    return RedirectResponse("/", status_code=301)


@app.get("/{name}")
def top_level(request: Request, name: str):
    if name in PAGES:  # صفحات العربية: /about /privacy /contact
        return render(request, "ar", name)
    if name in UI_LANGS:  # /en → /en/
        return RedirectResponse(f"/{name}/", status_code=301)
    raise HTTPException(404)


@app.get("/{lang}/", response_class=HTMLResponse)
def home(request: Request, lang: str):
    if lang not in UI_LANGS:
        raise HTTPException(404)
    return render(request, lang, None)


@app.get("/{lang}/{page}", response_class=HTMLResponse)
def page_lang(request: Request, lang: str, page: str):
    if lang not in UI_LANGS or page not in PAGES:
        raise HTTPException(404)
    if lang == "ar":
        return RedirectResponse(f"/{page}", status_code=301)
    return render(request, lang, page)
