// Saving a token's conditions when the table changes one (actions A2b): getting up from Grounded, a spell that charms,
// a turn button that breaks free. A character's go in characters.conditions, a monster's (or summon's) in
// campaign_monsters.conditions. conditions: the whole stored list, true / false or a cause (rules: StoredConditions).
import * as Characters from './characterModel.js';
import * as Monsters from './monsterModel.js';

export async function saveConditionsOf(token, conditions) {
    if (token.kind === 'character' && token.character_id && token.owner_id) {
        await Characters.updateSheetState(token.character_id, token.owner_id, { conditions });
    } else if (token.campaign_monster_id) {
        await Monsters.saveState(token.campaign_monster_id, { conditions });
    }
}
