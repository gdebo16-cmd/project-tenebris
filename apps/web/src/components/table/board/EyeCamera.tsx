// First person (camera C4 / turn economy E7, answers in docs/specs/board-camera.md): look through a token's eyes.
// The DM can look through any token, a player through their own. The view stands at the token's eye height and follows
// it as it walks; drag to look around (turn and tilt while standing). What the token can't see is hidden by the board
// (BoardCanvas: its fog and tokens), not here. While this is on, it is the board's camera; the usual one (Tune.tsx)
// comes back when it goes.
import { useEffect, useRef } from 'react'
import { PerspectiveCamera } from '@react-three/drei'
import { useFrame, useThree } from '@react-three/fiber'
import { type PerspectiveCamera as Camera } from 'three'
import { follow } from './followTarget.ts'

const EYE = 1.45;                       // eye height above the ground under the token (a token is about 1.6 tall)
const LOOK_SPEED = 0.005;               // radians per pixel dragged
const MAX_TILT = Math.PI / 2.4;         // how far up or down you can look

export function EyeCamera({ tokenId, at, lookAt }: {
    tokenId: number;
    at: [number, number, number];       // where the token stands (on its ground)
    lookAt: [number, number, number];   // where to face at first (the board's middle)
}) {
    const cam = useRef<Camera>(null);
    const gl = useThree((s) => s.gl);
    // facing: turned around the up axis (yaw) and tilted (pitch); starts facing lookAt, slightly down
    const yaw = useRef(Math.atan2(-(lookAt[0] - at[0]), -(lookAt[2] - at[2])));
    const pitch = useRef(-0.12);

    // drag anywhere on the board to look around (a short drag is still a click: the board's wasDrag tells them apart)
    useEffect(() => {
        const el = gl.domElement;
        let last: { x: number; y: number } | null = null;
        const down = (e: PointerEvent) => { if (e.button === 0 || e.pointerType === 'touch') last = { x: e.clientX, y: e.clientY }; };
        const move = (e: PointerEvent) => {
            if (!last) return;
            yaw.current -= (e.clientX - last.x) * LOOK_SPEED;
            pitch.current = Math.max(-MAX_TILT, Math.min(MAX_TILT, pitch.current - (e.clientY - last.y) * LOOK_SPEED));
            last = { x: e.clientX, y: e.clientY };
        };
        const up = () => { last = null; };
        el.addEventListener('pointerdown', down);
        window.addEventListener('pointermove', move);
        window.addEventListener('pointerup', up);
        return () => { el.removeEventListener('pointerdown', down); window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); };
    }, [gl]);

    useFrame(() => {
        const c = cam.current;
        if (!c) return;
        const walking = follow.walking && follow.id === tokenId;          // mid-walk: the token's own moving spot
        const x = walking ? follow.at.x : at[0], y = walking ? follow.at.y : at[1], z = walking ? follow.at.z : at[2];
        c.position.set(x, y + EYE, z);
        c.rotation.set(pitch.current, yaw.current, 0, 'YXZ');
    });

    // near: far enough not to see inside the token's own model
    return <PerspectiveCamera ref={cam} makeDefault fov={70} near={0.35} far={400} />;
}
