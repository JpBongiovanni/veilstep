# VEIL STEP

Antediluvian action-platformer. Milestones 0 and 1: run, variable jump, coyote time, jump buffer, wall cling, and a roll with i-frames. One test floor and one stele. No enemies yet.

The page in this repo is the same movement as the Python sim. Feel numbers live in `src/game/tuning.py`. `src/veilstep/tuning.ts` must match.

## Play in the browser

```bash
npm install
npm run dev
```

A / D move. Space jumps (hold for height). K rolls. F1 shows the hurtbox. R resets.

## Desktop window

Python 3.11+ and pygame-ce.

```bash
pip install -r requirements.txt
python -m src.main
```

`python -m src.main --selfcheck` checks coyote time, the jump buffer, roll i-frames, and wall cling.

## Swap art without code

Edit `assets/manifest.json`, then drop the file next to it.

```json
"sprites": { "player": { "sheet": "sprites/player.png" } }
"audio": { "music.court": { "path": "audio/music/court.ogg" } }
```

A missing sheet or track stays a placeholder.
