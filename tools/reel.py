"""Rendert ein animiertes Reel (1080x1920, 30 fps) im Tobias-Reinholt-Stil aus einer JSON-Szenenliste.
Aufruf: python3 reel.py beispiel.json out.mp4
Szenentypen: hook (türkis, Wörter poppen), aussage (Papier, Zeilen erscheinen), liste (Punkte nacheinander,
optional Countdown-Ring), outro (Buchcover + CTA). Text in *Sternchen* = Akzentfarbe.
"""
import json, re, sys, base64, html, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FONTS = str(ROOT / "fonts")
COVER = ROOT / "assets" / "cover.png"
MUSIK = ROOT / "assets" / "musik.mp3"
FPS, W, H = 30, 1080, 1920

def ff(name, path):
    return f"@font-face{{font-family:'{name}';src:url(data:font/ttf;base64,{base64.b64encode(Path(path).read_bytes()).decode()});}}"

def words(text, at, step, cls="w"):
    out, t = [], at
    for tok in re.findall(r"\*[^*]+\*|\S+", text):
        acc = tok.startswith("*")
        for w in (tok.strip("*").split() if acc else [tok]):
            out.append(f'<span class="{cls}{" acc" if acc else ""}" data-at="{t:.2f}">{html.escape(w)}</span> ')
            t += step
    return "".join(out), t

