import {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import * as THREE from 'three';
import {Arazi3D, SIS_RENGI} from './Arazi';
import {Kure} from './Kure';
import {MedyaKatmani, MedyaKredisi} from './arayuz/Medya';
import {Altyazilar, Atmosfer, Baslik, EfsaneKarti, Flas, Kapanis, SiraKarti, SoruKarti, UstBar} from './arayuz/Katmanlar';
import type {VideoProps} from './tipler';

const useVeri = (is: string) => {
  const [veri, setVeri] = useState<{dem: Uint16Array; doku: THREE.Texture; kure: THREE.Texture | null} | null>(null);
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
    const kure = new Promise<THREE.Texture | null>((coz) =>
      new THREE.TextureLoader().load(staticFile(`${is}/kure.jpg`), (t) => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = 8;
        coz(t);
      }, undefined, () => coz(null)));
    const fontlar = Promise.all(['600', '800', '900'].map((w) => document.fonts.load(`${w} 40px Montserrat`, 'ğüşıöçİĞ')));
    Promise.all([dem, doku, kure, fontlar]).then(([d, t, k]) => {
      setVeri({dem: d, doku: t, kure: k});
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
  // açılış ve kapanışta 3D dünya küresi
  const giris = p.sahneler.find((s) => s.tur === 'baslik');
  const kapanis = p.sahneler.find((s) => s.tur === 'kapanis');
  const kureVar = Boolean(veri?.kure && p.kure);
  const girisBit = giris ? giris.bit : 0;
  const kapanisKure = kapanis ? kapanis.bas + 18 : Infinity;
  let kureIlerleme = -1;
  if (kureVar && f < girisBit) kureIlerleme = f / Math.max(1, girisBit - 1);
  if (kureVar && f >= kapanisKure) kureIlerleme = 1 - Math.min(0.75, (f - kapanisKure) / 75);
  const kureGorunur = kureIlerleme >= 0;
  // gerçek görüntü ekranı tamamen kaplıyorsa 3D haritayı hiç çizme (görünmez, render'ı yavaşlatır)
  const kapali = (p.medyalar ?? []).some((m) => f >= (m.bas <= 1 ? 0 : m.bas + 13) && f < m.bit - 9);
  const araziGorunur = !kapali && (!kureVar || (f >= girisBit - 1 && f < kapanisKure + 1));
  // küreden haritaya dalış efekti (son 8 kare)
  const dalis = kureVar && f < girisBit ? Math.max(0, (f - (girisBit - 8)) / 8) : 0;
  const flaslar = [
    ...p.sahneler.filter((s) => s.tur === 'baslik').map((s) => (kureVar ? s.bit - 2 : s.bas + 4)),
    ...(kureVar && kapanis ? [kapanisKure - 2] : []),
    ...p.sahneler.flatMap((s) => (s.tur === 'efsane' ? [s.kararKare] : s.tur === 'soru' ? [s.cevapKare] : [])),
  ];

  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, #05040c 0%, ${SIS_RENGI} 55%, #0b0a1c 100%)`}}>
      <AbsoluteFill style={{transform: `translate(${sx}px, ${sy}px) scale(1.03)`}}>
        {veri && araziGorunur ? (
          <AbsoluteFill style={{filter: 'contrast(1.08) saturate(1.15)'}}>
            <Arazi3D props={p} dem={veri.dem} doku={veri.doku} />
          </AbsoluteFill>
        ) : null}
        {veri?.kure && p.kure && kureGorunur ? (
          <AbsoluteFill style={{transform: `scale(${1 + dalis * 0.6})`, filter: `blur(${dalis * 10}px)`}}>
            <Kure doku={veri.kure} hedefLat={p.kure.lat} hedefLon={p.kure.lon} ilerleme={kureIlerleme} />
          </AbsoluteFill>
        ) : null}
        <MedyaKatmani medyalar={p.medyalar ?? []} />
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
        <MedyaKredisi medyalar={p.medyalar ?? []} />
      </AbsoluteFill>
      <Flas kareler={flaslar} />
      <AbsoluteFill style={{backgroundImage: `url(${staticFile('gren.png')})`, backgroundPosition: `${(f * 137) % 512}px ${(f * 251) % 512}px`,
        mixBlendMode: 'overlay', opacity: 0.1, pointerEvents: 'none'}} />
      <Audio src={staticFile(`${p.is}/ses.wav`)} />
    </AbsoluteFill>
  );
};
