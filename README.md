# Sticker Vault

A Matter.js physics toy: tap a sticker and it multiplies into copies that tumble
and bounce — like the cursed vault. Tap the copies to multiply them too.

## Use your own image

1. Put your image in **`public/`** as `public/robot-source.png`
   (a transparent PNG is best; a white background also works).
2. Cut the head + add the white sticker stroke:

   ```bash
   python3 make_sticker.py public/robot-source.png --stroke 28
   ```

   This writes `public/head.png`, which the page uses automatically.

   Options:
   - `--box L T R B` — exact crop rectangle in px (overrides auto head-crop)
   - `--stroke 28` — outline thickness
   - `--color 181,156,240` — stroke color as R,G,B (default white)

## Run it

```bash
python3 -m http.server 5173
```

Then open http://127.0.0.1:5173 . Without `public/head.png` the stickers
fall back to colored circles, so the physics works even before you add art.

## Tunables (top of index.html)

- `SPAWN_PER_CLICK` — copies per tap (default 5)
- `BASE_SIZE` / `MIN_SIZE` — first sticker width, smallest child
- `MAX_BODIES` — safety cap so it stays playable