def scene_html(sc, i):
    typ, d = sc["typ"], sc["dauer"]
    if typ == "hook":
        k = f'<div class="kick w" data-at="0.05">{html.escape(sc.get("kicker",""))}</div>' if sc.get("kicker") else ""
        h, t = words(sc["headline"], 0.25, 0.16)
        if sc.get("bild"):
            img = ROOT / "assets" / sc["bild"]
            b64 = base64.b64encode(img.read_bytes()).decode()
            hh = sc.get("bild_hoehe", 1920); grund = sc.get("grund", "#0c1116"); akz = sc.get("akzent", "#ffc46b")
            pos = sc.get("bild_x", "center")
            k = (f'<div class="fkick w" data-at="0.05" style="color:{akz}"><i style="background:{akz}"></i>{html.escape(sc["kicker"])}</div>'
                 if sc.get("kicker") else "")
            return (f'<section class="sc teal foto" data-start="{i}" data-d="{d}" style="background:{grund};--akz:{akz}">'
                    f'<div class="fbg kb" style="height:{hh}px;background-image:url(data:image/jpeg;base64,{b64});background-position:{pos} 0"></div>'
                    f'<div class="ffade" style="background:linear-gradient(180deg,rgba(0,0,0,.45) 0,rgba(0,0,0,0) 300px,rgba(0,0,0,0) 760px,{grund}cc 1120px,{grund} 1330px)"></div>'
                    f'<div class="fgrain"></div><div class="ftxt">{k}<h1 class="fh">{h}</h1></div></section>')
        return f'<section class="sc teal" data-start="{i}" data-d="{d}"><div class="box">{k}<h1>{h}</h1></div></section>'
    if typ == "aussage":
        lines, t = [], 0.2
        for ln in sc["zeilen"]:
            h, _ = words(ln, t, 0.0)
            big = ' class="big"' if ln.startswith("*") else ""
            lines.append(f'<div{big}>{h}</div>'); t += 0.75
        return f'<section class="sc paper" data-start="{i}" data-d="{d}"><div class="box">{"".join(lines)}</div></section>'
    if typ == "liste":
        items, t = [], 0.9
        for p in sc["punkte"]:
            h, _ = words(p, t, 0.0)
            items.append(f'<li class="w" data-at="{t:.2f}">{h}</li>'); t += 0.85
        ring = ""
        if sc.get("ring"):
            ring = (f'<div class="ring" data-ring="{sc["ring"]}"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="88" class="bg"/>'
                    f'<circle cx="100" cy="100" r="88" class="fg"/></svg><span class="num">{sc["ring"]}</span><small>Sekunden</small></div>')
        h, _ = words(sc["headline"], 0.15, 0.1)
        return f'<section class="sc paper" data-start="{i}" data-d="{d}"><div class="box">{ring}<h2>{h}</h2><ul>{"".join(items)}</ul></div></section>'
    if typ == "outro":
        cov = base64.b64encode(COVER.read_bytes()).decode()
        h, t = words(sc["headline"], 0.2, 0.12)
        return (f'<section class="sc paper" data-start="{i}" data-d="{d}"><div class="box out">'
                f'<h2>{h}</h2><img class="book w" data-at="{t+0.1:.2f}" src="data:image/png;base64,{cov}">'
                f'<div class="cta w" data-at="{t+0.7:.2f}">{html.escape(sc["cta"])}</div>'
                f'<div class="handle w" data-at="{t+1.0:.2f}">@tobireinholt</div></div></section>')
    raise ValueError(typ)

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;background:#f3f2ef;font-family:'Inter',sans-serif}
.sc{position:absolute;inset:0;display:none}
.paper{background:#f3f2ef}
.paper::after{content:'';position:absolute;inset:0;opacity:.5;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.012' numOctaves='4' seed='7'/><feColorMatrix values='0 0 0 0 .55  0 0 0 0 .55  0 0 0 0 .55  0 0 0 .3 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");background-size:900px}
.teal{background:linear-gradient(165deg,#3a9a9d,#226a6e)}
.box{position:absolute;z-index:2;left:96px;right:150px;top:300px;bottom:420px;display:flex;flex-direction:column;justify-content:center}
h1,h2,.big{font-family:'Anton';font-weight:400;text-transform:uppercase;line-height:1.1;letter-spacing:.5px}
h1{font-size:158px;color:#fff} .teal .acc{color:#ffd9bf}
.box > div.kick{margin:0 0 40px 0;line-height:1.2;font-size:34px;font-weight:800;letter-spacing:7px;color:#f2c6a8;text-transform:uppercase;margin-bottom:40px}
.paper .acc{color:#2f8f93}
.box > div{font-size:60px;line-height:1.25;color:#141414;margin:14px 0;font-weight:500}
.box > div.big{font-size:150px;margin-top:40px;color:#141414}
h2{font-size:110px;color:#141414;margin-bottom:46px}
ul{list-style:none}
li{font-size:58px;font-weight:600;margin:26px 0;padding-left:56px;position:relative;color:#141414}
li::before{content:'';position:absolute;left:0;top:.42em;width:24px;height:24px;border-radius:50%;background:#2f8f93}
li .acc{font-weight:800}
.w{display:inline-block;will-change:transform}
li.w{display:block}
.ring{position:relative;width:300px;height:300px;margin-bottom:56px}
.ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.ring circle{fill:none;stroke-width:14}
.ring .bg{stroke:#d9e7e7}.ring .fg{stroke:#2f8f93;stroke-linecap:round;stroke-dasharray:553;stroke-dashoffset:0}
.ring .num{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-family:'Anton';font-size:120px;color:#141414;padding-bottom:30px}
.ring small{position:absolute;left:0;right:0;bottom:78px;text-align:center;font-size:26px;letter-spacing:3px;text-transform:uppercase;color:#6b6b6b}
.out{align-items:flex-start}
.out h2{font-size:92px;margin-bottom:30px}
.book{width:330px;border-radius:4px 10px 10px 4px;box-shadow:22px 30px 50px rgba(0,0,0,.3);margin:10px 0 48px}
.box > div.cta{margin:0;background:#2f8f93;color:#fff;border-radius:70px;padding:24px 40px;font-size:33px;font-weight:700;white-space:nowrap}
.box > div.handle{font-size:40px;font-weight:600;color:#141414;margin-top:30px}
.brand{position:absolute;z-index:5;left:96px;top:150px;display:flex;align-items:center;gap:20px}
.badge{width:84px;height:84px;border-radius:50%;background:#2f8f93;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:'Cardo';line-height:.85;font-size:22px}
.badge small{font-size:10px}
.brand span{font-size:34px;font-weight:600}
.foto .fbg{position:absolute;left:0;top:0;width:1080px;background-size:cover;background-repeat:no-repeat;transform-origin:50% 40%}
.foto .ffade{position:absolute;inset:0}
.foto .fgrain{position:absolute;inset:0;opacity:.10;mix-blend-mode:overlay;background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence baseFrequency='.9' numOctaves='2'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.ftxt{position:absolute;z-index:2;left:96px;right:150px;bottom:430px}
.fkick{display:flex;align-items:center;gap:22px;font-size:30px;font-weight:800;letter-spacing:8px;text-transform:uppercase;margin-bottom:30px}
.fkick i{display:block;width:64px;height:4px}
h1.fh{font-size:126px;line-height:1.08;text-shadow:0 4px 30px rgba(0,0,0,.35)}
.foto .acc{color:var(--akz)}
.prog{position:absolute;z-index:5;left:96px;right:150px;bottom:360px;height:6px;background:rgba(0,0,0,.08);border-radius:3px}
.prog i{display:block;height:100%;background:#2f8f93;border-radius:3px}
"""

JS = """
const S=[...document.querySelectorAll('.sc')];
let acc=0; S.forEach(s=>{s.start=acc; s.d=parseFloat(s.dataset.d); acc+=s.d;});
const TOTAL=acc;
const cl=x=>Math.max(0,Math.min(1,x));
const eo=x=>1-Math.pow(1-x,3);
const back=x=>{const c=1.70158,c3=c+1;return 1+c3*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
window.R=function(t){
  S.forEach((s,i)=>{
    const lt=t-s.start, on=lt>=0&&lt<s.d;
    s.style.display=on?'block':'none'; if(!on) return;
    const outp=i==S.length-1?0:cl((lt-(s.d-0.3))/0.3), inp=i==0?1:cl(lt/0.3);
    s.style.transform=`translateY(${(1-eo(inp))*120 - eo(outp)*120}px)`;
    s.style.opacity=Math.min(eo(inp),1-eo(outp));
    const kb=s.querySelector('.kb'); if(kb) kb.style.transform=`scale(${1+0.07*cl(lt/s.d)})`;
    s.querySelectorAll('[data-at]').forEach(e=>{
      const p=cl((lt-parseFloat(e.dataset.at))/0.38);
      e.style.opacity=eo(p);
      e.style.transform=`translateY(${(1-eo(p))*50}px) scale(${0.85+0.15*back(p)})`;
    });
    const r=s.querySelector('.ring'); if(r){const p0=cl((lt-0.05)/0.38); r.style.opacity=eo(p0); r.style.transform=`scale(${0.85+0.15*back(p0)})`;}
    if(r){const n=parseFloat(r.dataset.ring), p=cl((lt-0.3)/(s.d-0.8));
      r.querySelector('.fg').style.strokeDashoffset=553*(1-p);
      r.querySelector('.num').textContent=n;}
  });
  const pb=document.querySelector('.prog i'); if(pb) pb.style.width=(100*t/TOTAL)+'%';
  const br=document.querySelector('.brand'); const cur=S.find(s=>t>=s.start&&t<s.start+s.d);
  if(br&&cur){br.style.color=cur.classList.contains('teal')?'#fff':'#141414';
    br.querySelector('.badge').style.background=cur.classList.contains('teal')?'#fff':'#2f8f93';
    br.querySelector('.badge').style.color=cur.classList.contains('teal')?'#226a6e':'#fff';}
  return TOTAL;
};
"""

def build(spec):
    scenes = "".join(scene_html(sc, i) for i, sc in enumerate(spec["szenen"]))
    fonts = ff("Anton", f"{FONTS}/Anton-Regular.ttf") + ff("Cardo", f"{FONTS}/Cardo-Regular.ttf")
    brand = '<div class="brand"><div class="badge">Stärker<small>als die</small>Angst</div><span>@tobireinholt</span></div>'
    return f"<html><head><meta charset='utf-8'><style>{fonts}{CSS}</style></head><body>{brand}{scenes}<div class='prog'><i></i></div><script>{JS}</script></body></html>"

def render_one(spec, out):
    total = sum(s["dauer"] for s in spec["szenen"])
    n = int(total * FPS)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(build(spec)); pg.wait_for_timeout(300)
        pg.evaluate("""document.querySelectorAll('h1.fh').forEach(h=>{const s=h.closest('.sc');const d=s.style.display;s.style.display='block';
          let f=126; while(h.offsetHeight>3*f*1.1 && f>84){f-=4;h.style.fontSize=f+'px';} s.style.display=d;})""")
        for f in range(n):
            pg.evaluate(f"R({f/FPS})")
            pg.screenshot(path=f"{tmp}/{f:05d}.jpg", type="jpeg", quality=90)
        tc = spec["szenen"][0]["dauer"] - 0.35
        pg.evaluate(f"R({tc})")
        pg.evaluate("document.querySelector('.prog').style.display='none'")
        pg.screenshot(path=str(Path(out).with_name("cover.jpg")), type="jpeg", quality=92)
        b.close()
        audio = str(MUSIK) if MUSIK.exists() else None
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg"]
        if audio:
            cmd += ["-i", audio, "-t", f"{total:.2f}", "-af", f"afade=t=in:d=0.4,afade=t=out:st={max(0,total-1.5):.2f}:d=1.5,loudnorm=I=-16:TP=-1.5", "-c:a", "aac", "-b:a", "192k"]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:a", "aac"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
        subprocess.run(cmd, check=True)
    print(f"ok {out} {total:.1f}s {n} frames")

def main():
    data = json.loads((ROOT / "content" / "reels.json").read_text(encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for r in data["reels"]:
        if only and r["id"] != only:
            continue
        d = ROOT / "reels" / r["id"]; d.mkdir(parents=True, exist_ok=True)
        render_one(r, str(d / "reel.mp4"))
        (d / "caption.txt").write_text(r["caption"], encoding="utf-8")

if __name__ == "__main__":
    main()
