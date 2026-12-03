// The phone remote and the board (step 20 P4, spec docs/specs/phone-controller.md). Gabriel: one device at a time.
// While a player's phone remote is open, their board here doesn't offer them moves or actions ("Playing from your
// phone"). The server keeps the list of who has a remote open and tells everyone at the table as it changes
// (apps/server/src/remoteSockets.js); the remote itself says it's open with useRemoteOpen (features/play).
import { useEffect, useState } from 'react';
import socket from '../../../utils/socket.js';
import { campOf } from './tableQueries.ts';

type RemotesNews = { campaignId: number; userIds: number[] };

// Who at this table has their phone remote open (their user ids)
export function useRemotesOpen(board: string): number[] {
    const campId = Number(campOf(board));
    const [userIds, setUserIds] = useState<number[]>([]);
    useEffect(() => {
        const onNews = (news: RemotesNews) => { if (news.campaignId === campId) setUserIds(news.userIds); };
        socket.on('remotes', onNews);
        return () => { socket.off('remotes', onNews); };
    }, [campId]);
    return userIds;
}

// The remote page: "my remote is open at this table", again after a dropped connection comes back, and "closed" when
// the page goes (the server also closes it when the phone drops off)
export function useRemoteOpen(campId: string) {
    useEffect(() => {
        const open = () => socket.emit('remote-open', campId);
        socket.connect();
        if (socket.connected) open();
        socket.on('connect', open);
        return () => {
            socket.off('connect', open);
            socket.emit('remote-closed');
        };
    }, [campId]);
}
