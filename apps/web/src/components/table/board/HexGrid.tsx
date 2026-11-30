// T4: the hex grid as thin lines drawn by one ground shader (not as line objects).
// Uses the same flat-top hex sizes as @tenebris/rules. The DM can set it to on, faint or off;
// when it's off the sheet is not drawn, so moving, Measure and shapes are unchanged.
// Clicks go through the lines (raycast is off). The lines use a standard material so the
// scene's light can tint them; colours and thickness come from Lighting.css.
import { useEffect, useMemo } from 'react'
import {
    DataTexture,
    RGBAFormat,
    UnsignedByteType,
    NearestFilter,
    MeshStandardMaterial,
    PlaneGeometry,
    DoubleSide,
} from 'three'
import { boardHexes, hexKey, type GridMode } from '@tenebris/rules/board'
import { HEIGHT_STEP, sheetOf, type BoardFrame } from './ground/hexMath.ts'
import { css, num } from './lighting/BoardWorld.tsx'

function gridLook() {
    return {
        color: css('--grid-color', '#6b5236'),
        emissive: css('--grid-emissive', '#382410'),
        emissiveIntensity: num('--grid-emissive-intensity', 0.45),
        roughness: num('--grid-roughness', 0.75),
        edgeInner: num('--grid-edge-inner', 0.91),
        edgeOuter: num('--grid-edge-outer', 1.035),
        opacity: {
            on: num('--grid-opacity-on', 0.85),
            faint: num('--grid-opacity-faint', 0.35),
            off: num('--grid-opacity-off', 0),
        },
    };
}

const GRID_LIFT = 0.102;

function buildHeightData(frame: BoardFrame, heights: Record<string, number>) {
    const radius = frame.reach;
    const offset = radius + 1, size = 2 * radius + 3;
    const data = new Uint8Array(size * size * 4);
    for (const hex of boardHexes(frame.board)) {             // only these hexes get lines, so the grid has the board's shape
        const i = ((hex.r + offset) * size + (hex.q + offset)) * 4;
        data[i] = 255;                                                    // this hex is on the board
        data[i + 3] = Math.max(0, Math.min(6, heights[hexKey(hex)] ?? 0)) * 40;
    }
    const texture = new DataTexture(data, size, size, RGBAFormat, UnsignedByteType);
    texture.magFilter = texture.minFilter = NearestFilter;
    texture.needsUpdate = true;
    return { texture, offset, size };
}

const SHARED_HEX_GLSL = /* glsl */ `
uniform sampler2D uHexData;
uniform float uHexOffset;
uniform float uHexSize;
varying vec2 vWorld;
const float HSQRT3 = 1.7320508;

vec2 hexCentre(vec2 qr) { return vec2(1.5 * qr.x, HSQRT3 * (qr.y + qr.x * 0.5)); }
vec2 hexOfPoint(vec2 p) {
    float q = (2.0 / 3.0) * p.x;
    float r = p.y / HSQRT3 - p.x / 3.0;
    float s = -q - r;
    float rq = floor(q + 0.5), rr = floor(r + 0.5), rs = floor(s + 0.5);
    float dq = abs(rq - q), dr = abs(rr - r), ds = abs(rs - s);
    if (dq > dr && dq > ds) rq = -rr - rs; else if (dr > ds) rr = -rq - rs;
    return vec2(rq, rr);
}
vec4 hexPixel(vec2 qr) { return texture2D(uHexData, (qr + uHexOffset + 0.5) / uHexSize) * 255.0; }
`;

