import { useMemo, useRef } from 'react';
import { MeshTransmissionMaterial, MeshReflectorMaterial, MeshPortalMaterial, MeshWobbleMaterial, MeshDistortMaterial, MeshRefractionMaterial, MeshDiscardMaterial } from '@react-three/drei';
import { CanvasTexture, SRGBColorSpace, Quaternion, Vector3, IcosahedronGeometry, BufferGeometry, TetrahedronGeometry, BoxGeometry, OctahedronGeometry, DodecahedronGeometry } from 'three';
import { useCssColor } from '../../hooks/useCssColor.ts';
import { RigidBody, ConvexHullCollider, type RapierRigidBody } from '@react-three/rapier';
import { ConvexGeometry } from 'three/examples/jsm/geometries/ConvexGeometry.js';
import { toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';



const TURN = Math.PI * 2;   

const EDGE_ROUND = 0.10;   

const SHAPES: Record<number, BufferGeometry> = {
    4: new TetrahedronGeometry(0.9),
    6: new BoxGeometry(1, 1, 1),
    8: new OctahedronGeometry(0.85),
    12: new DodecahedronGeometry(0.8),
    20: new IcosahedronGeometry(0.8),
};

type Face = { value: number; normal: Vector3; center: Vector3 };

function facesOf(shape: BufferGeometry): Face[] {
    const geometry = shape.index ? shape.toNonIndexed() : shape;   // the cube shares corners; this gives every triangle its own
    const corners = geometry.getAttribute('position');
    const groups: { normal: Vector3; centers: Vector3[] }[] = [];
    for (let i = 0; i < corners.count; i += 3) {
        const a = new Vector3().fromBufferAttribute(corners, i);
        const b = new Vector3().fromBufferAttribute(corners, i + 1);
        const c = new Vector3().fromBufferAttribute(corners, i + 2);
        const center = a.add(b).add(c).divideScalar(3);
        // the triangle's true facing direction: at right angles to two of its edges
        const normal = new Vector3().subVectors(b, a).cross(new Vector3().subVectors(c, a)).normalize();
        const same = groups.find((g) => g.normal.dot(normal) > 0.999);    // already have a face pointing this way?
        if (same) same.centers.push(center);
        else groups.push({ normal, centers: [center] });
    }
    // each group is one face: its middle is the average of its triangles' middles
    return groups.map((g, i) => ({
        value: i + 1,
        normal: g.normal,
        center: g.centers.reduce((sum, p) => sum.add(p), new Vector3()).divideScalar(g.centers.length),
    }));
}

// A face's number as a picture: a square texture with the number drawn in the middle (transparent around it).
// Plain textures work in the normal view and in photo mode (PathTracer.tsx); drei's <Text> font shader doesn't.
// 6 and 9 get a line under them on dice where they could be read upside down. One texture per number and colour.
const numberTextures = new Map<string, CanvasTexture>();
function numberTexture(value: number, color: string, underline: boolean): CanvasTexture {
    const key = `${value}|${color}|${underline}`;
    const cached = numberTextures.get(key);
    if (cached) return cached;
    const size = 128;
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = size;
    const pen = canvas.getContext('2d')!;
    pen.fillStyle = color;
    pen.font = `bold ${size * 0.62}px Georgia, serif`;
    pen.textAlign = 'center';
    pen.textBaseline = 'middle';
    pen.fillText(String(value), size / 2, size * 0.52);
    if (underline) pen.fillRect(size * 0.32, size * 0.84, size * 0.36, size * 0.06);
    const texture = new CanvasTexture(canvas);
    texture.colorSpace = SRGBColorSpace;
    texture.anisotropy = 4;
    numberTextures.set(key, texture);
    return texture;
}

// A die with rounded edges, for looks only (the physics keeps the sharp shape).
// Shrink the die, put a small ball on every corner, then shrink-wrap all the balls (a convex hull).
const roundedShapes = new Map<number, BufferGeometry>();   // built once per kind of die
function roundedShape(sides: number): BufferGeometry {
    const cached = roundedShapes.get(sides);
    if (cached) return cached;
    const shape = SHAPES[sides] ?? SHAPES[20];
    // how far the faces are from the middle; shrink so the balls bring the faces back to the same place
    const toFace = facesOf(shape)[0].center.length();
    const shrink = (toFace - EDGE_ROUND) / toFace;
    const ball = new IcosahedronGeometry(EDGE_ROUND, 1).getAttribute('position');
    const corners = shape.getAttribute('position');
    const points: Vector3[] = [];
    for (let i = 0; i < corners.count; i++) {
        const corner = new Vector3().fromBufferAttribute(corners, i).multiplyScalar(shrink);
        for (let j = 0; j < ball.count; j++) points.push(new Vector3().fromBufferAttribute(ball, j).add(corner));
    }
    // smooth light over the rounded parts, a crisp edge where they meet a flat face
    const rounded = toCreasedNormals(new ConvexGeometry(points), Math.PI / 6);
    roundedShapes.set(sides, rounded);
    return rounded;
}

// The dice the lab can roll (no d10 yet: it needs a hand-built shape)
const DICE = [4, 6, 8, 12, 20];

// One physics die: thrown from the right side of the tray, tumbles, and reports its top face when it settles.
// photo: photo mode is on (PathTracer.tsx). The path tracer only understands standard materials, so then the die
// is plain physical glass; the rest of the time drei's MeshTransmissionMaterial (the same glass, drawn live).
export function PhysicsDie({ sides, start, onLand, photo = false }: { sides: number; start: [number, number, number]; onLand: (value: number) => void; photo?: boolean }) {
    const diceColor = useCssColor('--dice-color', 'white');
    const numberColor = useCssColor('--dice-number', 'black');
    const shape = SHAPES[sides] ?? SHAPES[20];
    const faces = useMemo(() => facesOf(shape), [shape]);
    const tilt = useMemo(() => [Math.random() * TURN, Math.random() * TURN, Math.random() * TURN] as [number, number, number], []);
    const throwSpeed = useMemo(() => [-6 - Math.random() * 3, 2, Math.random() * 4 - 2] as [number, number, number], []);
    const spin = useMemo(() => [Math.random() * 20 - 10, Math.random() * 20 - 10, Math.random() * 20 - 10] as [number, number, number], []);
    const fontSize = sides <= 6 ? 0.35 : sides <= 12 ? 0.24 : 0.18;

    const body = useRef<RapierRigidBody>(null);

    // called when the die settles: find the face pointing most upward
    function readTop() {
        const r = body.current!.rotation();                    // how the die ended up turned
        const turn = new Quaternion(r.x, r.y, r.z, r.w);
        let top = faces[0];
        let bestUp = -Infinity;
        for (const face of faces) {
            const up = face.normal.clone().applyQuaternion(turn).y;   // how much this face points up now
            if (up > bestUp) { bestUp = up; top = face; }
        }
        onLand(top.value);
    }

    return (
        <RigidBody ref={body} onSleep={readTop} colliders={false} position={start} rotation={tilt}
            linearVelocity={throwSpeed} angularVelocity={spin} restitution={0.3} friction={0.7}>
            <ConvexHullCollider args={[shape.attributes.position.array as Float32Array]} />
            <mesh geometry={roundedShape(sides)} castShadow>
                
                {faces.map((face) => (
                    <mesh key={face.value} position={face.center.clone().multiplyScalar(1.01)}
                        quaternion={new Quaternion().setFromUnitVectors(new Vector3(0, 0, 1), face.normal)}>
                        <planeGeometry args={[fontSize * 1.6, fontSize * 1.6]} />
                        <meshPhysicalMaterial map={numberTexture(face.value, numberColor, sides >= 8 && (face.value === 6 || face.value === 9))}
                            alphaTest={0.5} roughness={0.8} clearcoat={1} clearcoatRoughness={0.08} />
                    </mesh>
                ))}
                {photo ? (
                    // photo mode: real glass for the path tracer (it only understands standard materials)
                    <meshPhysicalMaterial color="#ffffff" metalness={0} roughness={0.05}
                        transmission={1} thickness={1} ior={1.5}
                        attenuationColor={diceColor} attenuationDistance={0.8}
                        clearcoat={1} clearcoatRoughness={0.05} />
                ) : (
                    // live: the same glass, but it shows the real table and dice behind it, bent and tinted, with a
                    // touch of rainbow at the edges. transmissionSampler: all dice share three's one "what's behind"
                    // picture instead of each die drawing the scene again (cheap enough for a whole handful of dice).
                    <MeshTransmissionMaterial transmissionSampler color={diceColor} roughness={0.05}
                        thickness={1} ior={1.5} attenuationColor={diceColor} attenuationDistance={1.8}
                        chromaticAberration={0.04} anisotropicBlur={0.1} distortion={0}
                        clearcoat={1} clearcoatRoughness={0.05} />
                )}
                </mesh>
        </RigidBody>
    );
}
