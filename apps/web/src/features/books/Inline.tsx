// Text from the books with simple marks: **bold**, *italic* and line breaks (\n). The lore file and the content
// pack write emphasis this way, so the pages never put raw HTML on the screen.
import { Fragment, type ReactNode } from 'react';

export function Inline({ text }: { text: string | null | undefined }) {
    if (!text) return null;
    const lines = text.split('\n');
    return (
        <>
            {lines.map((line, i) => (
                <Fragment key={i}>
                    {i > 0 && <br />}
                    {marks(line)}
                </Fragment>
            ))}
        </>
    );
}

function marks(line: string): ReactNode[] {
    const out: ReactNode[] = [];
    const re = /\*\*([^*]+)\*\*|\*([^*]+)\*/g;
    let last = 0;
    for (const m of line.matchAll(re)) {
        if (m.index > last) out.push(line.slice(last, m.index));
        if (m[1] !== undefined) out.push(<strong key={m.index}>{m[1]}</strong>);
        else out.push(<em key={m.index}>{m[2]}</em>);
        last = m.index + m[0].length;
    }
    if (last < line.length) out.push(line.slice(last));
    return out;
}

// The same text without its marks, for searching
export const plain = (text: string | null | undefined): string => (text ?? '').replace(/\*/g, '');