"""Rendert Instagram-Karussells im Tobias-Reinholt-Stil (1080x1350) aus posts.json.
Aufruf: python3 render.py [post_id]   -> PNGs in out/<post_id>/
Eigenes Buchcover: assets/cover.png ablegen (Hochformat), sonst wird ein CSS-Cover gezeichnet.
"""
import json, re, sys, base64, html
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).resolve().parent.name == "tools" else Path(__file__).parent
ASSETS, OUT = ROOT / "assets", ROOT / "posts"
FONTS = str(ROOT / "fonts")
TEAL, INK = "#2f8f93", "#141414"
HANDLE, NAME = "@tobireinholt", "Tobias Reinholt"

def font_face(name, path):
    p = Path(path)
    if not p.exists():
        return ""
    b = base64.b64encode(p.read_bytes()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/ttf;base64,{b});}}"

def img_uri(name):
    p = ASSETS / name
    if not p.exists():
        return None
    mime = "png" if p.suffix.lower() == ".png" else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(p.read_bytes()).decode()

def hl(text):
    t = html.escape(text)
    return re.sub(r"\*(.+?)\*", r'<span class="hl">\1</span>', t)

CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;overflow:hidden;font-family:'Inter',sans-serif;color:{INK}}}
.slide{{position:relative;width:1080px;height:1350px;overflow:hidden;background:#f3f2ef}}
.paper::before{{content:'';position:absolute;inset:0;opacity:.55;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.012' numOctaves='4' seed='7'/><feColorMatrix values='0 0 0 0 .55  0 0 0 0 .55  0 0 0 0 .55  0 0 0 .35 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
  background-size:900px}}
.paper::after{{content:'';position:absolute;inset:0;opacity:.35;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='g'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/><feColorMatrix values='0 0 0 0 .4  0 0 0 0 .4  0 0 0 0 .4  0 0 0 .18 0'/></filter><rect width='100%' height='100%' filter='url(%23g)'/></svg>")}}
.inner{{position:relative;z-index:2;height:100%;padding:100px 92px 120px;display:flex;flex-direction:column}}
.body{{flex:1;display:flex;flex-direction:column;justify-content:center;padding-bottom:40px}}
.plain .txt{{font-size:44px}} .plain li{{font-size:41px;margin:16px 0}} .plain .closing{{font-size:44px;margin-top:36px}}
.head{{display:flex;align-items:center;gap:22px}}
.badge{{width:96px;height:96px;border-radius:50%;background:{TEAL};color:#fff;display:flex;flex-direction:column;
  align-items:center;justify-content:center;font-family:'Cardo',serif;line-height:.85;font-size:25px;letter-spacing:-.5px}}
.badge small{{font-size:11px;margin:1px 0}}
.who b{{display:block;font-size:30px;font-weight:800;letter-spacing:-.3px}}
.who span{{font-size:40px;font-weight:500;letter-spacing:-.5px}}
.rule{{width:230px;height:8px;background:{TEAL};margin:34px 0 56px}}
h1{{font-family:'Anton',sans-serif;font-weight:400;text-transform:uppercase;line-height:1.02;letter-spacing:.5px}}
.hl{{color:{TEAL}}}
p .hl, li .hl{{font-weight:800}}
.txt{{font-size:39px;line-height:1.32;margin-top:40px}}
ul{{list-style:none;margin-top:38px}}
li{{font-size:38px;line-height:1.28;margin:16px 0;padding-left:40px;position:relative}}
li::before{{content:'';position:absolute;left:4px;top:.5em;width:14px;height:14px;border-radius:50%;background:{TEAL}}}
.closing{{font-size:40px;line-height:1.3;margin-top:34px;font-weight:500}}
.foot{{position:absolute;z-index:3;right:92px;bottom:54px;font-size:24px;color:#6b6b6b;letter-spacing:1px}}
.swipe{{position:absolute;z-index:3;left:92px;bottom:50px;font-size:24px;color:{TEAL};font-weight:700;letter-spacing:2px}}
/* Titel */
.teal{{background:linear-gradient(165deg,#3a9a9d 0%,#256f73 100%);color:#fff}}
.teal .inner{{justify-content:center;padding:100px 92px 150px}}
.teal .kicker{{font-size:30px;font-weight:800;letter-spacing:6px;text-transform:uppercase;color:#f2c6a8;margin-bottom:34px}}
.teal h1{{color:#fff}} .teal .hl{{color:#ffd9bf}}
.teal .txt{{color:#e8f4f4;font-size:42px}}
.teal .tlogo{{position:absolute;top:92px;left:92px;z-index:3;display:flex;align-items:center;gap:22px}}
.teal .tlogo .badge{{background:#fff;color:#256f73}}
.teal .tlogo span{{font-size:36px;font-weight:600}}
.teal .swipe{{color:#fff}} .teal .foot{{color:#cfe6e6}}
/* Foto */
.photo{{background:#111 center/cover no-repeat}}
.photo .shade{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 30%,rgba(0,0,0,.55) 55%,rgba(0,0,0,.92) 100%)}}
.photo .inner{{display:flex;flex-direction:column;justify-content:flex-end;padding-bottom:130px;color:#fff}}
.photo h1{{color:#fff;font-size:104px}}
.photo .hl{{color:#6fd0cf}}
.photo .txt{{color:#e9e9e9;font-size:36px;margin-top:30px}}
.photo .txt b{{color:#fff}}
.photo .line{{height:3px;background:rgba(255,255,255,.7);width:100%;margin-bottom:46px}}
.photo .logo{{position:absolute;top:70px;left:92px;z-index:3}}
.cta{{display:inline-flex;align-items:center;gap:16px;margin-top:44px;background:{TEAL};color:#fff;border-radius:60px;
  padding:22px 40px;font-size:32px;font-weight:700;align-self:flex-start}}
/* Buch */
.row{{display:flex;align-items:center;gap:56px;margin-top:44px}}
.left .row{{flex-direction:row-reverse}}
.col{{flex:1;min-width:0}}
.col .txt{{margin-top:0}}
.book{{flex:0 0 360px;width:360px;height:578px;border-radius:4px 10px 10px 4px;position:relative;
  box-shadow:18px 26px 44px rgba(0,0,0,.28),3px 4px 10px rgba(0,0,0,.18);overflow:hidden;transform:rotate(-3deg)}}
.book::after{{content:'';position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.28) 0,rgba(255,255,255,.12) 2%,rgba(0,0,0,0) 5%)}}
.book img{{width:100%;height:100%;object-fit:cover;display:block}}
.cssbook{{background:linear-gradient(160deg,#3a9a9d,#1f6f73)}}
"""

def header():
    return f"""<div class="head"><div class="badge">Stärker<small>als die</small>Angst</div>
      <div class="who"><b>{NAME}</b><span>{HANDLE}</span></div></div><div class="rule"></div>"""

def book():
    c = img_uri("cover.png") or img_uri("cover.jpg")
    if c:
        return f'<div class="book"><img src="{c}"></div>'
    return ('<div class="book cssbook"><div class="t1">Stärker</div><div class="t2">als die</div>'
            '<div class="t1">Angst</div><div class="t3">9 Schritte gegen Panikattacken</div>'
            '<div class="t4">TOBIAS REINHOLT</div></div>')

def size_for(h, base):
    n = len(h)
    return base if n < 32 else int(base * 0.86) if n < 48 else int(base * 0.74)

def slide_html(s, idx, total):
    foot = f'<div class="foot">{idx}/{total}</div>'
    swipe = '<div class="swipe">WISCHEN →</div>' if idx < total else ""
    if s["typ"] == "titel":
        k = f'<div class="kicker">{html.escape(s["kicker"])}</div>' if s.get("kicker") else ""
        t = f'<p class="txt">{hl(s["text"])}</p>' if s.get("text") else ""
        return f"""<div class="slide paper teal"><div class="tlogo"><div class="badge">Stärker<small>als die</small>Angst</div><span>@tobireinholt</span></div>
          <div class="inner">{k}<h1 style="font-size:{size_for(s['headline'],150)}px">{hl(s['headline'])}</h1>{t}</div>{swipe}{foot}</div>"""
    if s["typ"] == "foto":
        bg = img_uri(s["bild"]) or ""
        cta = f'<div class="cta">{hl(s["cta"])}</div>' if s.get("cta") else ""
        nach = f'<p class="txt"><b>{hl(s["nachsatz"])}</b></p>' if s.get("nachsatz") else ""
        return f"""<div class="slide photo" style="background-image:url('{bg}')"><div class="shade"></div>
          <div class="logo"><div class="badge">Stärker<small>als die</small>Angst</div></div>
          <div class="inner"><div class="line"></div><h1 style="font-size:{size_for(s['headline'],112)}px">{hl(s['headline'])}</h1>
          <p class="txt">{hl(s.get('text',''))}</p>{nach}{cta}</div>{swipe}{foot}</div>"""
    layout = {"buch_rechts": "right", "buch_links": "left"}.get(s["typ"], "")
    cls = layout or "plain"
    pts = "".join(f"<li>{hl(p)}</li>" for p in s.get("punkte", []))
    hs = size_for(s["headline"], 140 if not layout else 112)
    body = f"""<h1 style="font-size:{hs}px">{hl(s['headline'])}</h1>
      {f'<p class="txt">{hl(s["text"])}</p>' if s.get('text') else ''}
      {f'<ul>{pts}</ul>' if pts else ''}
      {f'<p class="closing">{hl(s["abschluss"])}</p>' if s.get('abschluss') else ''}"""
    if layout:
        col = (f'<p class="txt">{hl(s["text"])}</p>' if s.get('text') else '') + \
              (f'<ul>{pts}</ul>' if pts else '') + \
              (f'<p class="closing">{hl(s["abschluss"])}</p>' if s.get('abschluss') else '')
        body = f'<h1 style="font-size:{hs}px">{hl(s["headline"])}</h1><div class="row"><div class="col">{col}</div>{book()}</div>'
    return f"""<div class="slide paper {cls}">
      <div class="inner">{header()}<div class="body">{body}</div></div>{swipe}{foot}</div>"""

def page(inner):
    fonts = (font_face("Anton", f"{FONTS}/Anton-Regular.ttf")
             + font_face("Cardo", f"{FONTS}/Cardo-Regular.ttf"))
    return f"<html><head><meta charset='utf-8'><style>{fonts}{CSS}</style></head><body>{inner}</body></html>"

def main():
    data = json.loads((ROOT / "content" / "posts.json").read_text(encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": 1080, "height": 1350})
        for post in data["posts"]:
            if only and post["id"] != only:
                continue
            d = OUT / post["id"]; d.mkdir(parents=True, exist_ok=True)
            n = len(post["slides"])
            for i, s in enumerate(post["slides"], 1):
                pg.set_content(page(slide_html(s, i, n)), wait_until="load")
                pg.wait_for_timeout(150)
                pg.screenshot(path=str(d / f"{i:02d}.jpg"), type="jpeg", quality=92)
            (d / "caption.txt").write_text(post["caption"], encoding="utf-8")
            print("ok", post["id"], n)
        br.close()

if __name__ == "__main__":
    main()
