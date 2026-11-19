# Xiangqi: Đối Đầu Cuộc Sống

Full-rules Xiangqi (Chinese chess) against a 200-opponent boss-rush gauntlet,
each one a satirical caricature of an everyday hassle of modern Vietnamese
bureaucracy/online life (traffic police, red-tape officials, online censors,
land-grabbing landlords, propaganda bots, ...), escalating in difficulty.

## Run it

Prebuilt standalone binary (no Python needed):

```
./dist/xiangqi-boss-rush
```

From source:

```
pip install -r requirements.txt
python3 main.py
```

Controls: click a piece, click a highlighted dot to move it. `SPACE` to
advance menus/intro cards/results. `ESC` to quit.

## Add your own opponents from Facebook

Live Facebook API/scraping access to a personal newsfeed isn't available
(Meta doesn't grant that to third-party apps, and scraping violates their
ToS / risks your account), so this uses Facebook's own official data export
instead:

1. Facebook → Settings → "Your Facebook Information" → "Download Your
   Information" → format **JSON** → select at least **Posts** → request the
   download.
2. Unzip it somewhere.
3. `python3 fb_import/parse_export.py /path/to/unzipped/export`

This turns your own posts into boss entries (deduplicated, keyword-classified
into an archetype + caricature), saved to
`~/.xiangqi-boss-rush/opponents_fb.json`. Re-run it after every fresh export
to add new ones — nothing is deleted, only appended.

## Rebuild the executable

```
./build.sh
```

Produces `dist/xiangqi-boss-rush` via PyInstaller.

## Project layout

- `xiangqi.py` — board rules, legal move generation, check/mate detection, minimax AI
- `opponents.py` — boss roster: curated archetypes + procedural filler + Facebook imports, tier/difficulty scaling
- `caricature.py` — procedurally-drawn cartoon portraits per opponent archetype
- `data/opponents_base.json` — hand-written curated bosses
- `fb_import/parse_export.py` — Facebook export → opponent generator
- `main.py` — pygame UI and game/campaign state machine
