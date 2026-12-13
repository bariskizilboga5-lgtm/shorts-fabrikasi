import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Altyazi, BaslikSahne, EfsaneSahne, KapanisSahne, Sahne, SiraSahne, SoruSahne, VideoProps} from '../tipler';
import {FONT, ara, binlik, trBuyuk, yay} from '../yardim';

const KART: React.CSSProperties = {
  background: 'linear-gradient(160deg, rgba(24,18,52,0.82), rgba(8,6,22,0.88))',
  border: '2px solid rgba(255,255,255,0.14)',
  borderRadius: 40,
  boxShadow: '0 30px 80px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.12)',
};

const GOLGE = '0 6px 24px rgba(0,0,0,0.65), 0 2px 4px rgba(0,0,0,0.8)';

const PinIkon: React.FC<{renk: string; boy?: number}> = ({renk, boy = 40}) => (
  <svg width={boy} height={boy} viewBox="0 0 24 24">
    <path fill={renk} d="M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z" />
  </svg>
);

const Tik: React.FC<{renk: string; boy: number}> = ({renk, boy}) => (
  <svg width={boy} height={boy} viewBox="0 0 24 24"><path fill="none" stroke={renk} strokeWidth={3.4} strokeLinecap="round" strokeLinejoin="round" d="M4 12.5l5 5L20 6.5" /></svg>
);
const Carpi: React.FC<{renk: string; boy: number}> = ({renk, boy}) => (
  <svg width={boy} height={boy} viewBox="0 0 24 24"><path fill="none" stroke={renk} strokeWidth={3.4} strokeLinecap="round" d="M6 6l12 12M18 6L6 18" /></svg>
);

// ----------------------------------------------------------------- arka plan efektleri
export const Atmosfer: React.FC = () => (
  <>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 45%, rgba(4,2,14,0.7) 100%)'}} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(6,4,18,0.85) 0%, rgba(6,4,18,0) 22%, rgba(6,4,18,0) 58%, rgba(6,4,18,0.75) 100%)'}} />
  </>
);

export const Flas: React.FC<{kareler: number[]}> = ({kareler}) => {
  const f = useCurrentFrame();
  const o = Math.max(0, ...kareler.map((k) => (f >= k && f < k + 10 ? 0.55 * (1 - (f - k) / 10) : 0)));
  return o > 0 ? <AbsoluteFill style={{background: 'white', opacity: o}} /> : null;
};

