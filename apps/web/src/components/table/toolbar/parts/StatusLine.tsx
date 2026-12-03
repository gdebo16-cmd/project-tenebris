import { type Token } from '../../../../features/table/hooks/tableQueries.ts'
import { type Tool, PAINT_TOOLS } from '../../../../features/table/hooks/tableTypes.ts'
import hud from '../../../../styles/components/table/hud/Hud.module.css'

// The hint: one quiet line above the dock saying what a click does now, or (in red) what went wrong
export function StatusLine({ message, selectedToken, tool, editing, isDm }: {
    message: string;
    selectedToken: Token | null;
    tool: Tool;
    editing: boolean;
    isDm: boolean;
}) {
    const status = message
        || (selectedToken ? `${selectedToken.name}: click a hex to move there` : '')
        || (tool.type === 'measure' ? 'Drag from one hex to another to measure' : '')
        || (tool.type === 'select' ? 'Click an object to select it · click empty ground to deselect' : '')
        || (isDm && tool.type === 'erase' ? (editing ? 'Click a token, an object or a painted hex to remove it · drag erases paint only' : 'Click a token or an object to remove it') : '')
        || (isDm && PAINT_TOOLS.includes(tool.type) ? 'Click or drag to paint · right-drag turns the camera' : '')
        || (tool.type === 'move' ? 'Click your token, then a hex' : tool.type === 'place' ? 'Click a hex to place it' : tool.type === 'surface' ? 'Click hexes to change the ground' : tool.type === 'feature' ? (tool.kind ? 'Click a hex to place it' : 'Click a feature to remove it') : 'Click hexes to paint');
    return (
        <p className={`${hud.glass} ${hud.hint} ${message ? hud.hintError : ''}`} role={message ? 'alert' : 'status'}>{status}</p>
    );
}
