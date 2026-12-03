// Photo mode's sky light (board-ultra): a soft 360° sky made from the mood's own colours, so the path-traced photo is lit
// the way the live board looks. The live board is lit by one blurred lamp panel (Lights in Tune.tsx); a path tracer
// sees that lamp as a small light, so the photo started almost black and took ages to clear. A whole sky lights every
// spot from everywhere, like the blurred lamp does live, and the photo develops much faster.
// Up: the mood's sky colour, fading to its horizon colour at eye level; below the horizon, a dim ground colour.
// The sun stays a separate light (Sun in Tune.tsx).
import { Color, DataTexture, EquirectangularReflectionMapping, FloatType, LinearFilter, RGBAFormat } from 'three'

const WIDTH = 64;     // the sky only changes from top to bottom, so it needs few columns
const HEIGHT = 128;

export type PhotoSkyColours = { sky: string; horizon: string; ground: string };

export function photoSky({ sky, horizon, ground }: PhotoSkyColours, power: number): DataTexture {
    const top = new Color(sky), middle = new Color(horizon), below = new Color(ground).multiplyScalar(0.35);
    const data = new Float32Array(WIDTH * HEIGHT * 4);
    const c = new Color();
    for (let y = 0; y < HEIGHT; y++) {
        const up = ((y + 0.5) / HEIGHT) * Math.PI - Math.PI / 2;      // row 0 looks straight down, the last row straight up
        if (up >= 0) c.copy(middle).lerp(top, Math.sqrt(Math.sin(up)));
        else c.copy(middle).lerp(below, Math.min(1, -up * 4));         // the ground darkens quickly below the horizon
        for (let x = 0; x < WIDTH; x++) {
            const i = (y * WIDTH + x) * 4;
            data[i] = c.r * power; data[i + 1] = c.g * power; data[i + 2] = c.b * power; data[i + 3] = 1;
        }
    }
    const texture = new DataTexture(data, WIDTH, HEIGHT, RGBAFormat, FloatType);
    texture.mapping = EquirectangularReflectionMapping;
    texture.magFilter = texture.minFilter = LinearFilter;
    texture.needsUpdate = true;
    return texture;
}
