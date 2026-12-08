import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {useMemo} from 'react';
import {useVideoConfig} from 'remotion';
import * as THREE from 'three';
import {yumusak} from './yardim';

// Enlem/boylamı küre yüzeyindeki yöne çevirir (three.js SphereGeometry eşlemesiyle uyumlu)
const yon = (lat: number, lon: number) => {
  const phi = ((lon + 180) * Math.PI) / 180;
  const la = (lat * Math.PI) / 180;
  return new THREE.Vector3(-Math.cos(phi) * Math.cos(la), Math.sin(la), Math.sin(phi) * Math.cos(la));
};

const atmosferShader = {
  uniforms: {renk: {value: new THREE.Color('#5aa8ff')}},
  vertexShader: `
    varying vec3 vNormal;
    void main() {
      vNormal = normalize(normalMatrix * normal);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }`,
  fragmentShader: `
    uniform vec3 renk;
    varying vec3 vNormal;
    void main() {
      float y = pow(0.72 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 3.0);
      gl_FragColor = vec4(renk, 1.0) * y * 1.6;
    }`,
};

const Yildizlar: React.FC = () => {
  const geo = useMemo(() => {
    let tohum = 7;
    const rnd = () => ((tohum = (tohum * 16807) % 2147483647) / 2147483647);
    const n = 1800;
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const v = new THREE.Vector3(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1).normalize().multiplyScalar(60);
      pos.set([v.x, v.y, v.z], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    return g;
  }, []);
  return (
    <points geometry={geo}>
      <pointsMaterial color="#ffffff" size={1.6} sizeAttenuation={false} transparent opacity={0.85} />
    </points>
  );
};

const Kamera: React.FC<{lat: number; lon: number; mesafe: number}> = ({lat, lon, mesafe}) => {
  const {camera} = useThree();
  const p = yon(lat, lon).multiplyScalar(mesafe);
  camera.position.copy(p);
  camera.lookAt(0, 0, 0);
  const c = camera as THREE.PerspectiveCamera;
  c.near = 0.01;
  c.far = 200;
  c.updateProjectionMatrix();
  return null;
};

/**
 * Uzayda dönen dünya küresi.
 * ilerleme 0 -> 1: uzaktan hedef bölgeye doğru yaklaşma (ters=true ise uzaklaşma).
 */
export const Kure: React.FC<{doku: THREE.Texture; hedefLat: number; hedefLon: number; ilerleme: number}> = ({doku, hedefLat, hedefLon, ilerleme}) => {
  const {width, height} = useVideoConfig();
  const t = yumusak(Math.min(1, Math.max(0, ilerleme)));
  const lon = hedefLon - 75 * (1 - t);
  const lat = hedefLat * t + 12 * (1 - t);
  const mesafe = 4.2 - 2.75 * t;
  const isik = useMemo(() => yon(30, hedefLon - 40).multiplyScalar(10), [hedefLon]);
  return (
    <ThreeCanvas width={width} height={height} camera={{fov: 36, position: [0, 0, 4]}}
      gl={{antialias: true, alpha: false, preserveDrawingBuffer: true}}>
      <color attach="background" args={['#03030c']} />
      <Kamera lat={lat} lon={lon} mesafe={mesafe} />
      <Yildizlar />
      <ambientLight intensity={0.55} />
      <directionalLight position={[isik.x, isik.y, isik.z]} intensity={2.4} />
      <mesh>
        <sphereGeometry args={[1, 96, 64]} />
        <meshPhongMaterial map={doku} shininess={14} specular={new THREE.Color('#223355')} />
      </mesh>
      <mesh scale={1.17}>
        <sphereGeometry args={[1, 64, 48]} />
        <shaderMaterial args={[atmosferShader]} side={THREE.BackSide} blending={THREE.AdditiveBlending} transparent depthWrite={false} />
      </mesh>
    </ThreeCanvas>
  );
};