export function HexGrid({ frame, heights, mode }: { frame: BoardFrame; heights: Record<string, number>; mode: GridMode }) {
    const radius = frame.reach;
    const hexData = useMemo(() => buildHeightData(frame, heights), [frame, heights]);
    useEffect(() => () => hexData.texture.dispose(), [hexData]);
    const look = gridLook();

    const { material, uniforms } = useMemo(() => {
        const u = {
            uHexData: { value: null as DataTexture | null },
            uHexOffset: { value: 0 },
            uHexSize: { value: 1 },
            uHeightStep: { value: HEIGHT_STEP },
            uLift: { value: GRID_LIFT },
            uRimApothem: { value: 1 },
            uOpacity: { value: 0.85 },
            uEdgeInner: { value: 0.91 },
            uEdgeOuter: { value: 1.035 },
        };

        const mat = new MeshStandardMaterial({
            color: look.color,
            emissive: look.emissive,
            emissiveIntensity: look.emissiveIntensity,
            roughness: look.roughness,
            metalness: 0.0,
            transparent: true,
            depthWrite: false,
            side: DoubleSide,
        });

        mat.onBeforeCompile = (shader) => {
            Object.assign(shader.uniforms, u);

            // 1. Inject vertex helpers & height displacement
            shader.vertexShader = shader.vertexShader
                .replace(
                    '#include <common>',
                    `#include <common>
                    uniform float uHeightStep;
                    uniform float uLift;
                    ${SHARED_HEX_GLSL}
                    const vec2 HEX_STEPS[7] = vec2[7](
                        vec2(0.0), vec2(1.0, 0.0), vec2(1.0, -1.0), vec2(0.0, -1.0),
                        vec2(-1.0, 0.0), vec2(-1.0, 1.0), vec2(0.0, 1.0)
                    );
                    float groundY(vec2 p) {
                        vec2 c = hexOfPoint(p);
                        float sum = 0.0, total = 0.0;
                        for (int i = 0; i < 7; i++) {
                            vec2 qr = c + HEX_STEPS[i];
                            vec2 dlt = p - hexCentre(qr);
                            float w = clamp(1.0 - length(dlt) / HSQRT3, 0.0, 1.0);
                            w = w * w;
                            if (w <= 0.0) continue;
                            sum += w * (hexPixel(qr).a / 40.0 * uHeightStep);
                            total += w;
                        }
                        return sum / max(total, 1e-4);
                    }`
                )
                .replace(
                    '#include <begin_vertex>',
                    `#include <begin_vertex>
                    transformed.y = groundY(transformed.xz) + uLift;
                    vWorld = transformed.xz;`
                );

            // 2. Inject fragment hex-line cutout before lighting is applied
            shader.fragmentShader = shader.fragmentShader
                .replace(
                    '#include <common>',
                    `#include <common>
                    uniform float uRimApothem;
                    uniform float uOpacity;
                    uniform float uEdgeInner;
                    uniform float uEdgeOuter;
                    ${SHARED_HEX_GLSL}`
                )
                .replace(
                    '#include <color_fragment>',
                    `#include <color_fragment>
                    vec2 p = vWorld;
                    vec2 rimP = abs(p);
                    if (max(rimP.x, dot(rimP, vec2(0.5, 0.8660254))) > uRimApothem) discard;
                    vec2 qr = hexOfPoint(p);
                    if (hexPixel(qr).r < 128.0) discard;
                    vec2 local = p - hexCentre(qr);
                    float edge = max(
                        max(abs(dot(local, vec2(0.8660254, 0.5))), abs(local.y)),
                        abs(dot(local, vec2(-0.8660254, 0.5)))
                    ) / 0.8660254;
                    float line = smoothstep(uEdgeInner, uEdgeInner + 0.06, edge) * (1.0 - smoothstep(1.0, uEdgeOuter, edge));
                    if (line < 0.01) discard;
                    diffuseColor.a *= line * uOpacity;`
                );
        };

        // Ensure shader caches uniquely if multiple modified materials exist
        mat.customProgramCacheKey = () => 'hex-grid-standard';

        return { material: mat, uniforms: u };
    }, []);

    useEffect(() => () => material.dispose(), [material]);

    material.color.set(look.color);
    material.emissive.set(look.emissive);
    material.emissiveIntensity = look.emissiveIntensity;
    material.roughness = look.roughness;
    uniforms.uHexData.value = hexData.texture;
    uniforms.uHexOffset.value = hexData.offset;
    uniforms.uHexSize.value = hexData.size;
    uniforms.uRimApothem.value = (radius * Math.sqrt(3) + 1.3) * 0.8660254;
    uniforms.uOpacity.value = look.opacity[mode];
    uniforms.uEdgeInner.value = look.edgeInner;
    uniforms.uEdgeOuter.value = look.edgeOuter;

    const sheet = useMemo(() => {
        const { x, z, width, depth } = sheetOf(frame);
        const g = new PlaneGeometry(width, depth, Math.ceil(width * 3), Math.ceil(depth * 3));
        g.rotateX(-Math.PI / 2);
        g.translate(x, 0, z);                               // its positions are world positions (the shader reads them)
        return g;
    }, [frame]);
    useEffect(() => () => sheet.dispose(), [sheet]);

    if (mode === 'off') return null;
    return <mesh geometry={sheet} material={material} receiveShadow frustumCulled={false} raycast={() => null} />;
}
