# Spec — Table toolbar rebuild (side track TB1–TB6)

Rebuilding the tools beside the board (Map Editor and Play Session, DM) around one rule:
**a tool changes what a click on the board does; a tab changes what the panel shows. No button does both.**

**Status: decisions made, nothing built.** TB1 is next, with Gabriel's go-ahead.

## The HUD rework (2026-12-02): what the toolbar is today

Gabriel gave Claude full control of the HUD ("full reigns": merge buttons, make them make sense, better colours,
multi-select, simplify the effects and terrain). This replaces the button list below; the rule above still holds.

- **One dock, bottom centre.** Tools: **Select** (players: Move), **Measure**, **Delete** (DM). Panels (DM):
  **Terrain, Add, Scene** in the Map Editor; **Add, Scene** in a Play Session. Then the camera menu.
- **Select = the old Move + Select.** Click a token to move it; the DM clicks an object to select it.
  **Shift + click** adds more, and **Sweep** (in the card above the dock) selects every object a drag passes.
  With several selected, the card offers **Delete all** (or the Delete key).
- **Delete:** a click removes the top thing (a token asks first). A drag removes what its card says: **Everything**
  (objects and painted ground), **Objects** or **Ground**; a Play Session drag removes objects. Tokens never by drag.
  (Gabriel, 2026-12-02: "Delete still only deletes 1 object at a time"; this replaces "a drag only erases paint".)
- **Measure = the old Measure + Shapes:** Distance, Circle, Square, Cone, Line.
- **Terrain** (was Paint) has four modes, each with a line saying what it does: **Look** (surfaces), **Height**
  (5 ft steps; Slope or Cliff edges), **Walls** (wall styles, No wall, roofs) and **Movement** (Difficult, Climb,
  Slippery, Deep water, Normal).
- **Add** (was Object + Character): **Objects** (one search over the library and the simple objects),
  **Buildings**, **Tokens** (pick one, then click a hex). Removing is the Delete tool.
- **Colours:** amber means "what your next click does": the tool in hand is solid amber, and so is the panel whose
  brush is in hand. Everything else is quiet glass. Tokens: `apps/web/src/styles/components/table/hud.css`.

## Decided by Gabriel (2026-11-30)

- The main buttons are, in this order: **Move, Select, Delete, Paint, Object, Character, Settings.**
- **Move, Select and Delete are tools.** Picking one does not change the panel.
- **Paint** holds two sections: **Effects** (the rules: rough, deep, slick, height...) and **Surfaces** (the looks).
- **Settings** holds all the ambiance (mood, weather, room and the rest of today's Scene tab) and must be more
  comfortable than today's narrow column.

Gabriel took Claude's suggestions on four questions ("Use your suggestions"):

- **Select's controls** (name, Turn, Size, Move, Duplicate, Delete) show in a small card by the board, only while an
  object is selected. They do not live in a panel.
- **Delete removes the top thing clicked:** a token, else an object, else what is painted on the hex.
- **Settings** keeps its button in the tool row and opens a wider panel with grouped sections.
- **Play Session** gets Move, Select, Delete, Character and Settings; Shapes and Measure join the tool row as buttons.
- **Select edits objects in a Play Session too** (Gabriel, 2026-11-30: "Sessions too"). This replaces the 2026-11-29
  line that the object editor is Map Editor only. It is still DM only.

## Open (Gabriel decides; do not fill these in)

1. ~~Where Settings lives.~~ Settled 2026-11-30: the wider tool panel (see TB6 under "As built").
2. Should the open tab be remembered between visits, as today (`sessionStorage`)?
3. Keyboard keys for the tools (for example V Move, S Select, X Delete)? Q, E, M, D and Delete belong to the object
   editor already.

## Today, for reference

`components/table/toolbar/Toolbar.tsx` has one tool button (Move) and five tabs, each with a panel file:

| Tab today | Panel | Holds |
|---|---|---|
| Hex effects | `EffectsPanel` | Terrain rules and Height |
| Hex paint | `PaintPanel` | Ground looks |
| Objects | `ObjectsPanel` | Select and its controls, object brushes, **and** placing tokens |
| Scene | `ScenePanel` | Mood, weather, room, board style, grid, board shape and size, map picture, fog |
| Remove | `RemovePanel` | One button: the eraser |

Opening a tab also picks a tool today (Scene sets the `scene` tool, Hex effects sets `paint`). `ShapesRow` (Shapes,
Measure) sits above every panel in a session. A session shows Objects, Scene and Remove only.

## The new layout

Two groups in the one row of buttons, tools first, with a gap between the groups.

| Button | Kind | What it does | Editor | Session |
|---|---|---|---|---|
| Move | tool | Click a token, then a hex | yes | yes |
| Select | tool | Click a placed object to select it (the object editor, O3–O5) | yes | yes |
| Delete | tool | Click a thing to remove it | yes | yes |
| Shapes | tool | Draw a circle, cone, line or square | no | yes |
| Measure | tool | Drag to measure | no | yes |
| Paint | tab | Effects and Surfaces | yes | no |
| Object | tab | Object brushes: models and features | yes | no |
| Character | tab | Place party, monsters and summons; remove the selected token | yes | yes |
| Settings | tab | Mood and weather, Board, Map picture, Fog | yes | yes |

- **Picking a tool** leaves the panel, and whether it is open, exactly as they were.
- **Picking a tab** opens its panel. It picks no tool. A brush inside the panel picks its tool when it is pressed,
  as the brushes do today.
- The `scene` tool goes away: Settings needs no tool. Wherever the code checks `tool.type === 'scene'` (the status
  line, the camera), it is removed.
- Select in a session works as in the Map Editor (decided above): the DM can turn, size, move, copy and delete a
  placed object during play. The server's checks are the same in both (DM of the campaign; a blocking object can't
  go onto a token), and a session's board is the live one, so every change reaches the players' browsers.