// ----------------------------------------------------------------- üst bar
export const UstBar: React.FC<{p: VideoProps; aktif?: Sahne}> = ({p, aktif}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ilk = p.sahneler.find((s) => s.tur !== 'baslik');
  if (!ilk || !aktif || aktif.tur === 'baslik') return null;
  const giris = yay(f - ilk.bas, fps, 4);
  const son = p.sahneler[p.sahneler.length - 1];
  const cikis = ara(f, [son.bas, son.bas + 12], [1, 0]);
  const ogeler = p.sahneler.filter((s) => s.tur === 'sira' || s.tur === 'soru' || s.tur === 'efsane');
  const aktifIndex = ogeler.indexOf(aktif as SiraSahne);
  return (
    <div style={{position: 'absolute', top: 120, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center',
      gap: 26, opacity: giris * cikis, transform: `translateY(${(1 - giris) * -60}px)`, fontFamily: FONT}}>
      <div style={{color: 'white', fontWeight: 800, fontSize: 34, letterSpacing: 6, textShadow: GOLGE}}>{p.ustEtiket}</div>
      <div style={{display: 'flex', gap: 14}}>
        {ogeler.map((s, i) => {
          const etiket = s.tur === 'sira' ? String(s.sira) : String(i + 1);
          const simdi = i === aktifIndex;
          const gecti = aktifIndex > i || aktifIndex === -1;
          const vurgu = simdi ? yay(f - s.bas, fps, 0, 200, 12) : 0;
          return (
            <div key={i} style={{width: 66, height: 66, borderRadius: 18, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontWeight: 900, fontSize: 32, transform: `scale(${1 + vurgu * 0.18})`,
              background: simdi ? p.tema.vurgu : gecti ? 'rgba(255,255,255,0.28)' : 'rgba(10,8,30,0.55)',
              color: simdi ? '#141414' : 'rgba(255,255,255,0.9)',
              border: simdi ? 'none' : '2px solid rgba(255,255,255,0.22)',
              boxShadow: simdi ? `0 0 30px ${p.tema.vurgu}` : 'none'}}>
              {etiket}
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ----------------------------------------------------------------- giriş başlığı
export const Baslik: React.FC<{s: BaslikSahne; vurgu: string}> = ({s, vurgu}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const y = f - s.bas;
  const cikis = ara(f, [s.bit - 10, s.bit], [0, 1]);
  const satir = (gecikme: number) => {
    const v = yay(y, fps, gecikme, 160, 13);
    return {opacity: Math.min(1, v * 1.4), transform: `translateY(${(1 - v) * 80}px) scale(${0.7 + 0.3 * v})`};
  };
  const isik = interpolate(y, [10, 50], [-120, 220], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', fontFamily: FONT, textAlign: 'center',
      opacity: 1 - cikis, transform: `scale(${1 + cikis * 0.25})`, filter: `blur(${cikis * 12}px)`}}>
      <div style={{marginTop: -260}}>
        <div style={{...satir(2), color: 'white', fontSize: 58, fontWeight: 800, letterSpacing: 14, textShadow: GOLGE}}>{s.ust}</div>
        <div style={{...satir(6), color: 'white', fontSize: 150, fontWeight: 900, lineHeight: 1.0, marginTop: 10,
          textShadow: '0 10px 40px rgba(0,0,0,0.7)', letterSpacing: -2}}>{s.ana}</div>
        <div style={{...satir(11), position: 'relative', fontSize: 178, fontWeight: 900, lineHeight: 1.05, letterSpacing: -2,
          color: vurgu, textShadow: `0 10px 30px rgba(0,0,0,0.6), 0 0 60px ${vurgu}88`}}>
          {s.vurgu}
          <div style={{position: 'absolute', inset: 0, color: '#fff6d8', textShadow: 'none',
            WebkitMaskImage: `linear-gradient(100deg, transparent ${isik - 18}%, black ${isik}%, transparent ${isik + 18}%)`,
            maskImage: `linear-gradient(100deg, transparent ${isik - 18}%, black ${isik}%, transparent ${isik + 18}%)`}}>{s.vurgu}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ----------------------------------------------------------------- sıralama kartı
export const SiraKarti: React.FC<{s: SiraSahne; vurgu: string}> = ({s, vurgu}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = yay(f - s.bas, fps, 27, 130, 15);
  const cikis = ara(f, [s.bit - 8, s.bit], [1, 0]);
  const sayac = ara(f, [s.sayacBas, s.sayacBit], [0, 1], (t) => 1 - Math.pow(1 - t, 3));
  const sayiGiris = yay(f - s.bas, fps, 20, 220, 11);
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 1170, opacity: g * cikis, fontFamily: FONT,
      transform: `translateY(${(1 - g) * 120}px)`}}>
      <div style={{...KART, padding: '34px 40px 38px', display: 'flex', gap: 34, alignItems: 'center'}}>
        <div style={{fontSize: 230, fontWeight: 900, lineHeight: 0.85, color: vurgu, minWidth: 150, textAlign: 'center',
          transform: `scale(${0.4 + 0.6 * sayiGiris})`, textShadow: `0 0 50px ${vurgu}88, 0 8px 20px rgba(0,0,0,0.6)`}}>{s.sira}</div>
        <div style={{flex: 1, minWidth: 0}}>
          <div style={{color: 'white', fontSize: 70, fontWeight: 900, lineHeight: 1.05, letterSpacing: -1}}>{s.ad}</div>
          <div style={{display: 'flex', alignItems: 'center', gap: 8, marginTop: 10, color: 'rgba(255,255,255,0.78)', fontSize: 36, fontWeight: 600}}>
            <PinIkon renk={vurgu} boy={38} />{s.yer}
          </div>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 12, marginTop: 18}}>
            <div style={{color: 'white', fontSize: 92, fontWeight: 900, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{binlik(s.deger * sayac, Number.isInteger(s.deger) ? 0 : 1)}</div>
            <div style={{color: vurgu, fontSize: 52, fontWeight: 900}}>{s.birim}</div>
          </div>
          <div style={{height: 16, borderRadius: 8, background: 'rgba(255,255,255,0.12)', marginTop: 18, overflow: 'hidden'}}>
            <div style={{height: '100%', width: `${s.oran * sayac * 100}%`, borderRadius: 8,
              background: `linear-gradient(90deg, #ff8a00, ${vurgu})`, boxShadow: `0 0 20px ${vurgu}`}} />
          </div>
        </div>
      </div>
    </div>
  );
};

// ----------------------------------------------------------------- geri sayım halkası
const GeriSayim: React.FC<{bas: number; sure: number; vurgu: string; adim?: number}> = ({bas, sure, vurgu, adim = 30}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (f < bas - 6 || f > bas + sure + 4) return null;
  const y = f - bas;
  const sayi = Math.max(1, Math.ceil((sure - y) / adim));
  const ilerleme = Math.min(1, Math.max(0, y / sure));
  const vurus = yay(y % adim, fps, 0, 300, 10);
  const g = yay(f - (bas - 6), fps, 0, 200, 14);
  const r = 74;
  const cevre = 2 * Math.PI * r;
  return (
    <div style={{width: 190, height: 190, position: 'relative', transform: `scale(${g * (0.92 + 0.08 * vurus)})`}}>
      <svg width={190} height={190} style={{position: 'absolute'}}>
        <circle cx={95} cy={95} r={r + 12} fill="rgba(10,8,28,0.85)" stroke="rgba(255,255,255,0.15)" strokeWidth={2} />
        <circle cx={95} cy={95} r={r} fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth={12} />
        <circle cx={95} cy={95} r={r} fill="none" stroke={vurgu} strokeWidth={12} strokeLinecap="round"
          strokeDasharray={cevre} strokeDashoffset={cevre * ilerleme} transform="rotate(-90 95 95)" />
      </svg>
      <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: 'white', fontSize: 92, fontWeight: 900, fontFamily: FONT}}>{sayi}</div>
    </div>
  );
};

const KonumRozeti: React.FC<{metin: string; vurgu: string; g: number}> = ({metin, vurgu, g}) => (
  <div style={{display: 'inline-flex', alignItems: 'center', gap: 12, padding: '14px 30px 14px 22px', borderRadius: 50,
    background: 'rgba(10,8,28,0.86)', border: `3px solid ${vurgu}`, color: 'white', fontSize: 42, fontWeight: 800,
    boxShadow: `0 0 34px ${vurgu}66`, opacity: g, transform: `translateY(${(1 - g) * 30}px) scale(${0.85 + 0.15 * g})`}}>
    <PinIkon renk={vurgu} boy={46} />{metin}
  </div>
);

// ----------------------------------------------------------------- quiz
export const SoruKarti: React.FC<{s: SoruSahne; vurgu: string}> = ({s, vurgu}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = yay(f - s.bas, fps, 6, 140, 15);
  const cikis = ara(f, [s.bit - 8, s.bit], [1, 0]);
  const cevaplandi = f >= s.cevapKare;
  const toparla = ara(f, [s.aciklamaBas - 4, s.aciklamaBas + 14], [0, 1]);
  const harfler = ['A', 'B', 'C', 'D'];
  const YESIL = '#22D37A';
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 330, fontFamily: FONT, opacity: cikis}}>
      <div style={{...KART, padding: '38px 40px', textAlign: 'center', opacity: g, transform: `translateY(${(1 - g) * -80}px) scale(${0.9 + 0.1 * g})`}}>
        <div style={{display: 'inline-block', padding: '8px 22px', borderRadius: 30, background: vurgu, color: '#141414',
          fontSize: 28, fontWeight: 900, letterSpacing: 3}}>SORU {s.no} / {s.toplam}</div>
        <div style={{color: 'white', fontSize: 64, fontWeight: 900, lineHeight: 1.15, marginTop: 22}}>{s.soru}</div>
      </div>
      <div style={{marginTop: 34, display: 'flex', flexDirection: 'column', gap: 20, position: 'relative'}}>
        <div style={{position: 'absolute', top: 150, width: '100%', display: 'flex', justifyContent: 'center'}}>
          <KonumRozeti metin={s.etiket} vurgu={vurgu} g={yay(f - s.aciklamaBas, fps, 8, 160, 14)} />
        </div>
        {s.secenekler.map((sec, i) => {
          const v = yay(f - s.seceneklerBas, fps, i * 5.4, 180, 15);
          const dogru = i === s.dogru;
          const vurgula = cevaplandi && dogru ? yay(f - s.cevapKare, fps, 0, 260, 10) : 0;
          const sonuk = cevaplandi && !dogru;
          const gizle = dogru ? 0 : toparla;
          const yukari = dogru ? toparla * -(i * 138) : 0;
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 24, height: 118, padding: '0 30px', borderRadius: 30,
              background: cevaplandi && dogru ? YESIL : 'rgba(14,10,36,0.82)',
              border: `3px solid ${cevaplandi && dogru ? '#9dffcf' : 'rgba(255,255,255,0.16)'}`,
              boxShadow: cevaplandi && dogru ? `0 0 ${50 * vurgula}px ${YESIL}` : '0 14px 40px rgba(0,0,0,0.45)',
              opacity: v * (sonuk ? 0.35 : 1) * (1 - gizle),
              transform: `translateX(${(1 - v) * (i % 2 ? 300 : -300)}px) translateY(${yukari}px) scale(${1 + vurgula * 0.05})`}}>
              <div style={{width: 70, height: 70, borderRadius: 20, display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: cevaplandi && dogru ? 'white' : 'rgba(255,255,255,0.1)', color: cevaplandi && dogru ? YESIL : vurgu,
                fontWeight: 900, fontSize: 38}}>
                {cevaplandi && dogru ? <Tik renk={YESIL} boy={46} /> : harfler[i]}
              </div>
              <div style={{color: 'white', fontSize: 52, fontWeight: 800}}>{sec}</div>
            </div>
          );
        })}
      </div>
      <div style={{display: 'flex', justifyContent: 'center', marginTop: 40}}>
        <GeriSayim bas={s.sayacBas} sure={s.cevapKare - s.sayacBas} vurgu={vurgu} />
      </div>
    </div>
  );
};

