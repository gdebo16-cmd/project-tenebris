import type { SheetArmor } from '@tenebris/rules/creature';
import { Description, DetailBox, DetailBoxes, Fact } from './DetailsPanel.tsx';
import { text, yes, type Loose } from './detailsUtil.ts';
import { enduranceText } from '../../../utils/armor.js';

// ---- Armor and shields ----

export function ArmorInfo({ armor }: { armor: SheetArmor }) {
    const a = armor as SheetArmor & Loose;
    return (
        <>
            <DetailBoxes>
                <DetailBox heading="Armor Details">
                    <Fact label="Type" value={text(a.armor_type)} />
                    <Fact label="Armour" value={a.ac_bonus != null ? `+${String(a.ac_bonus)}` : null} />
                    {a.armor_type !== 'shield' && <Fact label="Endurance counts" value={enduranceText(a.con_cap)} />}
                    {yes(a.stealth_disadvantage) && <Fact label="Stealth" value="Disadvantage" />}
                    <Fact label="Tier" value={text(a.rarity)} />
                    {(a.resist?.length ?? 0) > 0 && <Fact label="Resists" value={a.resist!.join(', ')} />}
                    {a.is_equipped && <Fact label="Worn" value="Yes" />}
                </DetailBox>
            </DetailBoxes>
            <Description text={[a.effect, a.description].filter(Boolean).join(' ')} />
        </>
    );
}

// ---- Items ----