### Delete

One click, one thing, the top one: a token on that hex, else the object covering it, else the hex's paint (terrain,
ground and height together, as the eraser does now). Dragging erases paint only, as the eraser does now, so a drag
never deletes a token or an object by accident. The server calls already exist: `DELETE /api/tokens/:id`, `paint`
with `feature: null`, and `paint` with `clear: true`.

### The selected-object card

A small card over the board's bottom edge, shown only while an object is selected: its name and hex, Turn left /
right, Size, Move, Duplicate, Delete, and the reason when a change is refused. It reads the same controller values
the Objects panel reads now (`selectedObject`, `turnObject`, `sizeObject`, `objectMode`...), so no rules or server
code change. The keys (Q, E, M, D, Delete, Esc) stay.

### Settings

A wider panel than the tool column, in grouped sections, each with a heading:

| Section | Holds |
|---|---|
| Mood and weather | Mood, weather, room and candles |
| Board | Style (Tiles / Natural), grid, board shape and size |
| Map picture | The link and its width (Map Editor) |
| Fog | Fog on / off, reset what the party has seen (Play Session) |

## Steps

- **TB1 The button row.** Tools and tabs as two groups; picking a tool never changes the panel; picking a tab never
  picks a tool; the `scene` tool removed. The old panels still show under their new buttons for now. Done when:
  each tool can be picked with any panel open and the panel does not move, and every old control is still reachable.
- **TB2 Paint.** One panel with Effects and Surfaces. Done when: a terrain rule, a height and a ground look can each
  be painted from the one panel, and a painted board reloads as painted.
- **TB3 Object and Character.** Object holds only object brushes; Character holds placing and removing tokens.
  Done when: an object is placed from Object and a party token, a monster and a summon from Character.
- **TB4 Select's card.** Select is a tool button; its controls are the card. Done when: every O3–O5 check passes
  from the card and the keys, with any panel open.
- **TB5 Delete.** Done when: a click removes a token, then the object under it, then the hex's paint, one per click,
  and a drag erases paint only.
- **TB6 Settings.** The wider, grouped panel. Done when: every setting in today's Scene tab is in it, changes save
  and reload, and a second browser sees a mood change on the live board.

No migration and no rules change in any step. TB1 moves no controls, so it can be checked by clicking through.

## As built

**TB1 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- `Toolbar.tsx`: `toolsFor` (the tool buttons) and `tabsFor` (the tabs), with a thin line between the two groups.
  `openTo` only changes the panel; nothing in it picks a tool any more.
- The `scene` tool is gone (`tableTypes.ts`, `StatusLine.tsx`).
- Old panels under the new buttons, until their own steps: Paint shows `EffectsPanel` then `PaintPanel`; Object shows
  `ObjectsPanel`; Character shows `ObjectsPanel` with only its Place section; Settings shows `ScenePanel`.
- **Delete is the eraser for now** (`erase` tool, Map Editor only). TB5 makes it "the top thing clicked".
- **Select shows in the Map Editor only for now**: in a session it would do nothing until TB4 decides what it does there.
- A picked tool's own options sit in a strip above the panel: a shape's kind and size, the eraser's brush size. The
  tab does not change, but the strip does push the panel down a little while it shows.
- `RemovePanel.tsx` and `ShapesRow.tsx` are deleted. **Clear Map** moved to the bottom of Settings (Map Editor);
  removing the selected token is in Character.
