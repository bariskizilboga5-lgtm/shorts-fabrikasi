import {AbsoluteFill, Img, Loop, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import type {Medya, Sahne} from '../tipler';
import {FONT} from '../yardim';

const GIRIS = 12; // kare: görüntünün haritanın üzerine yumuşakça gelmesi
const CIKIS = 8;

// Bir sahnenin gerçek görüntüsü (video ya da fotoğraf): tam ekran, yavaş yakınlaşma ve kaydırma
const Gorunum: React.FC<{m: Medya; bit: number; sira: number}> = ({m, bit, sira}) => {
  const f = useCurrentFrame();
  const sure = Math.max(1, bit - m.bas);
  const ilerleme = Math.min(1, Math.max(0, (f - m.bas) / sure));
  const opaklik = interpolate(f, [m.bas, m.bas + GIRIS, bit - CIKIS, bit], [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const yon = sira % 2 === 0 ? 1 : -1;
  const olcek = m.tur === 'foto' ? 1.12 + 0.14 * ilerleme : 1.04 + 0.06 * ilerleme;
  const kaydir = (m.tur === 'foto' ? 40 : 12) * (ilerleme - 0.5) * yon;
  const stil: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};
  const uzunluk = sure + 2;
  // Yatay fotoğraf: ortasından kırpmak konuyu kesebilir (bina, köprü). Bunun yerine fotoğrafın tamamı,
  // bulanık bir arka planın önünde ekranı boydan kaplayacak büyüklükte, soldan sağa yavaşça kayarak gösterilir.
  if (m.tur === 'foto' && (m.oran ?? 0) > 1.1) {
    const yukseklik = 1240;
    const genislik = yukseklik * (m.oran as number);
    const tasma = Math.max(0, genislik - 1080);
    const x = -tasma * (yon > 0 ? ilerleme : 1 - ilerleme);
    return (
      <AbsoluteFill style={{opacity: opaklik}}>
        <Img src={staticFile(m.src)} style={{...stil, filter: 'blur(40px) brightness(0.55) saturate(1.2)', transform: 'scale(1.25)'}} />
        <div style={{position: 'absolute', top: 270, left: 0, width: genislik, height: yukseklik,
          transform: `translateX(${x}px) scale(${1 + 0.04 * ilerleme})`, transformOrigin: 'center',
          boxShadow: '0 30px 90px rgba(0,0,0,0.6)'}}>
          <Img src={staticFile(m.src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'contrast(1.06) saturate(1.12)'}} />
        </div>
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,4,12,0.45) 0%, rgba(5,4,12,0) 22%, rgba(5,4,12,0) 55%, rgba(5,4,12,0.7) 100%)'}} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{opacity: opaklik, transform: `scale(${olcek + (1 - opaklik) * 0.08}) translateX(${kaydir}px)`,
      filter: 'contrast(1.06) saturate(1.12)'}}>
      {m.tur === 'video' ? (
        <Sequence from={m.bas} durationInFrames={uzunluk} layout="none">
          {m.sureKare > 0 && m.sureKare < uzunluk ? (
            <Loop durationInFrames={m.sureKare} layout="none">
              <OffthreadVideo src={staticFile(m.src)} muted style={stil} />
            </Loop>
          ) : (
            <OffthreadVideo src={staticFile(m.src)} muted style={stil} />
          )}
        </Sequence>
      ) : (
        <Img src={staticFile(m.src)} style={stil} />
      )}
      {/* yazılar okunsun diye üst ve alt kararma */}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,4,12,0.55) 0%, rgba(5,4,12,0) 26%, rgba(5,4,12,0) 50%, rgba(5,4,12,0.78) 100%)'}} />
    </AbsoluteFill>
  );
};

export const MedyaKatmani: React.FC<{sahneler: Sahne[]}> = ({sahneler}) => {
  const f = useCurrentFrame();
  return (
    <>
      {sahneler.map((s, i) => (s.medya && f >= s.medya.bas - 1 && f < s.bit + 1
        ? <Gorunum key={i} m={s.medya} bit={s.bit} sira={i} /> : null))}
    </>
  );
};

// Fotoğraf/video sahibinin adı (lisans gereği), ekranın altında küçük yazı
export const MedyaKredisi: React.FC<{sahneler: Sahne[]}> = ({sahneler}) => {
  const f = useCurrentFrame();
  const s = sahneler.find((x) => x.medya && f >= x.medya.bas && f < x.bit);
  if (!s?.medya) return null;
  const o = interpolate(f, [s.medya.bas + GIRIS, s.medya.bas + GIRIS + 10, s.bit - CIKIS, s.bit], [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', right: 40, bottom: 34, maxWidth: 760, textAlign: 'right', fontFamily: FONT,
      fontSize: 22, fontWeight: 600, color: 'rgba(255,255,255,0.62)', opacity: o, textShadow: '0 2px 6px rgba(0,0,0,0.9)',
      whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>
      📷 {s.medya.kredi}
    </div>
  );
};
