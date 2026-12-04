import { useState, useEffect, useMemo, type RefObject, useRef, memo, useCallback, Suspense, type ReactNode } from 'react'
import { type Texture, TextureLoader, SRGBColorSpace, CanvasTexture, Group, Vector3, type MeshStandardMaterial, Box3, type Mesh, type Material } from 'three'
import { useGraphics } from '../../../../features/table/hooks/graphicsSettings.ts'
import { usePhotoOn } from '../../../../features/table/hooks/photoMode.ts'
import { figureFor, FIGURE_VERSION, type Figure } from './figures.ts'
import { type ThreeEvent, useFrame } from '@react-three/fiber'
import { type Token } from '../../../../features/table/hooks/tableQueries.ts'
import { type Notice } from '../../../../features/table/hooks/tableTypes.ts'
import { type Hex, findPath } from '@tenebris/rules/board'
import { hexToWorld, liftOf } from '../ground/TableScenery.tsx'
import { Html, Billboard, useGLTF } from '@react-three/drei'
import { HitBurst } from '../moments/BoardMoments.tsx'
import styles from '../../../../styles/components/table/board/tokens/TokenOnBoard.module.css'
import { follow, drawnAt } from '../followTarget.ts'
import { useFramesWhile, FRAMES } from '../frameDriver.tsx'
import { useTune } from '../Tune.tsx'

// Token colours: yours, another player's, a monster (the DM's), a summon
const TOKEN_COLORS = { mine: '#3fae6a', player: '#4d8fe0', monster: '#d0503c', summon: '#e0a63b', down: '#5a5a5a' };

// How full the health ring is. Monsters only send a word, so players never learn their real HP.
const HEALTH_SHARE: Record<string, number> = { Unhurt: 1, Wounded: 0.75, Bloodied: 0.5, 'Near death': 0.25, Down: 0 };

// How big a token's piece is drawn, by the pack's size id (1 Tiny, 2 Small, 3 Medium, 4 Large, 5 Enormous, 6 Titanic).
// Every size stands on one hex: the base is 1.1 across and a hex 1.73 across its flat sides, so 1.5 is the most that
// still fits. Enormous and Titanic will take 3 and 7 hexes later (Gabriel, 2026-12-01), and grow then.
const PIECE_SCALE: Record<number, number> = { 1: 0.6, 2: 0.85, 3: 1, 4: 1.3, 5: 1.5, 6: 1.5 };

// Load a portrait picture. Broken or blocked links give null (the token shows its colour) instead of crashing the board.
function usePortrait(url: string | null) {
    const [texture, setTexture] = useState<Texture | null>(null);
    useEffect(() => {
        setTexture(null);
        if (!url) return;
        let current = true;                       // ignore a slow load that finishes after the token changed or left
        new TextureLoader().load(url,
            (t) => { if (current) { t.colorSpace = SRGBColorSpace; setTexture(t); } },
            undefined,
            () => { if (current) setTexture(null); });
        return () => { current = false; };
    }, [url]);
    return texture;
}

// The standee's card: a framed picture in the owner's colour, bottom edge at its origin. With no portrait it shows the
// first letter of the name on the owner's colour. The picture is cropped to fill the card without stretching.
const CARD_W = 0.95, CARD_H = 1.3;

function letterCard(name: string, color: string) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 350;
    const g = c.getContext('2d')!;
    const grad = g.createLinearGradient(0, 0, 0, c.height);
    grad.addColorStop(0, color); grad.addColorStop(1, '#1a1612');
    g.fillStyle = grad; g.fillRect(0, 0, c.width, c.height);
    g.fillStyle = 'rgba(255,255,255,0.92)';
    g.font = 'bold 170px Georgia, serif';
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText((name.trim()[0] ?? '?').toUpperCase(), c.width / 2, c.height / 2);
    const t = new CanvasTexture(c);
    t.colorSpace = SRGBColorSpace;
    return t;
}

