# Flicker prompt — wall panel and post

Paste everything in the box below to a flicker that has the Prism, Eclipse and Blender tools.

Before the first run, install the fitting script once (see "One-time setup" at the bottom).

```text
Make two connecting pieces for the Tenebris hex board: a wall PANEL and a POST.
Posts stand on hex centres and panels span between them, so the sizes below must come out exact.
Do the panel first, then the post. Show me each picture and each preview as you go.

RULES FOR BOTH PICTURES (make_image)
- One object only, centred, the whole object in frame with space around it.
- Plain mid-grey studio background, soft even light, no hard shadows.
- No ground, no grass, no rubble, no props, no people, no text.
- Seen from the front, slightly above and slightly to one side.
- Realistic, weathered grey castle stone blocks with thin mortar lines and a little moss low down.
  Use exactly the same stone for both pieces.
- Style "none".

STEP 1 — PANEL PICTURE
make_image, widest shape available. Prompt:
"A single straight section of medieval castle wall, standing alone. A long, plain rectangular slab of
grey stone blocks: about four times as long as it is thick, and about three times as tall as it is
thick. The top is flat and level along the whole length. Both ends are cut off clean, flat and square,
like a slice. No towers, no battlements, no door, no window, no broken parts."
Plus the rules above.

STEP 2 — PANEL FIGURE
make_figure with that picture id, name "wall panel raw", quality "standard".
Call get_figure until status is "done". Then look_at_figure.
Check: one solid straight piece, not bent, no floating bits, no ground stuck to it.
If it fails the check, paint a new picture once and try again. If it fails twice, stop and tell me.

STEP 3 — FIT THE PANEL
blender_run, script "fit_piece", figure_id = the panel figure, save_as_figure true, options:
{ "piece": "panel", "length": 1.33, "height": 1.0, "thickness": 0.3, "decimate": 0.1 }
The result must report fitted length_x 1.33, thickness_y 0.3, height_z 1.0. If it does not, stop and tell me.

STEP 4 — POST PICTURE
make_image, tallest shape available. Prompt:
"A single square stone tower post, standing alone. A plain upright block of the same grey stone blocks,
about two and a half times as tall as it is wide, the same width on all four sides, with a simple flat
stone cap on top. No door, no window, no battlements, no broken parts."
Plus the rules above.

STEP 5 — POST FIGURE
make_figure, name "wall post raw", quality "standard". get_figure until "done". look_at_figure.
Same check and the same two-tries rule as the panel.

STEP 6 — FIT THE POST
blender_run, script "fit_piece", figure_id = the post figure, save_as_figure true, options:
{ "piece": "post", "height": 1.3, "thickness": 0.5, "decimate": 0.1 }
The result must report fitted length_x 0.5, thickness_y 0.5, height_z 1.3.

STEP 7 — REPORT
Tell me: the two fitted figure ids, the fitted sizes and triangle counts from each result, and both previews.
Do not write files outside the Eclipse and Blender folders. Do not make any other pieces.
```

## Why these numbers

On the board a hex has radius 1, so two neighbouring hex centres are 1.732 apart.

| Piece | Size | Why |
|---|---|---|
| Post | 0.5 wide, 1.3 tall | Stands on a hex centre; a little taller than the wall so it reads as a tower |
| Panel | 1.33 long, 0.3 thick, 1.0 tall | 1.732 − 0.5 (the post) + 0.1, so each end sinks 0.05 into a post and no gap shows |

The panel's cut ends are plain filled faces with no stone on them. That is fine: they are hidden inside the posts.

## Bringing them into Tenebris

In the `project-tenebris` folder, with the two fitted `.glb` files from `apps\suite\data\eclipse\`:

```
npm run model -- <panel>.glb assets/models/eclipse_wall_panel/eclipse_wall_panel.glb --width 1.33
npm run model -- <post>.glb  assets/models/eclipse_wall_post/eclipse_wall_post.glb   --width 0.5
```

Then add both to `packages/rules/src/board/modelsOwn.ts`.

Until object rotation is built (step O4), every object faces a random direction, so panels will not line up on the board yet.

## One-time setup: the fitting script

The flicker's built-in Blender scripts cannot cut a wall's ends flat at an exact length. `fit_piece.py` (next to this file) does that.

1. Copy `fit_piece.py` into `Illumination-Intelligence\tools\blender\scripts\`.
2. In `apps\suite\features\eclipse\server\blender-script.ts`, add `'fit_piece',` to the `BLENDER_SCRIPT_NAMES` list.
3. In `apps\suite\features\eclipse\server\flicker-tools.ts`, add this line to `SCRIPT_NOTES`:
   `fit_piece: 'Fit a wall panel or post to exact sizes: options piece (panel|post), length, height, thickness, decimate. Cuts a panel\'s ends flat.',`
4. Restart the suite.

Without the setup, the flicker can still run it: change `script "fit_piece"` to `script "custom"` in steps 3 and 6 and give it the contents of `fit_piece.py` as the `python` value. That asks for your OK each time, and a local model can garble a long script, so the setup is the safer way.
