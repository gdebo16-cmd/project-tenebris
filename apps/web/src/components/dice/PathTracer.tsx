// Photo mode for the dice lab: a path tracer (three-gpu-pathtracer) that follows real light bounces, so glass, metal,
// soft shadows and reflections look photographic. It needs the scene to hold still: every frame adds one more
// "sample" to the picture and it gets cleaner, so it only runs while the dice are settled.
// Put it inside <Canvas>. While `enabled` is false the scene is drawn the normal (fast) way.
// Needs shaderShim.ts imported first (three 0.187 removed a shader piece this library still includes).
import { useEffect, useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { Matrix4 } from 'three';
import { WebGLPathTracer } from 'three-gpu-pathtracer';

type Props = {
    enabled: boolean;
    // false when something else draws the normal picture (an <EffectComposer>): then this only draws in photo mode
    drawWhenOff?: boolean;
    onSamples?: (samples: number) => void;   // how many samples the picture has so far (about every half second)
};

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

    // Turning it on: give the tracer the scene as it is now (where the dice landed)
    useEffect(() => {
        if (enabled) tracer.setScene(scene, camera);
    }, [enabled, tracer, scene, camera]);

    const lastCamera = useRef(new Matrix4());
    const frames = useRef(0);
    // Priority 1: this callback does the drawing (react-three-fiber stops its own drawing when a callback has priority)
    useFrame((state) => {
        if (!enabled) {
            if (drawWhenOff) state.gl.render(state.scene, state.camera);
            return;
        }
        // The camera moved (orbit controls): start the picture again from that view
        if (!lastCamera.current.equals(state.camera.matrixWorld)) {
            lastCamera.current.copy(state.camera.matrixWorld);
            tracer.updateCamera();
        }
        tracer.renderSample();
        if (onSamples && ++frames.current % 30 === 0) onSamples(Math.floor(tracer.samples));
    }, 1);

    return null;
}
