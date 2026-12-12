import {AbsoluteFill, Img, Loop, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import type {Medya} from '../tipler';
import {FONT} from '../yardim';

const GIRIS = 12; // kare: yeni görüntünün öncekinin üzerine yumuşakça gelmesi
const CIKIS = 8;

const KARARTMA = 'linear-gradient(180deg, rgba(5,4,12,0.55) 0%, rgba(5,4,12,0) 26%, rgba(5,4,12,0) 50%, rgba(5,4,12,0.78) 100%)';

// Tek bir gerçek görüntü (video ya da fotoğraf): tam ekran, yavaş yakınlaşma ve kaydırma
const Gorunum: React.FC<{m: Medya}> = ({m}) => {
  const f = useCurrentFrame();
  const sure = Math.max(1, m.bit - m.bas);
  const ilerleme = Math.min(1, Math.max(0, (f - m.bas) / sure));
  // videonun ilk karesi doğrudan görüntüyle başlar; diğerleri öncekinin üzerine yumuşakça gelir
  const opaklik = m.bas <= 1 ? interpolate(f, [m.bit - CIKIS, m.bit], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
    : interpolate(f, [m.bas, m.bas + GIRIS, m.bit - CIKIS, m.bit], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const stil: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover'};

  // Yatay fotoğraf: ortasından kırpmak konuyu kesebilir (bina, köprü). Fotoğrafın tamamı, bulanık arka planın
  // önünde ekranı boydan kaplayacak büyüklükte, yavaşça kayarak gösterilir.
  if (m.tur === 'foto' && m.oran > 1.1) {
    const yukseklik = 1240;
    const genislik = yukseklik * m.oran;
    const tasma = Math.max(0, genislik - 1080);
    const x = -tasma * (m.yon > 0 ? ilerleme : 1 - ilerleme);
    return (
      <AbsoluteFill style={{opacity: opaklik}}>
        <Img src={staticFile(m.src)} style={{...stil, filter: 'blur(40px) brightness(0.55) saturate(1.2)', transform: 'scale(1.25)'}} />
        <div style={{position: 'absolute', top: 270, left: 0, width: genislik, height: yukseklik,
          transform: `translateX(${x}px) scale(${1 + 0.04 * ilerleme})`, boxShadow: '0 30px 90px rgba(0,0,0,0.6)'}}>
          <Img src={staticFile(m.src)} style={{...stil, filter: 'contrast(1.06) saturate(1.12)'}} />
        </div>
        <AbsoluteFill style={{background: KARARTMA}} />
      </AbsoluteFill>
    );
  }

  const olcek = m.tur === 'foto' ? 1.1 + 0.14 * ilerleme : 1.04 + 0.06 * ilerleme;
  const kaydir = (m.tur === 'foto' ? 40 : 12) * (ilerleme - 0.5) * m.yon;
  const uzunluk = sure + 2;
  return (
    <AbsoluteFill style={{opacity: opaklik}}>
      <AbsoluteFill style={{transform: `scale(${olcek}) translateX(${kaydir}px)`, filter: 'contrast(1.06) saturate(1.12)'}}>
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
      </AbsoluteFill>
      {/* yazılar okunsun diye üst ve alt kararma */}
      <AbsoluteFill style={{background: KARARTMA}} />
    </AbsoluteFill>
  );
};

export const MedyaKatmani: React.FC<{medyalar: Medya[]}> = ({medyalar}) => {
  const f = useCurrentFrame();
  // sonra gelen görüntü üstte: geçişte öncekinin üzerine biner
  return <>{medyalar.map((m, i) => (f >= m.bas - 1 && f < m.bit + 1 ? <Gorunum key={i} m={m} /> : null))}</>;
};

// Fotoğraf/video sahibinin adı (lisans gereği), ekranın altında küçük yazı
export const MedyaKredisi: React.FC<{medyalar: Medya[]}> = ({medyalar}) => {
  const f = useCurrentFrame();
  const m = [...medyalar].reverse().find((x) => f >= x.bas && f < x.bit);
  if (!m) return null;
  const o = interpolate(f, [m.bas + GIRIS, m.bas + GIRIS + 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', right: 40, bottom: 34, maxWidth: 760, textAlign: 'right', fontFamily: FONT,
      fontSize: 22, fontWeight: 600, color: 'rgba(255,255,255,0.62)', opacity: m.bas <= 1 ? 1 : o,
      textShadow: '0 2px 6px rgba(0,0,0,0.9)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis'}}>
      📷 {m.kredi}
    </div>
  );
};
