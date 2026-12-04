import { type Token } from '../../../../features/table/hooks/tableQueries.ts'
import { type Tool, PAINT_TOOLS } from '../../../../features/table/hooks/tableTypes.ts'
import { type EraseWhat } from '../../../../features/table/hooks/useTableController.ts'
import { CONDITION_WORDS, type ConditionName } from '@tenebris/rules/afflictions'
import hud from '../../../../styles/components/table/hud/Hud.module.css'

// What a click does now, in a few words (or, in red, what went wrong)
const ERASE_DRAG: Record<EraseWhat, string> = { all: 'drag removes objects and painted ground', objects: 'drag removes objects', ground: 'drag removes painted ground' };

function hintFor(tool: Tool, selectedToken: Token | null, editing: boolean, isDm: boolean, sweep: boolean, eraseWhat: EraseWhat): string {
    if (selectedToken) return `${selectedToken.name}: click a hex to move there`;
    switch (tool.type) {
        case 'move':
            if (!isDm) return 'Click your token, then a hex';
            // selecting objects is the Map Editor's job; in a session the DM just moves pieces (Gabriel, 2026-12-03)
            if (!editing) return 'Click a piece, then a hex to move it there';
            return sweep ? 'Drag across objects to select them · right-drag turns the camera'
                : 'Click a token to move it, or an object to select it · Shift + click selects more';
        case 'measure': return 'Drag from one hex to another to measure';
        case 'shape': return 'Click the board to place the shape';
        case 'afflict': return `Click a creature to make it ${CONDITION_WORDS[tool.condition as ConditionName] ?? tool.condition}`;
        case 'erase': return `Click a token or an object to remove it · ${ERASE_DRAG[eraseWhat]}`;
        case 'place': return 'Click a hex to place it';
        case 'building': return 'Click a hex for the building\'s middle';
        case 'feature': return 'Click a hex to place it';
        default: return isDm && PAINT_TOOLS.includes(tool.type) ? 'Click or drag to paint · right-drag turns the camera' : '';
    }
}

// The hint above the dock. inline: inside the tool options card instead of its own pill.
export function StatusLine({ message, guide = '', selectedToken, tool, editing, isDm, sweep = false, eraseWhat = 'all', inline = false }: {
    message: string;
    guide?: string;
    selectedToken: Token | null;
    tool: Tool;
    editing: boolean;
    isDm: boolean;
    sweep?: boolean;
    eraseWhat?: EraseWhat;
    inline?: boolean;
}) {
    const text = message || guide || hintFor(tool, selectedToken, editing, isDm, sweep, eraseWhat);
    if (!text) return null;
    const look = inline ? hud.optionsHint : `${hud.glass} ${hud.hint}`;
    return <p className={`${look} ${message ? hud.hintError : ''}`} role={message ? 'alert' : 'status'}>{text}</p>;
}