// ----------------------------------------------------------------- efsane mi gerçek mi
export const EfsaneKarti: React.FC<{s: EfsaneSahne; vurgu: string}> = ({s, vurgu}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = yay(f - s.bas, fps, 6, 140, 15);
  const cikis = ara(f, [s.bit - 8, s.bit], [1, 0]);
  const efsane = s.karar === 'efsane';
  const renk = efsane ? '#FF3B4E' : '#22D37A';
  const darbe = yay(f - s.kararKare, fps, 0, 420, 18);
  const kucul = ara(f, [s.kararKare + 24, s.kararKare + 40], [0, 1]);
  const damgaGorunur = f >= s.kararKare;
  return (
    <div style={{position: 'absolute', left: 60, right: 60, top: 330, fontFamily: FONT, opacity: cikis}}>
      <div style={{...KART, padding: '40px 44px 46px', opacity: g, transform: `translateY(${(1 - g) * -80}px)`, position: 'relative'}}>
        <div style={{display: 'inline-block', padding: '8px 22px', borderRadius: 30, background: vurgu, color: '#141414',
          fontSize: 28, fontWeight: 900, letterSpacing: 3}}>İDDİA {s.no} / {s.toplam}</div>
        <div style={{position: 'absolute', right: 40, top: 6, color: vurgu, fontSize: 200, fontWeight: 900, opacity: 0.25, lineHeight: 1}}>“</div>
        <div style={{color: 'white', fontSize: 62, fontWeight: 900, lineHeight: 1.18, marginTop: 24}}>{s.iddia}</div>
      </div>
      <div style={{display: 'flex', justifyContent: 'center', marginTop: 70, height: 260, position: 'relative'}}>
        {!damgaGorunur ? <GeriSayim bas={s.sayacBas} sure={s.kararKare - s.sayacBas} vurgu={vurgu} adim={24} /> : null}
        {damgaGorunur ? (
          <div style={{position: 'absolute', top: 10 - kucul * 30,
            transform: `rotate(-7deg) scale(${(3 - 2 * darbe) * (1 - kucul * 0.35)})`, opacity: Math.min(1, darbe * 2),
            display: 'flex', alignItems: 'center', gap: 22, padding: '18px 46px', borderRadius: 28,
            border: `10px solid ${renk}`, color: renk, background: 'rgba(8,6,20,0.78)',
            boxShadow: `0 0 70px ${renk}aa, inset 0 0 30px ${renk}55`, fontSize: 132, fontWeight: 900, letterSpacing: 4}}>
            {efsane ? <Carpi renk={renk} boy={120} /> : <Tik renk={renk} boy={120} />}
            {efsane ? 'EFSANE' : 'GERÇEK'}
          </div>
        ) : null}
        <div style={{position: 'absolute', top: 190}}>
          <KonumRozeti metin={s.etiket} vurgu={vurgu} g={yay(f - s.kararKare, fps, 40, 160, 14)} />
        </div>
      </div>
    </div>
  );
};

