// The time of day changes like a real shift: when the mood changes (dawn, day, dusk, night...), every colour that
// comes from it glides to the new one at the same pace as the sun (Sun in Tune.tsx), instead of jumping.
// liveMood holds the colours as they are right now. glideMood (called every frame by MoodGlide in Tune.tsx) moves them
// a little closer to the chosen mood. Parts of the board read these Color objects directly (the background, the fill
// light, the World's haze and sky, the dust), so they change without being rebuilt.
import { Color, MathUtils, Vector3 } from 'three'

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

// ---- The sun ----
// Where the sun is right now, kept here (not in the Sun component) so that rebuilding the board's 3D scene, which can
// happen when the time of day is saved, doesn't make it jump. It moves as a direction rotating across the sky (the
// shortest arc), not as a compass angle and a height separately: dawn to dusk rises over the sky and sets in the west
// instead of sliding along the horizon. Two directions: the light (it casts the shadows) and the sky's sun disc.
export type SunGoal = { light: Vector3; sky: Vector3; power: number; colour: string };

export const liveSun = {
    light: new Vector3(0, 1, 0),
    sky: new Vector3(0, 1, 0),
    power: 0,
    colour: new Color(),
    started: false,
};

const axis = new Vector3();
const goalColour = new Color();

// Turn `now` towards `goal` (both length 1) by this share of the angle between them
function turnToward(now: Vector3, goal: Vector3, share: number) {
    const angle = now.angleTo(goal);
    if (angle < 1e-4) { now.copy(goal); return; }
    axis.crossVectors(now, goal);
    if (axis.lengthSq() < 1e-8) axis.set(0, 1, 0).cross(now);          // exactly opposite: go round any sideways way
    if (axis.lengthSq() < 1e-8) axis.set(1, 0, 0);
    now.applyAxisAngle(axis.normalize(), angle * share).normalize();
}

export function glideSun(goal: SunGoal, speed: number, delta: number) {
    if (!liveSun.started) {
        liveSun.light.copy(goal.light);
        liveSun.sky.copy(goal.sky);
        liveSun.power = goal.power;
        liveSun.colour.set(goal.colour);
        liveSun.started = true;
        return;
    }
    const share = 1 - Math.exp(-speed * delta);
    turnToward(liveSun.light, goal.light, share);
    turnToward(liveSun.sky, goal.sky, share);
    liveSun.power = MathUtils.damp(liveSun.power, goal.power, speed, delta);
    liveSun.colour.lerp(goalColour.set(goal.colour), share);
}
