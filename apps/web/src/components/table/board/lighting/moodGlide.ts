// The time of day changes like a real shift: when the mood changes (dawn, day, dusk, night...), every colour that
// comes from it glides to the new one at the same pace as the sun (Sun in Tune.tsx), instead of jumping.
// liveMood holds the colours as they are right now. glideMood (called every frame by MoodGlide in Tune.tsx) moves them
// a little closer to the chosen mood. Parts of the board read these Color objects directly (the background, the fill
// light, the World's haze and sky, the dust), so they change without being rebuilt.
import { Color, MathUtils } from 'three'

export type MoodColours = { background: string; horizon: string; lamp: string; dust: string; vignette: number };

export const liveMood = {
    background: new Color(),
    horizon: new Color(),
    lamp: new Color(),
    dust: new Color(),
    vignette: 0,
    started: false,      // false until the first mood is known: then the colours start there (no fade in from black)
};

const goal = new Color();

// One step towards `mood`. speed: like the sun's (Lights.sunGlide). Returns true while anything is still changing.
export function glideMood(mood: MoodColours, speed: number, delta: number): boolean {
    if (!liveMood.started) {
        liveMood.background.set(mood.background);
        liveMood.horizon.set(mood.horizon);
        liveMood.lamp.set(mood.lamp);
        liveMood.dust.set(mood.dust);
        liveMood.vignette = mood.vignette;
        liveMood.started = true;
        return false;
    }
    const step = 1 - Math.exp(-speed * delta);       // the same blend the sun's colour uses
    let moving = false;
    for (const key of ['background', 'horizon', 'lamp', 'dust'] as const) {
        const now = liveMood[key];
        goal.set(mood[key]);
        if (Math.abs(now.r - goal.r) + Math.abs(now.g - goal.g) + Math.abs(now.b - goal.b) > 0.002) {
            now.lerp(goal, step);
            moving = true;
        } else now.copy(goal);
    }
    liveMood.vignette = MathUtils.damp(liveMood.vignette, mood.vignette, speed, delta);
    if (Math.abs(liveMood.vignette - mood.vignette) > 0.002) moving = true;
    return moving;
}
