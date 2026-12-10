import {Easing, interpolate, spring} from 'remotion';
import type {KameraKare} from './tipler';

export const FONT = "'Montserrat', 'Arial Black', sans-serif";

export const yumusak = Easing.bezier(0.65, 0, 0.35, 1);

export const ara = (f: number, giris: number[], cikis: number[], easing = yumusak) =>
  interpolate(f, giris, cikis, {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing});

export const yay = (f: number, fps: number, gecikme = 0, sertlik = 120, sonum = 14) =>
  spring({frame: f - gecikme, fps, config: {stiffness: sertlik, damping: sonum, mass: 0.8}});

/** Kamera anahtar karelerinden belirli bir kare için kamera durumunu hesaplar. */
export const kameraHesapla = (f: number, liste: KameraKare[]): KameraKare => {
  if (f <= liste[0].kare) return liste[0];
  for (let i = 0; i < liste.length - 1; i++) {
    const a = liste[i];
    const b = liste[i + 1];
    if (f >= a.kare && f <= b.kare) {
      const t = yumusak((f - a.kare) / Math.max(1, b.kare - a.kare));
      const L = (p: number, q: number) => p + (q - p) * t;
      // uzak mesafelerde logaritmik geçiş daha doğal "uçuş" hissi verir
      const mesafe = Math.exp(L(Math.log(a.mesafe), Math.log(b.mesafe)));
      // uzun uçuşlarda ortada yükselme (kavis)
      const yol = Math.hypot(b.x - a.x, b.y - a.y);
      const kavis = Math.sin(Math.PI * t) * Math.min(1.2, yol / 40);
      return {
        kare: f, x: L(a.x, b.x), y: L(a.y, b.y), h: L(a.h, b.h),
        mesafe: mesafe * (1 + kavis), egim: L(a.egim, b.egim) + kavis * 12, yon: L(a.yon, b.yon),
      };
    }
  }
  return liste[liste.length - 1];
};

export const binlik = (n: number, ondalik = 0) =>
  n.toLocaleString('tr-TR', {minimumFractionDigits: ondalik, maximumFractionDigits: ondalik});

export const trBuyuk = (s: string) => s.replace(/i/g, 'İ').replace(/ı/g, 'I').toUpperCase();
