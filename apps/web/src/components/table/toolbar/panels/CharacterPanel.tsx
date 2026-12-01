// The Character tab (table toolbar TB3, spec: docs/specs/table-toolbar.md): putting tokens on the board and taking
// them off. Party members, the campaign's monsters, and summons or pets: a summon is a creature from the monster list
// (its stat block, turn economy E2c), with an owner and, if you like, a name of its own.
// "Place" is a brush like any other: pressing it makes the next click on the board place what is chosen here.
import { type PanelProps } from '../../../../features/table/hooks/toolbarTypes.ts'
import { ToolButton } from '../parts/ToolButton.tsx'
import { ButtonRow } from '../parts/ButtonRow.tsx'
import { Section } from '../parts/Section.tsx'
import { ActionButton } from '../parts/ActionButton.tsx'
import { useMonsterCatalog } from '../../../../queries.ts'
import styles from '../../../../styles/components/table/toolbar/Toolbar.module.css'
import controls from '../../../../styles/components/table/toolbar/TableControls.module.css'

export function CharacterPanel({ data, tool, setTool, placing, setPlacing, summonName, setSummonName, summonOwner, setSummonOwner, summonKind, setSummonKind, selectedToken, onRemove }: PanelProps) {
    const catalog = useMonsterCatalog(placing === 'summon');
    return (
        <Section id="board-tab-panel-character" labelledBy="board-tab-character">
            <h2 className={styles.panelTitle}>Characters</h2>

            <h3 className={styles.sectionTitle}>Place</h3>
            <ButtonRow>
                <ToolButton className={styles.objectButton} label="Place" t={{ type: 'place' }} tool={tool} setTool={setTool} />
                {tool.type === 'place' && (
                    <>
                        <select className={styles.select} value={placing} aria-label="What to place" onChange={(e) => setPlacing(e.target.value)}>
                            <option className={controls.option} value="">Choose…</option>
                            <optgroup label="Party">
                                {data?.placeable?.party.map((p) => <option className={controls.option} key={p.characterId} value={`character:${p.characterId}`}>{p.name} ({p.username})</option>)}
                            </optgroup>
                            <optgroup label="Monsters">
                                {data?.placeable?.monsters.map((m) => <option className={controls.option} key={m.id} value={`monster:${m.id}`}>{m.name}</option>)}
                            </optgroup>
                            <option className={controls.option} value="summon">A summon or pet…</option>
                        </select>
                        {placing === 'summon' && (
                            <>
                                <select className={styles.select} value={summonKind} aria-label="What the summon is" onChange={(e) => setSummonKind(e.target.value)}>
                                    <option className={controls.option} value="">What is it?…</option>
                                    {catalog.data?.map((m) => <option className={controls.option} key={m.id} value={m.id}>{m.name}</option>)}
                                </select>
                                <input className={`${styles.input} ${styles.textInput}`} type="text" maxLength={60} placeholder="Name (optional)" aria-label="Summon's name"
                                    value={summonName} onChange={(e) => setSummonName(e.target.value)} />
                                <select className={styles.select} value={summonOwner} aria-label="Summon's owner" onChange={(e) => setSummonOwner(e.target.value)}>
                                    <option className={controls.option} value="">Owner: the DM</option>
                                    {data?.placeable?.party.map((p) => <option className={controls.option} key={p.ownerId} value={p.ownerId}>Owner: {p.username}</option>)}
                                </select>
                            </>
                        )}
                    </>
                )}
            </ButtonRow>

            <h3 className={styles.sectionTitle}>Remove</h3>
            {selectedToken ? (
                <ButtonRow>
                    <ActionButton danger onClick={onRemove}>Remove {selectedToken.name}</ActionButton>
                </ButtonRow>
            ) : (
                <p className={styles.hint}>With Move on, click a token on the board, then remove it here.</p>
            )}
        </Section>
    );
}