function StandeeCard({ portrait, name, color, onClick }: {
    portrait: Texture | null; name: string; color: string; onClick: (e: ThreeEvent<MouseEvent>) => void;
}) {
    const look = useTune()['Tokens'];
    const letter = useMemo(() => letterCard(name, color), [name, color]);
    // crop the portrait like CSS "object-fit: cover": fill the card, cut off what sticks out
    const picture = useMemo(() => {
        if (!portrait) return letter;
        const img = portrait.image as { width: number; height: number };
        const imageAspect = img.width / img.height, cardAspect = CARD_W / CARD_H;
        const t = portrait.clone();
        if (imageAspect > cardAspect) { t.repeat.set(cardAspect / imageAspect, 1); t.offset.set((1 - t.repeat.x) / 2, 0); }
        else { t.repeat.set(1, imageAspect / cardAspect); t.offset.set(0, (1 - t.repeat.y) / 2); }
        t.needsUpdate = true;
        return t;
    }, [portrait, letter]);
    return (
        <group onClick={onClick}>
            {/* the frame, a little bigger than the picture */}
            <mesh position={[0, CARD_H / 2 + 0.02, -0.006]} castShadow>
                <boxGeometry args={[CARD_W + 0.08, CARD_H + 0.08, 0.01]} />
                <meshPhysicalMaterial color={color} metalness={look.frameShine} roughness={look.frameRough} clearcoat={look.baseCoat} />
            </mesh>
            <mesh position={[0, CARD_H / 2 + 0.02, 0]}>
                <planeGeometry args={[CARD_W, CARD_H]} />
                <meshStandardMaterial map={picture} roughness={look.pictureRough} />
            </mesh>
        </group>
    );
}

// A 3D figure standing on the token's base, in place of the card (figures.ts says which token has one).
// Scaled to the figure's set height, feet on the base. Each token gets its own copy of the model (the copies share
// its shapes and textures, so a second Wyrdling costs almost nothing).
function FigureModel({ figure, onClick }: { figure: Figure; onClick: (e: ThreeEvent<MouseEvent>) => void }) {
    const graphics = useGraphics();
    const photo = usePhotoOn() && graphics.ultra;
    // photo mode uses the light models too: the path tracer copies every triangle (Tune.tsx BoardPhoto)
    const file = (graphics.lightModels || photo ? figure.lightFile : figure.file) + '?v=' + FIGURE_VERSION;
    const gltf = useGLTF(file, true, true);
    const model = useMemo(() => {
        const copy = gltf.scene.clone(true);
        copy.traverse((part) => {
            if ((part as Mesh).isMesh) { part.castShadow = true; part.receiveShadow = true; }
        });
        const box = new Box3().setFromObject(copy);
        const scale = figure.height / Math.max(0.001, box.max.y - box.min.y);
        copy.scale.setScalar(scale);
        copy.position.y = -box.min.y * scale;        // feet on the base
        return copy;
    }, [gltf, figure.height]);
    return <primitive object={model} onClick={onClick} />;
}

// A hidden creature (actions A6) is drawn as a faint ghost. Only its own side ever gets it (the server leaves a hidden
// monster out of what players and the TV receive), so a player sees their hidden hero faintly, and the DM a hidden
// monster. Each part gets its own see-through copy of its material (a figure's parts share theirs with every other
// token of that kind); the real one comes back when it is seen again.
const GHOST_OPACITY = 0.35;
const faint = (m: Material) => {
    const copy = m.clone();
    copy.transparent = true;
    copy.opacity = GHOST_OPACITY;
    copy.depthWrite = false;
    return copy;
};
function Ghost({ on, children }: { on: boolean; children: ReactNode }) {
    const group = useRef<Group>(null);
    // checked every frame, because a figure can finish loading after the token is already hidden
    useFrame(() => {
        if (!on || !group.current) return;
        group.current.traverse((part) => {
            const mesh = part as Mesh;
            if (!mesh.isMesh || mesh.userData.solid) return;
            mesh.userData.solid = mesh.material;
            mesh.material = Array.isArray(mesh.material) ? mesh.material.map(faint) : faint(mesh.material);
        });
    });
    useEffect(() => {
        if (on || !group.current) return;
        group.current.traverse((part) => {
            const mesh = part as Mesh;
            if (!mesh.isMesh || !mesh.userData.solid) return;
            for (const m of [mesh.material].flat()) m.dispose();
            mesh.material = mesh.userData.solid;
            delete mesh.userData.solid;
        });
    }, [on]);
    return <group ref={group}>{children}</group>;
}

