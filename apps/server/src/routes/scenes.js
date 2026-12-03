// The table (steps 12–13): scenes, terrain and tokens. Who may do what is in sceneController.js.
import { Router } from 'express';
import { getActiveScene, paint, changeFeature, setLook, placeToken, moveToken, dashToken, dashCharacter, removeToken, resetFog, addOverlay, removeOverlay, clearMap,
    listBoards, createBoard, editBoard, renameBoard, deleteBoard, setLiveBoard } from '../controllers/sceneController.js';
import { getActions, act, dodgeAct, disengageAct, hideAct, searchAct, useObjectAct, conditionRoll, addAffliction } from '../controllers/tableActController.js';
import { answerReaction } from '../controllers/reactionAsk.js';
import { declareAttack, pendingAttacks, campaignAttacks, cancelAttack, aimAt } from '../controllers/attackController.js';

const router = Router();

router.get('/campaigns/:id/scene', getActiveScene);
router.post('/scenes/:id/paint', paint);
router.patch('/scenes/:id/features/:hexKey', changeFeature);   // object editor (O2): turn, size, anchor, move
router.post('/scenes/:id/clear', clearMap);
// the board library (map editor) and the live board (play session)
router.get('/campaigns/:id/scenes', listBoards);
router.post('/campaigns/:id/scenes', createBoard);
router.put('/campaigns/:id/active-scene', setLiveBoard);
router.get('/scenes/:id/edit', editBoard);
router.patch('/scenes/:id', renameBoard);
router.delete('/scenes/:id', deleteBoard);           // start the map over (DM)
router.put('/scenes/:id/look', setLook);
router.post('/scenes/:id/tokens', placeToken);
router.post('/tokens/:id/move', moveToken);
router.post('/tokens/:id/dash', dashToken);                 // turn economy E2: Dash
router.post('/characters/:id/dash', dashCharacter);         // E4: Dash from the character sheet
router.delete('/tokens/:id', removeToken);
router.post('/scenes/:id/fog/reset', resetFog);              // step 18
router.post('/scenes/:id/overlays', addOverlay);             // step 17: spell areas and other shapes
router.delete('/overlays/:id', removeOverlay);
router.get('/tokens/:id/actions', getActions);               // step 17: acting on the table
router.post('/tokens/:id/act', act);
router.post('/tokens/:id/dodge', dodgeAct);                 // actions A3: Dodge (Help goes through act, with a target)
router.post('/tokens/:id/disengage', disengageAct);         // actions A5: Disengage (no opportunity attacks this turn)
router.post('/tokens/:id/hide', hideAct);                   // actions A6: Hide (out of every foe's sight)
router.post('/tokens/:id/search', searchAct);               // actions A6: Search (find hidden foes)
router.post('/tokens/:id/use-object', useObjectAct);        // actions A7: Use an Object (uses the action)
// board actions BA2: an attack declared on the board, rolled on the attacker's sheet
router.post('/tokens/:id/declare', declareAttack);
router.post('/tokens/:id/aim', aimAt);                     // step 20 P4: the phone remote's pad steps through targets
router.get('/attacks/pending', pendingAttacks);
router.get('/campaigns/:id/attacks', campaignAttacks);
router.delete('/attacks/:id', cancelAttack);
router.post('/tokens/:id/condition-roll', conditionRoll);   // A2b-2: Break free, Pick up weapon, the bleeding save
router.post('/tokens/:id/affliction', addAffliction);       // A2b-2: the DM adds an affliction, with who caused it
router.post('/reactions/:id', answerReaction);              // turn economy E2b: the answer to "use your reaction?"

export default router;
