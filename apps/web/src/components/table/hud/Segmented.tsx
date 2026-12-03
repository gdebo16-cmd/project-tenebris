// A row of joined buttons where exactly one is on (Click | Sweep, Distance | Circle | …, Look | Height | …).
// For picking a mode; the look is hud/Hud.module.css (.seg).
import hud from '../../../styles/components/table/hud/Hud.module.css'

export function Segmented<T extends string>({ options, value, onChange, label, wide = false }: {
    options: readonly { id: T; label: string; title?: string }[];
    value: T | null;                    // null: none of them is on
    onChange: (id: T) => void;
    label: string;                      // what the row chooses, for screen readers
    wide?: boolean;                     // stretch to the full width (in a panel)
}) {
    return (
        <div className={`${hud.seg} ${wide ? hud.segWide : ''}`} role="radiogroup" aria-label={label}>
            {options.map((o) => (
                <button key={o.id} type="button" role="radio" aria-checked={value === o.id} title={o.title}
                    className={`${hud.segBtn} ${value === o.id ? hud.segOn : ''}`} onClick={() => onChange(o.id)}>
                    {o.label}
                </button>
            ))}
        </div>
    );
}
