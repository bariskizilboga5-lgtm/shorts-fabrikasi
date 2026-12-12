export type KameraKare = {kare: number; x: number; y: number; h: number; mesafe: number; egim: number; yon: number};

export type Kelime = {metin: string; kare: number; vurgu: boolean};
export type Altyazi = {bas: number; bit: number; kelimeler: Kelime[]};
export type Pin = {bas: number; bit: number; x: number; y: number; h: number; etiket?: string};

export type Medya = {src: string; tur: 'video' | 'foto'; bas: number; bit: number; sureKare: number; kredi: string; oran: number; yon: number};
type Ortak = {bas: number; bit: number};
export type BaslikSahne = Ortak & {tur: 'baslik'; ust: string; ana: string; vurgu: string};
export type SiraSahne = Ortak & {
  tur: 'sira'; index: number; toplam: number; sira: number; ad: string; yer: string;
  deger: number; birim: string; oran: number; sayacBas: number; sayacBit: number;
};
export type SoruSahne = Ortak & {
  tur: 'soru'; no: number; toplam: number; soru: string; secenekler: string[]; dogru: number;
  seceneklerBas: number; etiket: string; sayacBas: number; cevapKare: number; aciklamaBas: number;
};
export type EfsaneSahne = Ortak & {
  tur: 'efsane'; no: number; toplam: number; iddia: string; karar: 'efsane' | 'gercek';
  sayacBas: number; kararKare: number; etiket: string;
};
export type KapanisSahne = Ortak & {tur: 'kapanis'; metin: string};
export type Sahne = BaslikSahne | SiraSahne | SoruSahne | EfsaneSahne | KapanisSahne;

export type VideoProps = {
  is: string;
  toplamKare: number;
  tur: 'siralama' | 'quiz' | 'efsane';
  ustEtiket: string;
  tema: {vurgu: string; ikincil: string};
  arazi: {meshW: number; meshH: number; sahneW: number; sahneH: number; olcek: number};
  kamera: KameraKare[];
  sahneler: Sahne[];
  altyazilar: Altyazi[];
  pinler: Pin[];
  sarsintilar: number[];
  kure?: {lat: number; lon: number} | null;
  medyalar?: Medya[];
};