- New icons in `assets/icons/toolbar/`: `Character.svg`, `Shapes.svg`, `Measure.svg`. Delete uses `Remove.svg`,
  Settings uses `Scene.svg`.
- Opening Paint no longer picks a brush for you: with Move on, a click still moves until a brush is pressed.

**TB2 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- `panels/PaintPanel.tsx` is the whole Paint tab: one "Paint" heading, then **Effects** (the terrain rules and
  Height, with its levels) and **Surfaces** (Clear, the library paints by category, Core). `EffectsPanel.tsx` is deleted.
- One brush-size row at the top serves both sections, shown while a paint brush is the tool. Before, each of the two
  panels had its own copy.
- The paint categories are `h4` under the `h3` section titles, so the headings nest in order.

**TB3 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- New `panels/CharacterPanel.tsx`: a "Characters" heading, **Place** (the Place brush, what to place, a summon's name
  and owner) and **Remove** (the selected token, or a hint to select one with Move).
- `panels/ObjectsPanel.tsx` holds only objects now: Select and its controls (until TB4), the model brushes and the
  feature brushes. Its editor-only wrapper is gone, since the Object tab shows only in the Map Editor.
- The summon's name box and owner list use the toolbar's own input styles. The shared ones drew the name box at the
  site's large base size, which pushed the panel wider than its column. New `.textInput` style for small text boxes.

**TB4 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- New `panels/SelectedObjectCard.tsx` (with its own CSS module): a card fixed over the bottom middle of the board,
  drawn by `TablePanels.tsx` only while `selectedObject` is set. Name and hex, Turn left / right, the size slider,
  Move, Duplicate, Delete, the "click the hex" hint, and the refusal reason in red.
- It is plain HTML over the canvas, not part of the 3D scene, and reads the controller values the Objects panel
  read before. No rules or server change.
- `ObjectsPanel.tsx` no longer has the Edit section; `objectName` and the size slider moved into the card.
- `useTableController.ts`: `selecting` is `isDm && tool.type === 'select'` (it was editor-only), and the Select
  button shows for the DM in a session.
- The refusal reason now has one home, the card. The line added under the Object panel's buttons on 2026-11-30
  went with those buttons; the status line at the bottom of the toolbar still speaks it.

**TB5 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- `useTableController.ts`: `deleteAt(hexes, click)`. A click removes the top thing on the clicked hex: a token (after
  "Remove <name> from the board?"), else the object covering it, else its paint. A drag only erases paint.
- `HoverLayer.tsx` tells the two apart: `onStroke(hexes, click)` passes the hex when the mouse never left it, and
  `null` when the stroke reached another hex.
- **One small server change**, which the spec above did not expect: `paint` accepts `clear: 'paint'`, which removes
  terrain, ground and height and leaves objects. `clear: true` (everything) is unchanged and still used by nothing
  in the browser.
- A click on a tree or wall reaches the controller twice (from the object and from the board under it). The second,
  on the same hex within 0.4 s, is dropped, so the confirm can't pop twice and two layers can't go in one click.
- With a brush wider than one hex, the token and object check is for the clicked hex; paint is erased across the brush.
- **In a Play Session** Delete removes tokens and objects only: a click on bare ground and a drag do nothing, and the
  brush-size row is hidden. Nothing is painted by hand in a session, so nothing painted should be erased by a slip.
- The button is still the old Remove icon.

**TB6 (2026-11-30, Claude, branch `feat/toolbar-rebuild`):**
- Gabriel chose the **wider tool panel** over a panel on the left of the board ("Wider tool panel"). That settles
  open question 1.
- New `panels/SettingsPanel.tsx` with its own CSS module; `ScenePanel.tsx` is deleted. Headed groups in two columns:
  Mood and weather; Board (style, grid, board shape and size, Clear Map); Map picture (Map Editor); Fog (Play Session).
- The choices are short chips side by side, not full-width rows. The mood and weather in use show as pressed even
  on a board that never set one (Day and Clear are what a board starts with).
- `Toolbar.tsx` adds `toolbarWide` while Settings is the open tab, so the toolbar is about twice as wide for
  Settings and its usual width for the tool tabs. Under 900 px the groups are one column.
- **Look changes are sent one at a time** (`sendLook` in `TablePanels.tsx`). The server saves the whole look on each
  change, so two changes sent together saved over each other: five quick clicks kept only the last. This was true
  of the old Scene tab too. It is fixed in the browser; the server still saves the whole look.

## Not in this spec

- New settings, new tools, or a change to what any brush paints.
- The players' view: players see only the status line today, and that stays.
- Phone layout (Stage 4).
