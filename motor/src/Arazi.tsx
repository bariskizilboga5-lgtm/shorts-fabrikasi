import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {useEffect, useMemo} from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import * as THREE from 'three';
import type {KameraKare, Pin, VideoProps} from './tipler';
import {FONT, kameraHesapla, yay} from './yardim';

export const SIS_RENGI = '#1d1638';

const Kamera: React.FC<{k: KameraKare}> = ({k}) => {
  const {camera} = useThree();
  const egim = (k.egim * Math.PI) / 180;
  const yon = (k.yon * Math.PI) / 180;
  const yatay = k.mesafe * Math.cos(egim);
  camera.position.set(k.x + Math.sin(yon) * yatay, k.h + k.mesafe * Math.sin(egim), k.y + Math.cos(yon) * yatay);
  camera.lookAt(k.x, k.h, k.y);
  const p = camera as THREE.PerspectiveCamera;
  p.near = Math.max(0.05, k.mesafe / 200);
  p.far = k.mesafe * 12 + 200;
  p.updateProjectionMatrix();
  return null;
};

const Sis: React.FC<{mesafe: number}> = ({mesafe}) => {
  const {scene} = useThree();
  useEffect(() => {
    scene.fog = new THREE.Fog(SIS_RENGI, mesafe * 1.4, mesafe * 4.5);
  }, [scene, mesafe]);
  if (scene.fog instanceof THREE.Fog) {
    scene.fog.near = mesafe * 1.3;
    scene.fog.far = mesafe * 4.2 + 30;
  }
  return null;
};

const Zemin: React.FC<{dem: Uint16Array; doku: THREE.Texture; a: VideoProps['arazi']}> = ({dem, doku, a}) => {
  const geo = useMemo(() => {
    const w = a.meshW + 1;
    const h = a.meshH + 1;
    const pos = new Float32Array(w * h * 3);
    const uv = new Float32Array(w * h * 2);
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) {
        const n = j * w + i;
        pos[n * 3] = (i / a.meshW - 0.5) * a.sahneW;
        pos[n * 3 + 1] = dem[n] * a.olcek;
        pos[n * 3 + 2] = (j / a.meshH - 0.5) * a.sahneH;
        uv[n * 2] = i / a.meshW;
        uv[n * 2 + 1] = 1 - j / a.meshH;
      }
    }
    const idx = new Uint32Array(a.meshW * a.meshH * 6);
    let k = 0;
    for (let j = 0; j < a.meshH; j++) {
      for (let i = 0; i < a.meshW; i++) {
        const p = j * w + i;
        idx.set([p, p + w, p + 1, p + 1, p + w, p + w + 1], k);
        k += 6;
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    g.computeVertexNormals();
    return g;
  }, [dem, a]);
  // haritanın dışında kalan alan için büyük koyu deniz düzlemi
  return (
    <>
      <mesh geometry={geo}>
        <meshLambertMaterial map={doku} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}>
        <planeGeometry args={[a.sahneW * 6, a.sahneH * 8]} />
        <meshBasicMaterial color="#0a1226" />
      </mesh>
    </>
  );
};

const etiketDokusu = (metin: string, vurgu: string) => {
  const c = document.createElement('canvas');
  const ctx = c.getContext('2d')!;
  const font = `800 52px ${FONT}`;
  ctx.font = font;
  const w = Math.ceil(ctx.measureText(metin).width) + 80;
  c.width = w;
  c.height = 96;
  ctx.font = font;
  ctx.fillStyle = vurgu;
  ctx.beginPath();
  ctx.roundRect(4, 4, w - 8, 88, 44);
  ctx.fill();
  ctx.fillStyle = '#121212';
  ctx.textBaseline = 'middle';
  ctx.fillText(metin, 40, 50);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return {t, oran: w / 96};
};

const Isaret: React.FC<{p: Pin; f: number; fps: number; olcek: number; vurgu: string}> = ({p, f, fps, olcek, vurgu}) => {
  const yerel = f - p.bas;
  const buyu = yay(yerel, fps, 0, 140, 12);
  const kaybol = Math.max(0, Math.min(1, (p.bit - f) / 8));
  const s = buyu * kaybol;
  const nabiz = (yerel % 40) / 40;
  const boy = 1.9 * olcek;
  const etiket = useMemo(() => (p.etiket ? etiketDokusu(p.etiket, vurgu) : null), [p.etiket, vurgu]);
  if (s <= 0.001) return null;
  return (
    <group position={[p.x, p.h, p.y]}>
      <mesh position={[0, (boy * s) / 2, 0]}>
        <cylinderGeometry args={[0.035 * olcek, 0.035 * olcek, boy * s, 12]} />
        <meshBasicMaterial color={vurgu} fog={false} />
      </mesh>
      <mesh position={[0, boy * s, 0]} scale={s}>
        <sphereGeometry args={[0.16 * olcek, 24, 16]} />
        <meshBasicMaterial color="#ffffff" fog={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]} scale={(0.4 + nabiz * 1.6) * olcek * s}>
        <ringGeometry args={[0.8, 1, 48]} />
        <meshBasicMaterial color={vurgu} transparent opacity={(1 - nabiz) * 0.9} fog={false} side={THREE.DoubleSide} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]} scale={0.45 * olcek * s}>
        <ringGeometry args={[0.75, 1, 48]} />
        <meshBasicMaterial color="#ffffff" transparent opacity={0.9} fog={false} side={THREE.DoubleSide} />
      </mesh>
      {etiket ? (
        <sprite position={[0, boy * s + 0.55 * olcek, 0]} scale={[0.07 * etiket.oran * s, 0.07 * s, 1]}>
          <spriteMaterial map={etiket.t} sizeAttenuation={false} fog={false} depthTest={false} transparent />
        </sprite>
      ) : null}
    </group>
  );
};

export const Arazi3D: React.FC<{props: VideoProps; dem: Uint16Array; doku: THREE.Texture}> = ({props, dem, doku}) => {
  const f = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const k = kameraHesapla(f, props.kamera);
  const pinOlcek = Math.max(0.6, Math.min(8, k.mesafe / 10));
  return (
    <ThreeCanvas width={width} height={height} camera={{fov: 38, position: [0, 50, 50]}}
      gl={{antialias: true, alpha: true, preserveDrawingBuffer: true}}>
      <Kamera k={k} />
      <Sis mesafe={k.mesafe} />
      <ambientLight intensity={1.6} />
      <directionalLight position={[-40, 30, -30]} intensity={1.5} />
      <Zemin dem={dem} doku={doku} a={props.arazi} />
      {props.pinler
        .filter((p) => f >= p.bas && f < p.bit)
        .map((p, i) => (
          <Isaret key={i} p={p} f={f} fps={fps} olcek={pinOlcek} vurgu={props.tema.vurgu} />
        ))}
    </ThreeCanvas>
  );
};