// ----------------------------------------------------------------- kapanış
export const Kapanis: React.FC<{s: KapanisSahne; vurgu: string}> = ({s, vurgu}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = yay(f - s.bas, fps, 10, 150, 13);
  const b = yay(f - s.bas, fps, 24, 200, 10);
  const nabiz = 1 + Math.sin((f - s.bas) / 5) * 0.035;
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', fontFamily: FONT}}>
      <div style={{marginTop: -200, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 60}}>
        <div style={{...KART, padding: '40px 50px', maxWidth: 900, textAlign: 'center', color: 'white', fontSize: 64, fontWeight: 900,
          lineHeight: 1.2, opacity: g, transform: `scale(${0.8 + 0.2 * g})`}}>{s.metin}</div>
        <div style={{display: 'flex', alignItems: 'center', gap: 22, padding: '30px 64px', borderRadius: 70, background: '#FF0033',
          color: 'white', fontSize: 66, fontWeight: 900, letterSpacing: 3, boxShadow: '0 0 60px rgba(255,0,51,0.7)',
          transform: `scale(${b * nabiz})`}}>
          <svg width={64} height={64} viewBox="0 0 24 24"><path fill="white" d="M12 22a2.5 2.5 0 0 0 2.45-2h-4.9A2.5 2.5 0 0 0 12 22zm7-6V11a7 7 0 0 0-5.5-6.84V3.5a1.5 1.5 0 0 0-3 0v.66A7 7 0 0 0 5 11v5l-2 2v1h18v-1l-2-2z" /></svg>
          TAKİP ET
        </div>
        <div style={{color: vurgu, fontSize: 38, fontWeight: 800, letterSpacing: 4, opacity: b, textShadow: GOLGE}}>HER GÜN YENİ BİLGİ</div>
      </div>
    </AbsoluteFill>
  );
};

