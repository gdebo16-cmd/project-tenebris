// The TV tells the phones which way is up (step 20 P3, spec docs/specs/phone-controller.md): inside the board's
// canvas on the players' view only. Each frame it looks at where the camera faces, flat on the board, and finds the
// hex side that points most nearly up the screen (sideAlong in @tenebris/rules). When that side changes, it tells the
// server, which passes it to every phone remote at the table, and their pad arrows turn to match.
// It only switches once the view has turned well past the halfway point between two sides, so a camera that sways a
// little (the TV director's framing) doesn't make the phones' arrows flick back and forth.
import { useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Vector3 } from 'three';
import { HEX_DIRECTIONS, sideAlong } from '@tenebris/rules/board';
import socket from '../../../utils/socket.js';

const SWITCH_PAST = (40 * Math.PI) / 180;   // 30 degrees is halfway between two sides; switch at 40

// a side's direction on the board, as an angle (the same layout as hexToWorld)
const sideAngle = (i: number) => {
    const d = HEX_DIRECTIONS[i];
    return Math.atan2(Math.sqrt(3) * (d.r + d.q / 2), 1.5 * d.q);
};
const apart = (a: number, b: number) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));

export function TvUp({ campId }: { campId: string }) {
    const camera = useThree((s) => s.camera);
    const sent = useRef<number | null>(null);
    const look = useRef(new Vector3());

    useFrame(() => {
        camera.getWorldDirection(look.current);
        const { x, z } = look.current;
        if (Math.hypot(x, z) < 1e-3) return;          // looking straight down: keep the last side
        const facing = Math.atan2(z, x);
        if (sent.current !== null && apart(facing, sideAngle(sent.current)) < SWITCH_PAST) return;
        const up = sideAlong(x, z);
        if (up === sent.current) return;
        sent.current = up;
        socket.emit('tv-up', campId, up);
    });
    return null;
}
