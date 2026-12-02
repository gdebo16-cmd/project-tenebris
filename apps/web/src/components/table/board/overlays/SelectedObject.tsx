// Object editor (O3): shows which placed object is selected. Every hex it covers is tinted, and a ring marks
// its anchor hex (the hex the object is saved under, and the one it turns around).
// Neither takes clicks, so a click on the object still reaches the board.
// Their colours: 'Highlights' in Tune.tsx (selectedTint, selectedRing).
import { type Hex } from '@tenebris/rules/board'
import { hexToWorld, liftOf } from '../ground/TableScenery.tsx'
import { HexPatches } from './BoardActs.tsx'
import { useTune } from '../Tune.tsx'

export function SelectedObjectMark({ object, heights }: {
    object: { hex: Hex; covers: Hex[] } | null;
    heights: Record<string, number>;
}) {
    const look = useTune()['Highlights'];
    if (!object) return null;
    const [x, , z] = hexToWorld(object.hex, 1);
    const y = 0.118 + liftOf(heights, object.hex);
    return (
        <>
            <HexPatches hexes={object.covers} color={look.selectedTint} opacity={look.selectedTintOpacity} heights={heights} y={0.115} />
            {/* depthTest off: the ring shows through the object standing on it (a boulder would hide it otherwise) */}
            <mesh position={[x, y, z]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={10} raycast={() => null}>
                <ringGeometry args={[0.66, 0.8, 48]} />
                <meshBasicMaterial color={look.selectedRing} transparent opacity={look.selectedRingOpacity} depthTest={false} depthWrite={false} />
            </mesh>
        </>
    );
}
