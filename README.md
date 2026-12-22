# Instagram-Automatik @tobireinholt

Veröffentlicht Montag, Mittwoch und Freitag ein Karussell aus `posts/` und täglich ein Reel aus `reels/` (Start ca. 15–16:30 Uhr, GitHub verzögert oft um einige Stunden).

- `content/posts.json` – Texte aller Posts (Text in *Sternchen* = türkis)
- `tools/render.py` – macht daraus die Bilder in `posts/<id>/` (1080×1350, JPEG) plus `caption.txt`
- `tools/post.py` – veröffentlicht den ältesten noch nicht veröffentlichten Post
- `state/published.txt` – bereits veröffentlichte Posts
- `.github/workflows/post.yml` – Zeitplan; unter „Actions“ auch manuell startbar

Secrets (Settings → Secrets and variables → Actions): `IG_TOKEN`, `IG_USER_ID`.
Läuft der Meta-Token ab (ca. alle 60 Tage), schlägt der Lauf fehl und GitHub schickt eine Mail.
Dann in Meta for Developers unter „API setup with Unified login“ neuen Token erzeugen und das Secret `IG_TOKEN` ersetzen.
