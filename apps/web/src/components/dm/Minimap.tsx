// The DM window's minimap (turn economy E5, spec item 10): the board in play, flat and seen from above. It shows
// everything, as only the DM may see it: every hex, walls, doors and water, every token including monsters the party
// can't see (outlined dashed), monster HP, and the party's fog as a dim shade. Click a token to pick it; with an attack
// picked, click its target (or where its area goes); drag a token (or click a hex with one picked) to move it.
// Flat on purpose: it's a layout for the DM, quick to read, not a second 3D board. Hexes are flat-topped, laid out
// with the same maths as the 3D board (hexToWorld), so the two always match.
import { useMemo, useRef, useState } from 'react'
import { boardOf, boardHexes, hexKey, wallsOf, WALL_OPENINGS, type Hex, type Feature } from '@tenebris/rules/board'
import { type Token, type Fog } from '../../features/table/hooks/tableQueries.ts'
import { hexToWorld } from '../table/board/ground/hexMath.ts'
import styles from '../../styles/components/dm/Minimap.module.css'

const SIZE = 10;                                   // a hex's radius in the picture's own units
const corners = Array.from({ length: 6 }, (_, i) => [Math.cos((Math.PI / 3) * i) * SIZE, Math.sin((Math.PI / 3) * i) * SIZE]);
const hexPoints = (x: number, y: number) => corners.map(([cx, cy]) => `${(x + cx).toFixed(1)},${(y + cy).toFixed(1)}`).join(' ');
const at = (h: Hex) => { const [x, , z] = hexToWorld(h, SIZE); return { x, y: z }; };

// The colour of a hex: a door or gate, a wall (anything that blocks walking: wallsOf), or its ground (the rules'
// terrain kinds: deep water, slick ice, rough or steep ground)
function fillOf(terrain: string | undefined, feature: Feature | undefined, wall: boolean): string {
    if (feature && WALL_OPENINGS.includes(feature.kind)) return '#9a6a3a';
    if (wall) return '#3a3a40';
    if (terrain === 'deep') return '#2d5f8a';
    if (terrain === 'slick') return '#7fa6b8';
    if (terrain === 'rough' || terrain === 'steep') return '#5d5a3a';
    if (feature) return '#4a5a3a';                                                  // lights, props...
    return '#33442e';
}

export type MinimapToken = Token & { hpText: string | null };

export function Minimap({ look, terrain, features, tokens, fog, selectedId, currentId, onToken, onHex, onDrag }: {
    look: Parameters<typeof boardOf>[0];
    terrain: Record<string, string>;
    features: Record<string, Feature>;
    tokens: MinimapToken[];
    fog: Fog | null;                               // the party's fog (null: off)
    selectedId: number | null;
    currentId: number | null;                      // whose turn it is
    onToken: (t: Token) => void;
    onHex: (h: Hex) => void;
    onDrag: (t: Token, to: Hex) => void;
}) {
    const hexes = useMemo(() => boardHexes(boardOf(look)), [look]);
    const view = useMemo(() => {
        const xs = hexes.map((h) => at(h).x), ys = hexes.map((h) => at(h).y);
        const pad = SIZE * 1.5;
        return `${Math.min(...xs) - pad} ${Math.min(...ys) - pad} ${Math.max(...xs) - Math.min(...xs) + pad * 2} ${Math.max(...ys) - Math.min(...ys) + pad * 2}`;
    }, [hexes]);
    const walls = useMemo(() => wallsOf(terrain, features), [terrain, features]);
    const visible = useMemo(() => (fog ? new Set(fog.visible) : null), [fog]);
    const explored = useMemo(() => (fog ? new Set(fog.explored) : null), [fog]);

    // dragging a token: it follows the hex under the pointer, and moves when let go there
    const drag = useRef<Token | null>(null);
    const [over, setOver] = useState<Hex | null>(null);
    const letGo = () => {
        const t = drag.current;
        drag.current = null;
        if (t && over && (over.q !== t.q || over.r !== t.r)) onDrag(t, over);
        setOver(null);
    };

    return (
        <svg className={styles.map} viewBox={view} onPointerUp={letGo} onPointerLeave={() => { drag.current = null; setOver(null); }}
            role="application" aria-label="Minimap of the board">
            {hexes.map((h) => {
                const key = hexKey(h);
                const { x, y } = at(h);
                const shade = visible && !visible.has(key) ? (explored!.has(key) ? 0.35 : 0.6) : 0;
                return (
                    <g key={key} onPointerEnter={() => drag.current && setOver(h)} onClick={() => onHex(h)}>
                        <polygon points={hexPoints(x, y)} fill={fillOf(terrain[key], features[key], walls.has(key))} stroke="#1c1c1c" strokeWidth={0.6} />
                        {shade > 0 && <polygon points={hexPoints(x, y)} fill="#000" opacity={shade} pointerEvents="none" />}
                    </g>
                );
            })}
            {over && drag.current && <polygon points={hexPoints(at(over).x, at(over).y)} fill="none" stroke="#ffd060" strokeWidth={1.4} pointerEvents="none" />}
            {tokens.map((t) => {
                const { x, y } = at(t);
                const hidden = visible ? !visible.has(hexKey(t)) : false;
                const colour = t.kind === 'monster' ? '#c0443a' : t.kind === 'summon' ? '#4a9a5a' : '#3a78c0';
                return (
                    <g key={t.id} className={styles.token} transform={`translate(${x},${y})`}
                        onPointerDown={(e) => { e.stopPropagation(); drag.current = t; setOver({ q: t.q, r: t.r }); }}
                        onClick={(e) => { e.stopPropagation(); onToken(t); }}>
                        {t.id === currentId && <circle r={SIZE * 0.92} fill="none" stroke="#ffd060" strokeWidth={1.6} />}
                        <circle r={SIZE * 0.66} fill={colour} stroke={t.id === selectedId ? '#fff' : '#111'} strokeWidth={t.id === selectedId ? 1.8 : 0.8}
                            strokeDasharray={hidden ? '2 1.5' : undefined} />
                        <text className={styles.initial} y={SIZE * 0.25} textAnchor="middle">{t.name.slice(0, 2)}</text>
                        {t.hpText && <text className={styles.hp} y={SIZE * 1.35} textAnchor="middle">{t.hpText}</text>}
                        <title>{`${t.name}${t.hpText ? ` · ${t.hpText} HP` : ''}${hidden ? ' · the party can’t see it' : ''}`}</title>
                    </g>
                );
            })}
        </svg>
    );
}
