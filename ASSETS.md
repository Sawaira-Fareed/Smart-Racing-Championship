=== START ===
# Smart Racing Championship — Assets Plan

Downloaded: Kenney Racing Pack (CC0) — 111 sprites, 4 tilesheets, 1 tilemap
License: CC0 public domain — free commercial use, no attribution required, credit appreciated
Current status: Not wired in. Game runs on pygame.draw primitives.

---

## What's in the pack (what matters for us)

| Asset type | Count | Use in our project |
|------------|-------|-------------------|
| Car sprites (top-down) | 5 colours x 5 variants = 25 | Human + 3 AI cars |
| Small car sprites | 25 | Optional: minimap dots |
| Asphalt/road tiles | Multiple (see Tiles/ folder) | Track roads (optional — replaces pygame.draw.line) |
| Barriers, trees, tribunes | Several | Decoration (optional) |

Key files after unzip:

kenney_racing-pack/
  Sprites/
    Cars/          # car_blue_1.png, car_red_1.png, etc.
    Tiles/         # asphalt.png, road pieces
  Tilesheets/      # combined sheets (skip these — use individual PNGs)
  License.txt      # CC0 — keep this

---

## Enhancement plan (priority order)

### 1. Replace car circles with sprites (30 min) — highest impact

Current: pygame.draw.circle in src/utils/drawing.py::draw_racer

Target: Load car_blue_1.png for human, car_red_1.png / car_orange_1.png / car_purple_1.png for AI. Rotate based on direction of travel.

How:
1. Copy 4 car PNGs to assets/sprites/cars/:
   - human.png (blue)
   - ai1.png (red)
   - ai2.png (yellow/orange)
   - ai3.png (green or black)
2. In drawing.py, add a module-level cache:
   _CAR_SPRITES = {}
   def _load_car_sprite(path):
       if path not in _CAR_SPRITES:
           img = pygame.image.load(path).convert_alpha()
           _CAR_SPRITES[path] = pygame.transform.scale(img, (32, 32))
       return _CAR_SPRITES[path]
3. In draw_racer, replace pygame.draw.circle with surface.blit(sprite, rect).
4. Rotation (optional polish): calculate angle from racer.current_edge_id -> edge direction, then pygame.transform.rotate(sprite, angle).
5. Update constants.py::RACER_COLORS -> RACER_SPRITE_PATHS dict.

Reference for rotation: Pygame sprites rotate around center — use rotated.get_rect(center=...).

---

### 2. Add nitro/fuel icons to HUD (15 min) — cheap polish

Current: Text-only HUD (FUEL: 85.3).

Target: Small icon left of each number.

How:
1. Find/create 2 small icons (16x16): fuel.png, nitro.png. Kenney pack may have these; if not, draw with pygame.draw.circle in a separate surface.
2. In drawing.py::draw_hud, before each text line, surface.blit(icon, (x, y)) and shift text right by 20px.

---

### 3. Replace road lines with asphalt tiles (1–2 hours) — medium effort, optional

Current: pygame.draw.line for every edge.

Target: Tiled road texture along each edge.

Why skip unless time: Our roads are arbitrary-angle graph edges, not grid-aligned. Kenney tiles are designed for grid/tilemap tracks. Rotating a tile to match an arbitrary edge angle produces visible seams at every vertex. The pygame.draw.line version is actually cleaner for our graph-based game.

Decision: Skip tile-based roads. Keep pygame.draw.line. The spec says "graphics are not the focus" — the current look is fine.

---

### 4. Optional: Kenney sound effects (30 min)

Kenney packs often include .ogg sounds (engine, collision). Check Audio/ folder after unzip.

How: pygame.mixer.Sound("engine.ogg") loaded once, .play() on nitro fire.

Decision: Only if the pack actually has racing sounds. Otherwise skip — no sound is better than wrong sound.

---

## Code changes required (summary)

| File | Change | Effort |
|------|--------|--------|
| assets/sprites/cars/ | Copy 4 PNGs from Kenney pack | 2 min |
| src/utils/drawing.py | Add sprite cache, replace draw_circle in draw_racer | 20 min |
| src/utils/constants.py | Replace RACER_COLORS with RACER_SPRITES dict | 5 min |
| src/ui/racing_screen.py | No change (calls draw_racer) | 0 |
| ASSETS.md | This file | done |

---

## Fallback if sprite loading crashes

If pygame.image.load fails (missing file, wrong path), draw_racer should fall back to circle drawing:

try:
    sprite = _load_car_sprite(path)
    surface.blit(sprite, rect)
except (pygame.error, FileNotFoundError):
    pygame.draw.circle(surface, fallback_color, (x, y), radius)

This guarantees the game never breaks if assets are missing — critical for submission ZIP portability.

---

## What NOT to do

- Don't replace the graph drawing with a tilemap. Our circuits are arbitrary graphs, not grids.
- Don't spend more than 1 hour on graphics. The spec explicitly says "This is an algorithms project, not primarily a graphics project."
- Don't commit the full Kenney zip to the repo. Copy only the 4–6 files you actually use into assets/sprites/.

---

## Verification

After wiring sprites:

python run.py
# -> cars should be sprites, not circles
# -> game must still run if assets/sprites/ is temporarily renamed (fallback)

---

## License note for report

"Car sprites are from the Kenney Racing Pack, released under CC0 1.0 (public domain). No attribution is required; we credit Kenney here as good practice. The pack is not modified beyond scaling to 32x32."
=== END ===