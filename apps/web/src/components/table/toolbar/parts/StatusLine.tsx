import { type Token } from '../../../../features/table/hooks/tableQueries.ts'
import { type Tool, PAINT_TOOLS } from '../../../../features/table/hooks/tableTypes.ts'
import hud from '../../../../styles/components/table/hud/Hud.module.css'

// What a click does now, in a few words (or, in red, what went wrong)
function hintFor(tool: Tool, selectedToken: Token | null, editing: boolean, isDm: boolean, sweep: boolean): string {
    if (selectedToken) return `${selectedToken.name}: click a hex to move there`;
    switch (tool.type) {
        case 'move':
            if (!isDm) return 'Click your token, then a hex';
            return sweep ? 'Drag across objects to select them · right-drag turns the camera'
                : 'Click a token to move it, or an object to select it · Shift + click selects more';
        case 'measure': return 'Drag from one hex to another to measure';
        case 'shape': return 'Click the board to place the shape';
        case 'erase': return editing ? 'Click a token, an object or painted ground to remove it · drag erases paint' : 'Click a token or an object to remove it';
        case 'place': return 'Click a hex to place it';
        case 'building': return 'Click a hex for the building\'s middle';
        case 'feature': return 'Click a hex to place it';
        default: return isDm && PAINT_TOOLS.includes(tool.type) ? 'Click or drag to paint · right-drag turns the camera' : '';
    }
}

// The hint above the dock. inline: inside the tool options card instead of its own pill.
export function StatusLine({ message, guide = '', selectedToken, tool, editing, isDm, sweep = false, inline = false }: {
    message: string;
    guide?: string;
    selectedToken: Token | null;
    tool: Tool;
    editing: boolean;
    isDm: boolean;
    sweep?: boolean;
    inline?: boolean;
}) {
    const text = message || guide || hintFor(tool, selectedToken, editing, isDm, sweep);
    if (!text) return null;
    const look = inline ? hud.optionsHint : `${hud.glass} ${hud.hint}`;
    return <p className={`${look} ${message ? hud.hintError : ''}`} role={message ? 'alert' : 'status'}>{text}</p>;
}
