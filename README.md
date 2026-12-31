# Platinas

PWA to read game guides and strike items off while playing. Plain HTML/CSS/JS, no build step. Works offline: data lives on the device (IndexedDB) and progress syncs to a small server when there is a connection.

## Structure

Games are folders. Each folder holds guides. Inside a guide, groups open and close (closed by default) and show a done/total counter. Tap the checkbox to strike an item; tap the item text (or the info icon) to read its detail. Open groups and progress are remembered.

The home screen has two tabs: **Guias** (the games with guides) and **Vitrine** (the trophy showcase, from `data/psn.json`). Hold a game to drag it to another position or section; release without dragging for the options. The arrangement syncs with the progress. Tapping a showcase game opens its trophy list (`data/trofeus.json`, built by `tools/build_psn_trofeus.py`): earned trophies are ticked by hand and sync too; games with the platinum start with the base game ticked and expansions open. Some games also have a map, opened only from that game's screen.

## Guide format (text)

- `#`, `##`, `###` start a group, nested by depth
- `- text` is an item you can strike (a bare line works too, `[x] text` starts it done)
- `> text` is detail for the item above it (or for the group, before its first item)

The app has no import or management buttons. To add a guide, put the `.txt` in `guides/` and list it in `guides/index.json`; raise `rev` when an existing guide changes.

## Steam guide converter

`tools/steam_guide_to_text.py <guide.html|URL> <out.txt>` converts the Steam "100% Achievement Guide: The Witcher 3" (by Cynical Guides) into the text format above.

## Gwent card guide

The Gwent cards and players are not in the main guide: `tools/strip_gwent.py` removes the "Cartas de Gwent" groups from the full converted guide, and `tools/build_gwent_guide.py` builds `guides/gwent.txt` (cards by faction, with art) from the full text (kept in the git-ignored `private/witcher3-full.txt`). Card art is loaded at runtime from the Witcher wiki (Fandom) and cached on the device; it is not stored in this repo. Cards link to their entry in the main guide (`> @link guide:n`), so ticking one ticks the other. Item art is set with `> @img <url>`. Every game card is one row with a square per copy (`> @grp` marks the items that are copies of one card). Cards are tracked only here; the Gwent quests and achievements stay in the main guide and are linked to it. Links also carry the main guide item title (`> @lt`), so they survive edits that move items.

## Trophy guide

`tools/build_trophies.py` builds `guides/trofeus.txt` (all 78 achievements plus the PlayStation platinum, missable ones flagged as the guide marks them), each linked to the main guide.

## GTA VI guides

`tools/build_gta6.py` builds five guides in `guides/gta6-*.txt` from the PowerPyx GTA VI guides (personal use; the pages are downloaded on demand and cached in the git-ignored `private/gta6-cache`):

1. Trophies up to the platinum (55; written in Portuguese in `tools/gta6_trophies.py`; no trophy is flagged missable, because PowerPyx says there are none)
2. The 100% checklist (35 requirements, `tools/gta6_checklist.py`)
3. The 80 challenges (goals in Portuguese in `tools/gta6_challenges.py`, tips kept in English)
4. Strangers & Freaks (which strands count for the trophy, missable and time-sensitive quests flagged)
5. Collectibles and activities (about 1,200 locations: stunts, hoops, scans, robberies, races, shooting ranges and so on)

Trophy items that finish a character questline are linked to the matching quest in guide 4, and the story trophy to "Story Completion" in guide 2. Location names and descriptions stay in English, as in the source. The script prints a count check for every list.

## Tainted Grail and Patapon 2

`tools/build_avalon.py` builds `guides/tainted-grail-trofeus.txt` (66 PS5 trophies, missable ones flagged). `guides/patapon2-trofeus.txt` (Patapon 1+2 Replay, 38 trophies) is written by hand.

## Maps

`map.js` (Leaflet, in `vendor/`) shows the maps listed in `MAPAS` in `app.js`. Locations are in `data/mapa-*.json`, images in `mapas/`, pins in `icons/mapa/`. They are built by `tools/build_mapa_*.py`, `tools/tiles_*.py` and `tools/icones_*`. Regions without a usable map are lists to tick.

## Themes

Each game has its own look, picked by the game name (`themeOf` in `app.js`): The Witcher 3 (steel, red, gold), GTA VI (Vice City sunset), Tainted Grail (stone, blood, parchment), Patapon 2 (flat sunset) and a PlayStation-style home screen. The CSS uses shadcn/ui-style tokens (card, badge, progress, radius) in plain CSS; the app has no build step, so shadcn itself (React and Tailwind) is not used.

## Progress safety

Marks are stored with stable keys (item title + occurrence), so a guide update that moves items does not lose them. The app keeps up to 6 automatic copies of the progress on the device (one per 6 hours) and asks the browser for persistent storage. If the device refuses to save a mark, the app says so.

Progress also syncs on its own to a Cloudflare Worker with a D1 database (`servidor/`), about a second after each mark. It is a three-way merge (this device, the server, the last sync), so two devices can mark at the same time. If the server does not answer, the app tries again after 30 seconds, then at growing intervals up to 5 minutes. The server keeps the last 200 versions. Automated tests must block `*.workers.dev`, so they never touch the real progress.

## Bundled guides

Files listed in `guides/index.json` are imported automatically the first time the app opens (a guide deleted on the device is not re-imported). The Witcher 3 text in `guides/` belongs to its author; it is included here by the repo owner's choice.

## Deploy on GitHub Pages

Repo Settings > Pages > Source: "Deploy from a branch". Pick the branch (for example `main`) and folder `/ (root)`. The site goes live at `https://<user>.github.io/platinas/`.

## Deploy on Cloudflare Pages (alternative)

Connect the repo in Cloudflare Pages. Framework preset: none. Build command: empty. Output directory: `/`.

When changing cached files, bump `CACHE` in `sw.js`. The service worker serves the app offline (network first) and caches the Gwent art separately (`platinas-img`).
