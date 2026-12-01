// three's shading language (TSL), plus one name three-vrm still asks for.
// three r177 deprecated `transformedNormalView` ("Use normalView instead", its own warning) and later removed it;
// three-vrm 3.5.5 and 3.6.0 (the newest, November 2026) still import it for MToon on WebGPU. This gives it back
// as what three says it became. Remove this file, and point the import map at three.tsl.js, once three-vrm no
// longer needs the old name.
export * from './three/build/three.tsl.js';
export { normalView as transformedNormalView } from './three/build/three.tsl.js';
