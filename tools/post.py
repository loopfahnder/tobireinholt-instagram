"""Veröffentlicht den nächsten Post aus posts/ auf Instagram (@tobireinholt).
Benötigt Umgebungsvariablen IG_TOKEN und IG_USER_ID. Schreibt die Post-ID nach state/published.txt.
Aufruf: python3 tools/post.py [--dry-run]
"""
import json, os, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "loopfahnder/tobireinholt-instagram")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
API = "https://graph.facebook.com/v21.0"
FOOTER = ("\n\n—\nMeine Erfahrungen ersetzen keine ärztliche oder psychotherapeutische Behandlung. "
          "In akuten Krisen: Telefonseelsorge 0800 111 0 111 (kostenlos, rund um die Uhr).")

def call(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Meta-API-Fehler {e.code} bei {path}: {e.read().decode()[:500]}")

def wait_ready(cid):
    for _ in range(30):
        st = call("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            sys.exit(f"Container {cid} fehlgeschlagen: {st}")
        time.sleep(5)
    sys.exit(f"Container {cid} nicht rechtzeitig fertig")

def upload_reel(ig, video, caption):
    """Reel per Resumable Upload direkt an Meta senden; Titelbild über öffentliche URL."""
    extra = {}
    if (video.parent / "cover.jpg").exists():
        extra["cover_url"] = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/reels/{video.parent.name}/cover.jpg"
    c = call("POST", f"{ig}/media", media_type="REELS", upload_type="resumable", caption=caption, share_to_feed="true", **extra)
    data = video.read_bytes()
    req = urllib.request.Request(c["uri"], data=data, method="POST", headers={
        "Authorization": f"OAuth {os.environ['IG_TOKEN']}", "offset": "0", "file_size": str(len(data))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            print("Upload:", r.read().decode()[:200])
    except urllib.error.HTTPError as e:
        sys.exit(f"Upload-Fehler {e.code}: {e.read().decode()[:500]}")
    return c["id"]

def main_reel(dry):
    done = set((ROOT / "state" / "published_reels.txt").read_text().split())
    queue = sorted(p for p in (ROOT / "reels").iterdir() if p.is_dir() and p.name not in done and (p / "reel.mp4").exists())
    if not queue:
        print("Keine Reels in der Warteschlange."); return
    r = queue[0]
    caption = (r / "caption.txt").read_text(encoding="utf-8").strip() + FOOTER
    print(f"Nächstes Reel: {r.name}, noch {len(queue)-1} in der Warteschlange")
    if dry:
        print(caption); return
    ig = os.environ["IG_USER_ID"]
    cid = upload_reel(ig, r / "reel.mp4", caption)
    for _ in range(60):
        st = call("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED": break
        if st in ("ERROR", "EXPIRED"): sys.exit(f"Reel-Verarbeitung fehlgeschlagen: {st}")
        time.sleep(10)
    else:
        sys.exit("Reel nicht rechtzeitig verarbeitet")
    mid = call("POST", f"{ig}/media_publish", creation_id=cid)["id"]
    with open(ROOT / "state" / "published_reels.txt", "a") as f:
        f.write(r.name + "\n")
    print(f"Veröffentlicht: {r.name} → Media-ID {mid}")

def main():
    dry = "--dry-run" in sys.argv
    if "--reel" in sys.argv:
        return main_reel(dry)
    done = set((ROOT / "state" / "published.txt").read_text().split())
    queue = sorted(p for p in (ROOT / "posts").iterdir() if p.is_dir() and p.name not in done)
    if not queue:
        print("Warteschlange leer – nichts zu posten.")
        return
    post = queue[0]
    imgs = sorted(post.glob("*.jpg"))
    caption = (post / "caption.txt").read_text(encoding="utf-8").strip() + FOOTER
    urls = [f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/posts/{post.name}/{i.name}" for i in imgs]
    print(f"Nächster Post: {post.name} ({len(urls)} Bilder), noch {len(queue)-1} in der Warteschlange")
    if dry:
        print("\n".join(urls)); print(caption); return
    ig = os.environ["IG_USER_ID"]
    if len(urls) == 1:
        cid = call("POST", f"{ig}/media", image_url=urls[0], caption=caption)["id"]
    else:
        kids = [call("POST", f"{ig}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for k in kids:
            wait_ready(k)
        cid = call("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    wait_ready(cid)
    mid = call("POST", f"{ig}/media_publish", creation_id=cid)["id"]
    with open(ROOT / "state" / "published.txt", "a") as f:
        f.write(post.name + "\n")
    print(f"Veröffentlicht: {post.name} → Media-ID {mid}")
    if len(queue) - 1 <= 3:
        print(f"::warning::Nur noch {len(queue)-1} Posts in der Warteschlange – bitte nachfüllen.")

if __name__ == "__main__":
    main()
