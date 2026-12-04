# Spec — The TV runs the session (step 21, TV host mode)

Stage 4, step 21: **Done when the TV never needs a mouse during a session** (with the phone remotes of step 20).
Started 2026-12-03 (Claude, from Gabriel's answers), on branch `feat/phone-controller` with the remote.

Gabriel (2026-12-03): "player display needs the same bar. The DM can't be constantly swapping between map styles to
run the campaign on the TV." Today the TV (the players' view, `?tv=1`) has only the camera buttons and Join.

## Decided by Gabriel (2026-12-03)

1. **The TV gets the same bar as the DM's Play Session:** Move, Select, Delete, Measure, Shapes, the skull, Object,
   Character, Settings, plus the camera and Join. **The board stays the players' view:** their fog, no monster HP, no
   hidden monsters (the reason the TV view exists: the room sees it).
2. **Monsters are added in the Map Editor**, ahead of time, **in groups you name** ("Ambush", "Boss room").
   A monster placed in the editor is **hidden from the players until revealed**.
3. **The session bar gets a Reveal button:** it lists the board's hidden groups **by name only** (no monster names), and
   one tap brings that whole group onto everyone's board, the TV too.
4. **The board's More button ("···") becomes a labelled "Menu" button** (it was hard to find).

## How it fits (Claude's notes)

- So nothing secret shows on the TV: the TV's Character panel places the party and summons only (monsters come from the
  editor's groups and Reveal). The DM's own session view keeps placing monsters as today.
- Waiting groups are kept with the tale's DM state (like Hide's "hidden", `dmModel`): which tokens wait in which group,
  per board. No migration. The server leaves waiting monsters out of what players and the TV get (as it does for hidden
  ones, `tableNews.js`); the DM view and the DM page's map show them, faint, with their group.

## Steps

- **TV1 The bar on the TV.** The Play Session toolbar on the players' view, with the camera and Join; the board data
  stays the players' view. The labelled Menu button.
  **Done when:** on the TV the DM can move, select, delete, measure, draw a shape, add an affliction and change the
  scene without leaving the TV view, and nothing DM-only shows.
  **Built (2026-12-03, Claude):** the server sends the TV `dmTools: true` beside the players' view (the party's fog,
  no monster HP, only the party to place); the screen splits `seesAsDm` (what is drawn) from `isDm` (the tools). The
  TV shows the toolbar, Join, the camera, Initiate combat / End combat, and copies no DM-only answers or feed lines.
- **TV2 Groups in the Map Editor.** Placing a monster in the editor puts it in a group (pick one, or type a new name);
  the group shows on the editor's board. Those monsters wait: players and the TV don't get them.
  **Done when:** a monster placed in the editor in "Ambush" is on the DM's board and not on a player's or the TV's.
  **Built (2026-12-03, Claude):** the groups live on the board's look (`look.waiting = { Ambush: [tokenId] }`, rules
  `board/waiting.ts`; no migration; a copied board starts without them). The editor's Add > Tokens shows a "Group it
  waits in" field for a monster (pick a group or type one; empty = "Waiting"). `tableView` leaves waiting monsters and
  the group names out of every view but the DM's, and marks the DM's tokens `waiting: "Ambush"` (drawn faint, the
  group's name over it). A waiting monster is also left out of Initiate combat's lineup, area effects and opportunity
  attacks; deleting it drops it from its group. Monsters placed in the session itself don't wait (as before).
- **TV3 Reveal.** The session bar's Reveal lists the waiting groups by name; a tap reveals one to everyone.
  **Done when:** tapping "Ambush" on the TV puts its monsters on every board at once, and the list no longer has it.
