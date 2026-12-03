// Which hex side is up on the TV right now (step 20 P3), so the remote's pad arrows match what the player sees.
// The TV sends it when its camera turns (components/table/board/TvUp.tsx); the server passes it on, and sends the
// latest to a phone as it joins the tale. Until anything comes: the default view, north up (UP_SIDE).
// The socket is joined to the tale by useTableSync (useLiveSheet.ts), which the remote runs too.
import { useEffect, useState } from 'react';
import { UP_SIDE } from '@tenebris/rules/board';
import socket from '../../utils/socket.js';

export function useTvUp(): number {
    const [up, setUp] = useState(UP_SIDE);
    useEffect(() => {
        const onUp = ({ up }: { up: number }) => setUp(up);
        socket.on('tv-up', onUp);
        return () => { socket.off('tv-up', onUp); };
    }, []);
    return up;
}
