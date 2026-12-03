// The DM page (R5.7): party, encounter, turn order and notes for one campaign. DM only.
import { Router } from 'express';
import { getDmPage, initiative, notes, endTurn } from '../controllers/dmController.js';

const router = Router();

router.get('/campaigns/:id/dm', getDmPage);
router.post('/campaigns/:id/initiative', initiative);
router.post('/campaigns/:id/end-turn', endTurn);            // board actions BA1: the player (or the DM) ends the turn
router.put('/campaigns/:id/dm-notes', notes);

export default router;
