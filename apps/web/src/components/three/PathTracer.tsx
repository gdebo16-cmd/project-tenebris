// Photo mode: a path tracer (three-gpu-pathtracer) that follows real light bounces, so glass, metal, soft shadows and
// reflections look photographic. Used by the dice lab and the board (Ultra graphics). It needs the scene to hold still:
// every frame adds one more "sample" to the picture and it gets cleaner.
// Put it inside <Canvas>. While `enabled` is false the scene is drawn the normal (fast) way.
// Needs shaderShim.ts imported first (three 0.187 removed a shader piece this library still includes).
import { useEffect, useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Matrix4, type Mesh, type Object3D } from 'three';
import { WebGLPathTracer } from 'three-gpu-pathtracer';

type Props = {
    enabled: boolean;
    // false when something else draws the normal picture (an <EffectComposer>): then this only draws in photo mode
    drawWhenOff?: boolean;
    onSamples?: (samples: number) => void;   // how many samples the picture has so far (about every half second)
};

// The path tracer only understands standard materials. A mesh with a hand-written shader (a sky dome, fog sheets) would
// come out as a plain white shape, so it is left out of the photo. Points and lines are left out by the tracer itself.
function cannotTrace(object: Object3D): boolean {
    const mesh = object as Mesh;
    if (!mesh.isMesh) return false;
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    return materials.some((m) => m && (m.type === 'ShaderMaterial' || m.type === 'RawShaderMaterial'));
}

export function PathTracer({ enabled, drawWhenOff = true, onSamples }: Props) {
    const { gl, scene, camera } = useThree();
    const tracer = useMemo(() => {
        const t = new WebGLPathTracer(gl);
        t.tiles.set(2, 2);       // draw each sample in 4 pieces, so the page stays smooth
        t.minSamples = 3;        // show the traced picture once it has 3 samples (until then, the normal one)
        t.fadeDuration = 400;    // fade from the normal picture to the traced one (ms)
        t.bounces = 6;           // how many times light may bounce
        return t;
    }, [gl]);
    useEffect(() => () => tracer.dispose(), [tracer]);

    // Turning it on: give the tracer the scene as it is now. What it can't draw is hidden while it copies the scene,
    // then shown again (the tracer keeps its own copy).
    useEffect(() => {
        if (!enabled) return;
        const hidden: Object3D[] = [];
        scene.traverseVisible((o) => { if (cannotTrace(o)) hidden.push(o); });
        for (const o of hidden) o.visible = false;
        tracer.setScene(scene, camera);
        for (const o of hidden) o.visible = true;
    }, [enabled, tracer, scene, camera]);

    const lastCamera = useRef(new Matrix4());
    const frames = useRef(0);
    // Priority 1: this callback does the drawing (react-three-fiber stops its own drawing when a callback has priority)
    useFrame((state) => {
        if (!enabled) {
            if (drawWhenOff) state.gl.render(state.scene, state.camera);
            return;
        }
        // The camera moved: start the picture again from that view
        if (!lastCamera.current.equals(state.camera.matrixWorld)) {
            lastCamera.current.copy(state.camera.matrixWorld);
            tracer.updateCamera();
        }
        tracer.renderSample();
        if (onSamples && ++frames.current % 30 === 0) onSamples(Math.floor(tracer.samples));
    }, 1);

    return null;
}
