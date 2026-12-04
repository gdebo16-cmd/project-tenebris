// The pill at the top left of a play session: which board is on the table (the DM can switch it), and the Menu
// for the DM's other screens (the players' view for the TV, the DM sheet in its own window).
import { useSearchParams } from 'react-router'
import { type TableController } from '../../../features/table/hooks/useTableController.ts'
import { useBoards, useSetLiveBoard } from '../../../features/table/hooks/tableQueries.ts'
import { HudMenu, HudMenuItem } from './HudMenu.tsx'
import hud from '../../../styles/components/table/hud/Hud.module.css'

export function BoardPill({ c }: { c: TableController }) {
    const { campId, isDm, tv } = c;
    const [, setSearch] = useSearchParams();
    const { data } = useBoards(campId);
    const setLive = useSetLiveBoard(campId);
    const boards = data?.scenes ?? [];
    const live = boards.find((b) => b.isActive);
    const canSwitch = isDm;                 // the DM switches the board from the TV too (step 21: the TV runs the session)
    return (
        <div className={`${hud.glass} ${hud.pill}`}>
            {canSwitch ? (
                // choosing a board puts it on everyone's table at once
                <select className={hud.pillSelect} value={live?.id ?? ''} disabled={setLive.isPending}
                    onChange={(e) => setLive.mutate(Number(e.target.value))} aria-label="Board on the table">
                    {boards.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
                </select>
            ) : (
                live && <span className={hud.pillText}>{live.name}</span>
            )}
            {(isDm || tv) && (
                // a labelled Menu, not three faint dots (Gabriel, 2026-12-03: it was hard to find)
                <HudMenu icon="menu" label="Menu" wordy>
                    {(close) => (
                        <>
                            {/* E6: what the players see (the party's fog, no monster HP): put this screen on the TV */}
                            <HudMenuItem icon="tv" label="Players' view" pressed={tv} note={tv ? 'on' : 'for the TV'}
                                onClick={() => { setSearch(tv ? {} : { tv: '1' }); close(); }} />
                            {/* the DM sheet (the DM page: party, monster sheets, turn order, notes) in a window of its own,
                                for the laptop while this board is on the TV (Gabriel, 2026-12-02; it opened the DM window before) */}
                            <HudMenuItem icon="sheet" label="DM sheet" note="new window"
                                onClick={() => { window.open(`/campaign/${campId}/dm`, `tenebris-dm-${campId}`, 'popup,width=1280,height=820'); close(); }} />
                        </>
                    )}
                </HudMenu>
            )}
        </div>
    );
}