// ----------------------------------------------------------------- altyazı
export const Altyazilar: React.FC<{liste: Altyazi[]; vurgu: string; aktif?: Sahne}> = ({liste, vurgu, aktif}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const a = liste.find((x) => f >= x.bas && f < x.bit);
  if (!a || !aktif) return null;
  const ust = aktif.tur === 'sira' ? 900 : aktif.tur === 'baslik' ? 1180 : aktif.tur === 'kapanis' ? 1420 : 1240;
  const g = yay(f - a.bas, fps, 0, 320, 18);
  return (
    <div style={{position: 'absolute', top: ust, left: 70, right: 70, display: 'flex', flexWrap: 'wrap', justifyContent: 'center',
      gap: '0 36px', fontFamily: FONT, transform: `scale(${0.82 + 0.18 * g})`, opacity: Math.min(1, g * 2)}}>
      {a.kelimeler.map((k, i) => {
        const okundu = f >= k.kare;
        const simdi = okundu && (i === a.kelimeler.length - 1 || f < a.kelimeler[i + 1].kare);
        const renk = k.vurgu || simdi ? vurgu : 'white';
        return (
          <span key={i} style={{fontSize: 76, fontWeight: 900, lineHeight: 1.2, color: renk,
            opacity: okundu ? 1 : 0.55, transform: `scale(${simdi ? 1.08 : 1})`, display: 'inline-block',
            WebkitTextStroke: '12px rgba(0,0,0,0.92)', paintOrder: 'stroke fill',
            textShadow: '0 8px 24px rgba(0,0,0,0.6)'}}>{trBuyuk(k.metin)}</span>
        );
      })}
    </div>
  );
};