// One token: a coin-edged base with the portrait card (or a 3D figure) on top, a health ring, and its name above it.
// It walks along its path when moved, and lifts off the board when selected.
function TokenPiece({ token, mine, selected, labels, walls, heights, notice, onClick }: {
    token: Token; mine: boolean; selected: boolean; labels: RefObject<HTMLDivElement | null>;
    walls: Set<string>; heights: Record<string, number>; notice: Notice | null; onClick: (e: ThreeEvent<MouseEvent>) => void;
}) {
    const look = useTune()['Tokens'];
    useFramesWhile(FRAMES.gentle, selected);     // the selection ring breathes by itself (frameDriver.tsx)
    // ---- walking ----
    const piece = useRef<Group>(null);
    const shown = useRef<Hex>({ q: token.q, r: token.r });    // the hex the piece is drawn on right now
    const route = useRef<Hex[]>([]);                           // hexes still to walk through
    const step = useRef(0);                                    // 0 → 1: progress towards the next hex
    // where it first appears, height and all, worked out once. The board sets a piece's position only when this
    // changes, so it must never change: a height worked out again each draw (stepping onto raised ground) made the
    // board put the piece back here, where it first appeared (Gabriel, 2026-12-03: "the character piece jumps back").
    // where the piece is drawn, for the turn ring, its spotlight and the camera (followTarget.ts drawnAt)
    const drawn = useMemo(() => { const [x, , z] = hexToWorld(token, 1); return new Vector3(x, 0.1 + liftOf(heights, token), z); }, []);   // eslint-disable-line react-hooks/exhaustive-deps -- once
    useEffect(() => { drawnAt.set(token.id, drawn); return () => { drawnAt.delete(token.id); }; }, [token.id, drawn]);
    const start = useMemo((): [number, number, number] => { const [x, , z] = hexToWorld(token, 1); return [x, 0.1 + liftOf(heights, token), z]; }, []);   // eslint-disable-line react-hooks/exhaustive-deps -- once

    useEffect(() => {
        const from = shown.current;
        if (from.q === token.q && from.r === token.r) return;
        const path = findPath(from, token, walls, 200);
        route.current = path ? path.slice(1) : [{ q: token.q, r: token.r }];
        step.current = 0;
    }, [token.q, token.r]);

    // ---- lifting when selected, the ring's pulse, the landing bounce ----
    const lift = useRef<Group>(null);
    const ring = useRef<MeshStandardMaterial>(null);
    const bounce = useRef(0);                                  // 1 = just landed, eases back to 0
    const facing = useRef<Group>(null);                        // a figure's turn (a card always faces the camera)
    const yaw = useRef(0);                                     // the way the figure should face

    useFrame((_, delta) => {
        // lift: ease towards 0.2 up when selected, back down when not
        const l = lift.current;
        if (l) l.position.y += ((selected ? 0.2 : 0) - l.position.y) * Math.min(1, delta * 12);

        // the selection ring breathes slowly, bright enough to glow
        if (ring.current) ring.current.emissiveIntensity = look.selectGlow + Math.sin(performance.now() / 300) * look.selectPulse;

        // landing: squash a little and spring back (wider and flatter, then normal)
        if (l && bounce.current > 0) {
            bounce.current = Math.max(0, bounce.current - delta * 4);
            const b = Math.sin(bounce.current * Math.PI) * 0.12;
            l.scale.set(1 + b, 1 - b * 1.5, 1 + b);
        }

        // shake for a moment after a hit
        if (l && shake.current > 0) {
            shake.current = Math.max(0, shake.current - delta * 3);
            l.position.x = Math.sin(performance.now() / 18) * 0.06 * shake.current;
        } else if (l) l.position.x = 0;

        // a figure turns, the short way round, towards the way it last walked
        const f = facing.current;
        if (f) {
            const turnBy = Math.atan2(Math.sin(yaw.current - f.rotation.y), Math.cos(yaw.current - f.rotation.y));
            f.rotation.y += turnBy * Math.min(1, delta * 10);
        }

        // walk: slide towards the next hex, with a small hop each step
        const g = piece.current;
        if (!g) return;
        if (route.current.length === 0) {
            // standing still: settle onto the ground's height (it may have been raised or lowered)
            g.position.y += (0.1 + liftOf(heights, shown.current) - g.position.y) * Math.min(1, delta * 10);
            if (follow.id === token.id) follow.walking = false;
            drawn.set(g.position.x, 0.1 + liftOf(heights, shown.current), g.position.z);
            return;
        }
        // a step takes 0.15 s; a piece that Dashed out of combat (BA4) takes 0.07 s
        step.current = Math.min(1, step.current + delta / (token.running ? 0.07 : 0.15));
        const [ax, , az] = hexToWorld(shown.current, 1);
        const [bx, , bz] = hexToWorld(route.current[0], 1);
        yaw.current = Math.atan2(bx - ax, bz - az);               // a figure faces the hex it's stepping into
        const t = step.current;
        const ground = liftOf(heights, shown.current) + (liftOf(heights, route.current[0]) - liftOf(heights, shown.current)) * t;
        g.position.set(ax + (bx - ax) * t, 0.1 + ground + Math.sin(Math.PI * t) * 0.15, az + (bz - az) * t);
        follow.at.set(g.position.x, 0.1 + ground, g.position.z); follow.walking = true; follow.id = token.id;
        drawn.copy(follow.at);
        if (t >= 1) {
            shown.current = route.current.shift()!;
            step.current = 0;
            if (route.current.length === 0) bounce.current = 1;   // that was the last hex: land with a bounce
        }
    });

    // ---- looks ----
    const portrait = usePortrait(token.portrait);
    const down = token.health === 'Down';
    const color = down ? TOKEN_COLORS.down
        : token.kind === 'monster' ? TOKEN_COLORS.monster
        : token.kind === 'summon' ? TOKEN_COLORS.summon
        : mine ? TOKEN_COLORS.mine : TOKEN_COLORS.player;
    const share = token.hp ? Math.max(0, token.hp.current) / token.hp.max : HEALTH_SHARE[token.health ?? ''] ?? 1;
    const ringColor = share > 0.5 ? look.healthHigh : share > 0.25 ? look.healthMid : look.healthLow;

    // ---- hurt and healed: a burst of light, a shake, and the change floating up ----
    const shake = useRef(0);
    const before = useRef({ hp: token.hp?.current ?? null, health: token.health ?? null });
    const [hits, setHits] = useState<{ id: number; text: string; heal: boolean; plain?: boolean }[]>([]);
    // a miss or a save shows nothing on the HP, so the feed's notice floats up instead (step 17)
    useEffect(() => {
        if (!notice) return;
        const id = Date.now() + Math.random();
        setHits((list) => [...list, { id, text: notice.text, heal: false, plain: true }]);
        const timer = setTimeout(() => setHits((list) => list.filter((h) => h.id !== id)), 1400);
        return () => clearTimeout(timer);
    }, [notice?.id]);
    useEffect(() => {
        const was = before.current;
        const now = { hp: token.hp?.current ?? null, health: token.health ?? null };
        before.current = now;
        let hit: { text: string; heal: boolean } | null = null;
        if (was.hp !== null && now.hp !== null && now.hp !== was.hp) {
            hit = { text: `${now.hp > was.hp ? '+' : ''}${now.hp - was.hp}`, heal: now.hp > was.hp };   // a character: the number
        } else if (was.hp === null && now.hp === null && now.health && was.health && now.health !== was.health) {
            const order = Object.keys(HEALTH_SHARE);                                                 // a monster: only the word
            hit = { text: now.health, heal: order.indexOf(now.health) < order.indexOf(was.health) };
        }
        if (!hit) return;
        const found = hit, id = Date.now();
        if (!found.heal) shake.current = 1;
        setHits((list) => [...list, { id, ...found }]);
        const timer = setTimeout(() => setHits((list) => list.filter((h) => h.id !== id)), 1400);
        return () => clearTimeout(timer);
    }, [token.hp?.current, token.health]);

    // No name or health floats over a token (Gabriel, 2026-12-01): names and health are on the character sheet and
    // the turn bar, and the health ring at its feet shows how hurt it is.
    // a 3D figure in place of the card, if this token has one (figures.ts)
    const figure = figureFor(token);
    // how big the whole piece is drawn (base, health ring, card or figure), by the creature's size
    const scale = PIECE_SCALE[token.size ?? 3] ?? 1;

    // the card: always turned to face the camera. When they're down, it falls over flat.
    const card = down ? (
        <group position={[0, 0.14, 0.2]} rotation={[-Math.PI / 2, 0, 0]}>
            <StandeeCard portrait={portrait} name={token.name} color={color} onClick={onClick} />
        </group>
    ) : (
        <Billboard position={[0, 0.12, 0]}>
            <StandeeCard portrait={portrait} name={token.name} color={color} onClick={onClick} />
        </Billboard>
    );

    return (
        <group ref={piece} position={start}>
            {hits.map((h) => (
                <group key={h.id}>
                    {!h.plain && <HitBurst heal={h.heal} />}
                    <Html position={[0, (figure?.height ?? CARD_H) * scale + 0.8, 0]} center pointerEvents="none" portal={labels as RefObject<HTMLElement>}>
                        <span className={h.plain ? `${styles.hit} ${styles.hitPlain}` : h.heal ? `${styles.hit} ${styles.hitHeal}` : styles.hit}>{h.text}</span>
                    </Html>
                </group>
            ))}
            {/* TV2: a waiting monster's group over it (only the DM ever gets a waiting monster) */}
            {token.waiting && (
                <Html position={[0, (figure?.height ?? CARD_H) * scale + 0.4, 0]} center pointerEvents="none" portal={labels as RefObject<HTMLElement>}>
                    <span className={styles.groupTag}>{token.waiting}</span>
                </Html>
            )}
            {/* selected: a glowing gold ring left on the board under the lifted piece */}
            {selected && (
                <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, 0]}>
                    <ringGeometry args={[0.8, 0.95, 48]} />
                    <meshStandardMaterial ref={ring} color={look.selectRing} emissive={look.selectRing} emissiveIntensity={look.selectGlow} toneMapped={false} />
                </mesh>
            )}

            {/* everything on the base grows or shrinks with the creature's size; the selection ring stays the hex's size */}
            <group scale={scale}>
                <Ghost on={!!token.hidden || !!token.waiting}>
                <group ref={lift}>
                    {/* the stand: a metal disc in the owner's colour */}
                    <mesh position={[0, 0.06, 0]} castShadow receiveShadow onClick={onClick}>
                        <cylinderGeometry args={[0.5, 0.55, 0.12, 40]} />
                        <meshPhysicalMaterial color={color} metalness={look.baseShine} roughness={look.baseRough} clearcoat={look.baseCoat} clearcoatRoughness={look.baseCoatRough} />
                    </mesh>

                    {/* the health ring around the foot of the card: starts at the top and goes round as far as their health */}
                    {share > 0 && (
                        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.122, 0]}>
                            <ringGeometry args={[0.38, 0.48, 40, 1, Math.PI / 2, share * Math.PI * 2]} />
                            <meshStandardMaterial color={ringColor} emissive={ringColor} emissiveIntensity={look.healthGlow} />
                        </mesh>
                    )}

                    {/* a figure stands on the base (the card shows while its file loads); when they're down, it lies down */}
                    {figure ? (
                        <Suspense fallback={card}>
                            <group ref={facing} position={[0, 0.12, 0]}>
                                <group rotation={down ? [-Math.PI / 2, 0, 0] : [0, 0, 0]} position={down ? [0, 0.1, 0] : [0, 0, 0]}>
                                    <FigureModel figure={figure} onClick={onClick} />
                                </group>
                            </group>
                        </Suspense>
                    ) : card}
                </group>
                </Ghost>
            </group>
        </group>
    );
}

// A token on the board, redrawn only when that token (or whether it's selected) changes
export const TokenOnBoard = memo(function TokenOnBoard({ onPick, ...piece }: Omit<Parameters<typeof TokenPiece>[0], 'onClick'> & {
    onPick: (token: Token, e: ThreeEvent<MouseEvent>) => void;
}) {
    const onClick = useCallback((e: ThreeEvent<MouseEvent>) => onPick(piece.token, e), [onPick, piece.token]);
    return <TokenPiece {...piece} onClick={onClick} />;
});
