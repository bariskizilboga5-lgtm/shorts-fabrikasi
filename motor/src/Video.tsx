import {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import * as THREE from 'three';
import {Arazi3D, SIS_RENGI} from './Arazi';
import {Altyazilar, Atmosfer, Baslik, EfsaneKarti, Flas, Kapanis, SiraKarti, SoruKarti, UstBar} from './arayuz/Katmanlar';
import type {VideoProps} from './tipler';

const useVeri = (is: string) => {
  const [veri, setVeri] = useState<{dem: Uint16Array; doku: THREE.Texture} | null>(null);
  const [tutamak] = useState(() => delayRender('arazi ve fontlar yükleniyor', {timeoutInMilliseconds: 120000}));
  useEffect(() => {
    const dem = fetch(staticFile(`${is}/dem.bin`)).then((r) => r.arrayBuffer()).then((b) => new Uint16Array(b));
    const doku = new Promise<THREE.Texture>((coz, red) =>
      new THREE.TextureLoader().load(staticFile(`${is}/doku.jpg`), (t) => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = 8;
        t.generateMipmaps = true;
        t.minFilter = THREE.LinearMipmapLinearFilter;
        coz(t);
      }, undefined, red));
    const fontlar = Promise.all(['600', '800', '900'].map((w) => document.fonts.load(`${w} 40px Montserrat`, 'ğüşıöçİĞ')));
    Promise.all([dem, doku, fontlar]).then(([d, t]) => {
      setVeri({dem: d, doku: t});
      continueRender(tutamak);
    });
  }, [is, tutamak]);
  return veri;
};

export const Video: React.FC<VideoProps> = (p) => {
  const f = useCurrentFrame();
  const veri = useVeri(p.is);
  const aktif = p.sahneler.find((s) => f >= s.bas && f < s.bit) ?? p.sahneler[p.sahneler.length - 1];
  const vurgu = p.tema.vurgu;

  // ekran sarsıntısı
  let sx = 0;
  let sy = 0;
  for (const k of p.sarsintilar) {
    const y = f - k;
    if (y >= 0 && y < 14) {
      const a = 22 * Math.pow(1 - y / 14, 2);
      sx += Math.sin(y * 2.7) * a;
      sy += Math.cos(y * 3.3) * a;
    }
  }
  const flaslar = [
    ...p.sahneler.filter((s) => s.tur === 'baslik').map((s) => s.bas + 4),
    ...p.sahneler.flatMap((s) => (s.tur === 'efsane' ? [s.kararKare] : s.tur === 'soru' ? [s.cevapKare] : [])),
  ];

  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, #05040c 0%, ${SIS_RENGI} 55%, #0b0a1c 100%)`}}>
      <AbsoluteFill style={{transform: `translate(${sx}px, ${sy}px) scale(1.03)`}}>
        {veri ? <Arazi3D props={p} dem={veri.dem} doku={veri.doku} /> : null}
        <Atmosfer />
      </AbsoluteFill>
      <AbsoluteFill style={{transform: `translate(${sx * 0.5}px, ${sy * 0.5}px)`}}>
        {p.sahneler.map((s, i) => {
          if (f < s.bas - 2 || f >= s.bit + 2) return null;
          switch (s.tur) {
            case 'baslik': return <Baslik key={i} s={s} vurgu={vurgu} />;
            case 'sira': return <SiraKarti key={i} s={s} vurgu={vurgu} />;
            case 'soru': return <SoruKarti key={i} s={s} vurgu={vurgu} />;
            case 'efsane': return <EfsaneKarti key={i} s={s} vurgu={vurgu} />;
            case 'kapanis': return <Kapanis key={i} s={s} vurgu={vurgu} />;
          }
        })}
        <UstBar p={p} aktif={aktif} />
        <Altyazilar liste={p.altyazilar} vurgu={vurgu} aktif={aktif} />
      </AbsoluteFill>
      <Flas kareler={flaslar} />
      <Audio src={staticFile(`${p.is}/ses.wav`)} />
    </AbsoluteFill>
  );
};
