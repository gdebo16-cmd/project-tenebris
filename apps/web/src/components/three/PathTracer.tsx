// Photo mode: a path tracer (three-gpu-pathtracer) that follows real light bounces, so glass, metal, soft shadows and
// reflections look photographic. Used by the dice lab and the board (Ultra graphics). It needs the scene to hold still:
// every frame adds one more "sample" to the picture and it gets cleaner.
// Put it inside <Canvas>. While `enabled` is false the scene is drawn the normal (fast) way.
// Needs shaderShim.ts imported first (three 0.187 removed a shader piece this library still includes).
import { useEffect, useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { BufferAttribute, Matrix4, Mesh, type BufferGeometry, type InstancedMesh, type Material, type Object3D, type Texture } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { WebGLPathTracer } from 'three-gpu-pathtracer';

type Props = {
    enabled: boolean;
    // false when something else draws the normal picture (an <EffectComposer>): then this only draws in photo mode
    drawWhenOff?: boolean;
    onSamples?: (samples: number) => void;   // how many samples the picture has so far (about every half second)
    environment?: Texture | null;      // the sky light for the photo only (the board's photoSky); none = the scene's own
    bounces?: number;                  // how many times light may bounce (fewer = faster; default 6)
    screenResolution?: boolean;        // trace at the screen's normal resolution, not the canvas's sharper one (faster)
};

// The path tracer only understands standard materials. A mesh with a hand-written shader (a sky dome, fog sheets) would
// come out as a plain white shape, so it is left out of the photo. So is anything that is never seen: an invisible
// sheet for picking hexes with the mouse (opacity 0) would otherwise become a black lid over the whole board.
// Points and lines are left out by the tracer itself.
function cannotTrace(object: Object3D): boolean {
    const mesh = object as Mesh;
    if (!mesh.isMesh) return false;
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    return materials.some((m) => m && (m.type === 'ShaderMaterial' || m.type === 'RawShaderMaterial'
        || !m.visible || (m.transparent && m.opacity < 0.01)));
}

// This path tracer misreads instanced meshes (one mesh drawn many times: trees, tiles, rocks): they came out as
// something that blocks every ray, so the whole photo was black. For the photo, each one is copied into an ordinary
// mesh with every instance placed where it stands (and its own colour, if instances have one).
function plainCopy(instanced: InstancedMesh): Mesh | null {
    const count = instanced.count;
    if (count === 0) return null;
    const parts: BufferGeometry[] = [];
    const place = new Matrix4();
    for (let i = 0; i < count; i++) {
        instanced.getMatrixAt(i, place);
        const part = instanced.geometry.clone().applyMatrix4(place);
        if (instanced.instanceColor) {
            const r = instanced.instanceColor.getX(i), g = instanced.instanceColor.getY(i), b = instanced.instanceColor.getZ(i);
            const n = part.getAttribute('position').count;
            const colours = new Float32Array(n * 3);
            for (let v = 0; v < n; v++) { colours[v * 3] = r; colours[v * 3 + 1] = g; colours[v * 3 + 2] = b; }
            part.setAttribute('color', new BufferAttribute(colours, 3));
        }
        parts.push(part);
    }
    const merged = mergeGeometries(parts);
    for (const part of parts) part.dispose();
    if (!merged) return null;
    let material = instanced.material as Material | Material[];
    if (instanced.instanceColor && !Array.isArray(material)) {
        material = material.clone();
        (material as Material & { vertexColors: boolean }).vertexColors = true;
    }
    const copy = new Mesh(merged, material);
    copy.matrixAutoUpdate = false;
    copy.matrix.copy(instanced.matrixWorld);       // added to the scene's root: the same place in the world
    return copy;
}

// Has the camera really moved (more than rounding noise) since the last picture?
function cameraMoved(before: Matrix4, now: Matrix4): boolean {
    let diff = 0;
    for (let i = 0; i < 16; i++) diff += Math.abs(before.elements[i] - now.elements[i]);
    return diff > 1e-4;
}

export function PathTracer({ enabled, drawWhenOff = true, onSamples, environment = null, bounces = 6, screenResolution = false }: Props) {
    const { gl, scene, camera } = useThree();
    const tracer = useMemo(() => {
        const t = new WebGLPathTracer(gl);
        t.tiles.set(2, 2);       // draw each sample in 4 pieces, so the page stays smooth
        t.minSamples = 3;        // show the traced picture once it has 3 samples (until then, the normal one)
        t.fadeDuration = 400;    // fade from the normal picture to the traced one (ms)
        return t;
    }, [gl]);
    useEffect(() => () => tracer.dispose(), [tracer]);
    // Only when they change: setting either one restarts the picture, even to the same value
    useEffect(() => { tracer.bounces = bounces; }, [tracer, bounces]);
    useEffect(() => { tracer.renderScale = screenResolution ? 1 / gl.getPixelRatio() : 1; }, [tracer, gl, screenResolution]);

    // Turning it on: give the tracer the scene as it is now. What it can't draw is hidden while it copies the scene,
    // then shown again (the tracer keeps its own copy).
    useEffect(() => {
        if (!enabled) return;
        const hidden: Object3D[] = [];
        const instanced: InstancedMesh[] = [];
        scene.traverseVisible((o) => {
            if (cannotTrace(o)) hidden.push(o);
            else if ((o as InstancedMesh).isInstancedMesh) instanced.push(o as InstancedMesh);
        });
        // instanced meshes: traced as plain copies (see plainCopy), the originals hidden meanwhile
        const copies = instanced.map(plainCopy).filter((m): m is Mesh => m !== null);
        for (const o of [...hidden, ...instanced]) o.visible = false;
        for (const c of copies) scene.add(c);
        // the photo's own sky light, if there is one: only while the tracer copies the scene (it keeps its own copy)
        const before = scene.environment;
        if (environment) scene.environment = environment;
        try {
            tracer.setScene(scene, camera);
        } finally {
            scene.environment = before;
            for (const c of copies) { scene.remove(c); c.geometry.dispose(); }
            for (const o of [...hidden, ...instanced]) o.visible = true;
        }
    }, [enabled, tracer, scene, camera, environment]);

    const lastCamera = useRef(new Matrix4());
    const frames = useRef(0);
    // Priority 1: this callback does the drawing (react-three-fiber stops its own drawing when a callback has priority)
    useFrame((state) => {
        if (!enabled) {
            if (drawWhenOff) state.gl.render(state.scene, state.camera);
            return;
        }
        // The camera moved: start the picture again from that view. Camera controls recompute the camera every frame,
        // so tiny rounding differences don't count, only a real move does (else the picture restarts every frame).
        if (cameraMoved(lastCamera.current, state.camera.matrixWorld)) {
            lastCamera.current.copy(state.camera.matrixWorld);
            tracer.updateCamera();
        }
        tracer.renderSample();
        if (onSamples && ++frames.current % 30 === 0) onSamples(Math.floor(tracer.samples));
    }, 1);

    return null;
}
