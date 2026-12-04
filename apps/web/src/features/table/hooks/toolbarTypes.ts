import { type ReactNode } from 'react'
import { type SceneData, type Token } from './tableQueries.ts'
import { type Tool } from './tableTypes.ts'
import { type SelectedObject, type ObjectMode, type EraseWhat } from './useTableController.ts'
import { type SceneLook } from '@tenebris/rules/board'

export type ToolbarProps = {
        mode: 'session' | 'editor';
        data: SceneData | undefined;
        tool: Tool; setTool: (t: Tool) => void;
        placing: string; setPlacing: (v: string) => void;
        summonName: string; setSummonName: (v: string) => void;
        summonOwner: string; setSummonOwner: (v: string) => void;
        summonKind: string; setSummonKind: (v: string) => void;
        placeGroup: string; setPlaceGroup: (v: string) => void;     // TV2: the group a monster placed in the Map Editor waits in
        selectedToken: Token | null;
        selectedObject: SelectedObject | null;      // object editor (O3): what the Select tool has picked
        onTurnObject: (steps: 1 | -1) => void;      // O4: one 60 degree step, right (1) or left (-1)
        onSizeObject: (size: number) => void;       // O4: 0.5 to 2
        objectMode: ObjectMode;                     // O5: Move or Duplicate is waiting for a click on the board
        setObjectMode: (mode: ObjectMode) => void;
        onDeleteObject: () => void;
        onRemove: () => void;
        look: SceneLook;
        onLook: (change: Partial<SceneLook>) => void;
        onResetFog: () => void;
        onClearMap: () => void;
        brush: number; setBrush: (b: number) => void;
        sweep: boolean; setSweep: (on: boolean) => void;
        eraseWhat: EraseWhat; setEraseWhat: (what: EraseWhat) => void;   // the Delete tool: what a drag removes    // the DM's pointer: a drag selects objects (Sweep)
        message: string;                            // what went wrong (shown in red)
        guide?: string;                             // what the next click does, when that depends on the step (an act's target, a cone's second click)
        boardSize?: ReactNode;
        children?: ReactNode;
};

export type PanelProps = ToolbarProps & { editing: boolean };