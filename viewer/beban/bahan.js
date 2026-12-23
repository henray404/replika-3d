// Sumber dan rentang setiap angka ada di BAHAN.md. E, batas, antar: MPa. rho: g/cm³.
export const BAHAN={
  PLA:{nama:'PLA',E:2200,nu:.36,batas:48,antar:14,rho:1.24,cetak:true},
  PETG:{nama:'PETG',E:1400,nu:.36,batas:45,antar:14,rho:1.27,cetak:true},
  ABS:{nama:'ABS',E:1600,nu:.36,batas:33,antar:21,rho:1.04,cetak:true},
  karet:{nama:'Karet (TPU 95A)',E:56,nu:.45,batas:3.8,antar:3.8,rho:1.22,cetak:true,catatan:'Karet melentur jauh dan tidak linear. Hasilnya hanya kasar.'},
  aluminium:{nama:'Aluminium 6063-T5',E:69000,nu:.33,batas:110,rho:2.7},
  baja:{nama:'Baja S235',E:210000,nu:.3,batas:235,rho:7.85},
  kayu:{nama:'Kayu pinus, searah serat',E:6800,nu:.33,batas:34,rho:.39,catatan:'Melintang serat, kayu ini jauh lebih lemah. Pilih bahan melintang serat untuk mengeceknya.'},
  kayu_lintang:{nama:'Kayu pinus, melintang serat',E:460,nu:.33,batas:1.7,rho:.39}
};
// Isian: pengali modulus dan kekuatan. 40 dan 60% dari data uji, 20% perkiraan dari dua sumber.
export const ISIAN={100:{E:1,batas:1},60:{E:.74,batas:.67},40:{E:.67,batas:.62},20:{E:.6,batas:.58}};
// Massa cetakan: kulit 1,2 mm padat, dalamnya sebanyak isian.
export function rapat(b,isian,{volume,luas}) {
  if (!b.cetak||isian===100) return b.rho;
  const kulit=Math.min(volume,luas*1.2); return b.rho*(kulit+(volume-kulit)*isian/100)/volume;
}
