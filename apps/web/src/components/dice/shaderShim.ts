// three 0.187 removed one of its shader pieces, "cube_uv_reflection_fragment". Two libraries the dice lab uses still
// #include it in their shaders, though neither calls anything from it: drei's MeshRefractionMaterial (the gem
// dice) and three-gpu-pathtracer (photo mode). A missing piece stops the shader compiling, so we put back an EMPTY
// one. Import this file once, before anything is drawn (DiceLab.tsx does). Delete it when both libraries update.
import { ShaderChunk } from 'three';

const chunks = ShaderChunk as unknown as Record<string, string>;
chunks.cube_uv_reflection_fragment ??= '';
