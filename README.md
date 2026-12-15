# Inverting Inductor Switching Regulator (Inverting Buck-Boost)

Final Project Perancangan Sistem Elektronika Analog, **Kelompok 2**
Batas laporan + demo: **Rabu, 23 Desember 2026, 12.00 WIB**, Lab. Elektronika Industri.

Mengubah **+12 V menjadi −3 s/d −18 V** (beban sampai 12 Ω / 1,5 A) dengan kontrol PWM *voltage mode*: error amplifier Type 2, **referensi +2,5 V (TL431)**, dan loop umpan balik negatif. Tidak memakai IC kontroler khusus (MC34063, TL494, dll.), sesuai ketentuan tugas: hanya op-amp, komparator, transistor, dan referensi tegangan.

## 1. Isi folder

| File | Isi |
|---|---|
| `ltspice/01_ideal_circuitjs.asc` | Replika rangkaian CircuitJS (nilai komponen sama, op-amp & saklar ideal) |
| `ltspice/02_komponen_nyata.asc` | **Versi untuk dirakit**, nilai standar + model komponen yang bisa dibeli |
| `ltspice/komponen.lib`, `LM311.asy` | Model IRF9540N dan LM311. **Harus satu folder** dengan file `.asc` |
| `gambar/` | Gambar skematik dan hasil simulasi |
| `kicad/` | Proyek KiCad 10: skematik (+ PDF, BOM), **PCB 150 × 100 mm**, library footprint `PSEA_Kel2` |
| `kicad/fab/` | File cetak PCB: `*-gerber.zip` (Gerber + drill), PDF per layer skala 1:1, gambar 3D |
| `tools/` | Skrip Python pembuat file `.asc` dan grafik (tidak perlu untuk membuka simulasi) |
| `tools/kicad/` | Skrip pembuat skematik/PCB KiCad + cek (`build_all.sh`, `route_pcb.sh`, `export_fab.sh`) |

**Cara menjalankan:** buka `.asc` di LTspice, klik Run, lalu klik node `vout`, `ramp`, `vc`, `sw`, atau L1. Hasil `.meas` ada di View > SPICE Output Log.
Ubah `pos` pada `.param` untuk mengatur Vout (0 = −3 V, 1 = −18 V). Simulasi 01 selesai sekitar 1 menit, 02 sekitar 2 menit.

## 2. Cara kerja

![skematik](gambar/skematik_nyata.png)

1. **Ramp generator** (U1 Schmitt trigger + U2 integrator): naik lambat lewat R4, reset cepat lewat D1+R3.
2. **Error amplifier Type 2** (U3): referensi +2,5 V dan Vout (negatif) dijumlahkan lewat divider di titik `sum`. U3 menjaga `sum` = 0 V, sehingga

   `Vout = −2,5 V × (R7 + Rpot) / R8`

3. **PWM** (U5, LM311): `ramp > vc` membuat MOSFET ON. Jika |Vout| kurang, `vc` turun dan duty naik.
4. **Daya**: saat ON, L1 diisi dari Vin. Saat OFF, arus L1 menarik `vout` ke negatif lewat D2. `|Vout| ≈ Vin × D/(1−D)`.
5. **Umpan balik**: loop regulasi ini umpan balik **negatif**. Satu-satunya umpan balik positif ada di Schmitt trigger U1 (lewat R1/R2), sengaja dipasang supaya ada histeresis dan ramp berosilasi.
6. **Soft-start + batas duty** (U4, C5, R10, R11, D3, D4, R13): tambahan pada versi nyata, alasannya di bagian 4.

## 3. Hasil simulasi LTspice

### Replika ideal dibanding CircuitJS (Vout = −18 V, 12 Ω)

| Besaran | CircuitJS | LTspice |
|---|---|---|
| Vout | −17,9 V | −18,00 V |
| Arus puncak L1 | 5,83 A | 5,62 A |
| Frekuensi | tidak terbaca | 97,7 kHz |
| **Arus L1 saat startup** | tidak terbaca | **53 A** |

Ron saklar, parameter dioda, dan ESR tidak terlihat di CircuitJS, jadi nilainya diasumsikan (50 mΩ, 0,6 V, 10 mΩ). Pada setelan −3 V, versi ideal masih berosilasi pelan di 60 ms (rata-rata −2,87 V); respons versi nyata lebih teredam.

### Versi komponen nyata

| Setelan (beban 12 Ω) | −18 V | −12 V | −3 V | −18 V, Vin 10,8 V |
|---|---|---|---|---|
| Vout rata-rata | −18,23 V | −12,15 V | −3,04 V | −18,23 V |
| Ripple (p-p) | 175 mV | 105 mV | 29 mV | 181 mV |
| Duty | 62 % | 52 % | 17 % | - |
| Arus puncak L1, tunak | 5,7 A | 3,6 A | 0,87 A | 6,0 A |
| Arus puncak L1, termasuk startup & step beban | 6,1 A | 4,1 A | 1,1 A | 6,3 A |
| Simpangan saat beban 24→12 Ω | 0,6 V | 1,3 V | 0,3 V | 0,6 V |
| Efisiensi tahap daya | 89 % | 90 % | 78 % | 88 % |

Frekuensi 52 kHz. Efisiensi belum termasuk daya rangkaian kontrol dan rugi inti induktor, jadi hasil ukur akan lebih rendah.

![transien](gambar/hasil_nyata_transien.png)
![switching](gambar/hasil_nyata_switching.png)

## 4. Yang diubah dari rangkaian CircuitJS, dan alasannya

| Bagian | CircuitJS | Versi nyata | Alasan |
|---|---|---|---|
| Frekuensi | ~100 kHz | ~52 kHz | Slew rate TL074 (13 V/µs) terlalu lambat. Saat dicoba dengan nilai mendekati aslinya, ramp meluber sampai menabrak rel −12 V |
| R1, R3, R4, C1 | 20k, 470, 9.5k, 1n | 47k, 1.5k, 6.8k, 2.2n | Menyesuaikan slew rate dan arus keluaran TL074 |
| L1 | 22 µH | 47 µH | Menjaga ripple arus setelah frekuensi diturunkan |
| Saklar | ideal | P-MOSFET + LM311 + totem-pole | P-MOSFET *high side* cukup digerakkan 0–12 V, tanpa *bootstrap* |
| Divider | 12k + pot 60k, 10k | 10k + pot **50k**, 8.2k | Potensiometer 60k tidak standar |
| Suplai op-amp | ±15 V | ±12 V | +12 V bisa diambil dari input yang sama |
| Soft-start & batas duty | tidak ada | ada | **Wajib.** Tanpa ini arus startup 53 A, dan duty 100 % berarti L1 menghubung-singkat Vin |

Kompensator (1k, 220n, 1n) **tidak diubah** karena tetap stabil di semua kondisi yang diuji.

## 5. Daftar komponen

Harga lengkap ada di tabel bagian 5.4.

### 5.1 Tahap daya

| Ref | Rekomendasi | Alternatif | Syarat minimum |
|---|---|---|---|
| M1 | **IRF9540N** (P-ch, −100 V, −23 A, 0,117 Ω) TO-220 | IRF4905 (−55 V, RDS(on) lebih kecil, tetapi gate lebih berat) | VDS ≥ 55 V, ID ≥ 15 A. Tegangan kerja M1 = 12 + 19 = 31 V |
| D2 | **MBR20100CT** / MBRF20100CT (dua anoda diparalel) | SB560, SR560 | Schottky, ≥ 60 V, ≥ 5 A. Hindari 1N5822 (40 V, margin tipis) dan 1N400x (terlalu lambat) |
| L1 | **47 µH, saturasi ≥ 8 A**: lilit sendiri di toroid T106-26 (kuning-putih), ~23 lilit kawat email 1 mm | T130-26 ~24 lilit; induktor toroid jadi 47 µH 10 A | DCR ≤ 40 mΩ. Induktor kecil "47 µH 1 W" atau 3 A **tidak bisa** |
| C4 | **2 × 470 µF / 35 V low ESR** paralel + 100 nF | 1000 µF/35 V low ESR (105 °C) ×2 | Arus ripple total ≥ 2,1 A rms |
| C6 | **2 × 1000 µF / 25 V low ESR** + 100 nF | 2200 µF/25 V | Sedekat mungkin ke M1 dan D2 |
| Rload | 12 Ω / **50 W** (aluminium) | 24 Ω/25 W × 2 (untuk uji step beban) | Daya 27 W di −18 V, jadi **panas sekali** |
| - | Heatsink TO-220 ×2, isolator mika, fuse 5 A + dudukan, terminal blok | | Tab M1 = node sw, tab D2 (non-F) = katoda = node sw |

### 5.2 Kontrol

| Ref | Rekomendasi | Alternatif |
|---|---|---|
| U1–U4 | **TL074CN** DIP-14 (1 IC berisi 4 op-amp) | 2 × TL072. **Jangan LM324/LM358**, slew rate jauh terlalu lambat |
| U5 | **LM311P** DIP-8 | LM393 (lebih lambat, dan pin emitter tidak terpisah; perlu desain ulang) |
| Vref | **TL431** TO-92, kaki REF disambung ke katoda = 2,5 V, bias 1k dari +12 V | LM336-2.5 |
| Q1 / Q2 | **2N2222A / 2N2907A** | BC337 / BC327 (urutan kaki berbeda) |
| D1, D3, D4 | **1N4148** | 1N914 |
| Rpot | Potensiometer **B50K** (linear) | Trimpot multiturn 50k |
| C1, C2, C3 | 2,2 nF, 220 nF, 1 nF **film/mylar** | Keramik C0G untuk C1 & C3 |
| C5 | 2,2 µF / 25 V elco, **kaki + ke +12 V** | |
| Decoupling | 100 nF di tiap pin suplai U1–U5 + 10 µF per rel | |

### 5.3 Resistor (¼ W metal film 1 %)

| Nilai | Ref | Nilai | Ref |
|---|---|---|---|
| 10 Ω | R12 | 10 kΩ | R2, R7 |
| 470 Ω (**½ W**) | R6 | 18 kΩ | R11 (`Rlim`) |
| 1 kΩ | R5, bias TL431 | 22 kΩ | R9 |
| 1,5 kΩ | R3 | 39 kΩ | R10 |
| 4,7 kΩ | R13 | 47 kΩ | R1 |
| 6,8 kΩ | R4 | 8,2 kΩ | R8 |

`Rsrc`, `Rstep`, `S1`, dan `V3` hanya untuk simulasi, tidak perlu dibeli.

**Suplai:** +12 V minimal 4 A untuk daya, ditambah ±12 V arus kecil untuk kontrol (power supply lab dual, atau trafo CT + 7812/7912).

**Tempat mencari:** Tokopedia/Shopee dengan kata kunci nama part di atas, atau toko elektronik lokal. Toroid kuning-putih juga bisa diambil dari PSU komputer bekas. Waspadai part palsu, terutama IRF9540N dan elco "low ESR" yang sangat murah.

### 5.4 Tabel harga

Harga "Tokopedia" adalah hasil pencarian 12 Desember 2026 (link ke listing). Harga **perkiraan** adalah kisaran umum di toko online, bukan dari listing tertentu, jadi cek ulang sebelum membeli. Ongkir dan suplai daya belum termasuk.

| No | Komponen | Ref | Jml | Harga satuan | Subtotal | Sumber |
|---|---|---|---|---|---|---|
| 1 | IRF9540N (TO-220) | M1 | 1 | Rp7.800 | Rp7.800 | [Tokopedia](https://www.tokopedia.com/protronics-robotics/mosfet-irf-9540-irf9540) |
| 2 | MBRF20100CT (TO-220, isolated) | D2 | 1 | Rp7.000 | Rp7.000 | [Tokopedia](https://tokopedia.com/jualanled/diode-schottky-power-rectifier-20a-mbrf20100ct-mbrf20100) |
| 3 | TL074CN (DIP-14) | U1–U4 | 1 | Rp2.400 | Rp2.400 | [Tokopedia](https://www.tokopedia.com/arselantronik/ic-tl074cn-low-noise-jfet-tl074-quad-op-amp-dip-14) |
| 4 | LM311P (DIP-8) | U5 | 1 | Rp4.000 | Rp4.000 | [Tokopedia](https://www.tokopedia.com/easyware-id/lm311p-texas-instrument-dip-8-differential-comparator-lm311) |
| 5 | TL431 (TO-92) | Vref | 1 | Rp2.500 | Rp2.500 | [Tokopedia](https://www.tokopedia.com/elantech/tl431-original-texas-instruments-ti-precision-programmable-voltage-reference-tl431aclp-tl-431-elantech) |
| 6 | Toroid iron powder T106-26 | L1 | 1 | Rp10.000 | Rp10.000 | perkiraan |
| 7 | Kawat email 1 mm (±2 m) | L1 | 1 | Rp10.000 | Rp10.000 | perkiraan |
| 8 | Elco 470 µF / 35 V low ESR | C4 | 2 | Rp3.000 | Rp6.000 | perkiraan |
| 9 | Elco 1000 µF / 25 V low ESR | C6 | 2 | Rp3.000 | Rp6.000 | perkiraan |
| 10 | Elco 10 µF / 25 V | decoupling rel | 3 | Rp300 | Rp900 | perkiraan |
| 11 | Elco 2,2 µF / 25 V | C5 | 1 | Rp300 | Rp300 | perkiraan |
| 12 | Kapasitor keramik 100 nF | decoupling | 8 | Rp200 | Rp1.600 | perkiraan |
| 13 | Kapasitor film 2,2 nF / 220 nF / 1 nF | C1, C2, C3 | 3 | Rp1.000 | Rp3.000 | perkiraan |
| 14 | 2N2222A | Q1 | 1 | Rp500 | Rp500 | perkiraan |
| 15 | 2N2907A | Q2 | 1 | Rp500 | Rp500 | perkiraan |
| 16 | 1N4148 | D1, D3, D4 | 3 | Rp100 | Rp300 | perkiraan |
| 17 | Resistor ¼ W metal film 1 % | lihat tabel resistor | 13 | Rp150 | Rp1.950 | perkiraan |
| 18 | Resistor 470 Ω ½ W | R6 | 1 | Rp200 | Rp200 | perkiraan |
| 19 | Potensiometer B50K + knob | Rpot | 1 | Rp4.000 | Rp4.000 | perkiraan |
| 20 | Resistor 12 Ω / 50 W aluminium | Rload | 1 | Rp25.000 | Rp25.000 | perkiraan |
| 21 | Heatsink TO-220 + mika + ring isolator | M1, D2 | 2 | Rp3.500 | Rp7.000 | perkiraan |
| 22 | Fuse 5 A + dudukan | input | 1 | Rp3.000 | Rp3.000 | perkiraan |
| 23 | Terminal blok 2 pin | input, output, ±12 V | 4 | Rp1.500 | Rp6.000 | perkiraan |
| 24 | Soket IC DIP-14 + DIP-8 | U1–U5 | 1 | Rp1.500 | Rp1.500 | perkiraan |
| 25 | PCB FR4 polos 10 × 15 cm | - | 1 | Rp15.000 | Rp15.000 | perkiraan |
| | **Total** | | | | **Rp126.450** | |

Dari total itu, Rp23.700 berasal dari harga listing yang ditemukan, sisanya perkiraan. Untuk C4 yang lebih awet bisa dipakai Panasonic FM 470 µF/35 V, [listing Rp44.700](https://www.tokopedia.com/pulseindonesia/capacitor-elco-panasonic-35v-470uf-low-impedance-esr-low-esr) dengan minimal beli 3 pcs (cek apakah harga itu per pcs atau per paket).

## 6. Catatan perakitan

- **Pin TL074:** 4 = +12 V, 11 = −12 V. **Pin LM311:** 1 = GND (emitter), 2 = In+ (`vcl`), 3 = In− (`ramp`), 4 = −12 V, 5 & 6 disambung, 7 = out, 8 = +12 V.
- **IRF9540N (tampak depan):** G – D – S. Source ke +12 V, drain ke node sw.
- **Polaritas C4 terbalik dari biasanya: kaki + ke GND, kaki − ke Vout.** Salah pasang bisa meledak.
- Nyalakan ±12 V kontrol **sebelum** +12 V daya. Uji awal memakai *current limit* 0,5 A dan beban ringan.
- PCB: loop C6–M1–D2–C4 sependek mungkin; jalur daya ≥ 3 mm; ground kontrol dan daya bertemu di satu titik; jauhkan `sum`, `ramp`, dan `vc` dari node sw dan L1.
- **J1 (masukan +12 V daya): pin 1 = GND, pin 2 = +12 V.** Sengaja dibalik dari urutan biasa agar jalur daya cukup di satu layer. Ikuti tulisan `+12V` / `GND` di PCB.
- Pastikan `ramp` (sekitar −6,8 s/d +3,4 V, 52 kHz) sudah benar sebelum memasang M1. Jika puncak bawah ramp lebih tinggi dari −3,8 V, batas duty tidak bekerja; kecilkan R11.
- Ukur L1 dengan LCR meter. Jumlah lilitan dihitung dari AL 93 nH (T106-26) / 81 nH (T130-26), dan induktansi turun saat dialiri arus besar.

## 6a. PCB

![PCB 3D](kicad/fab/3d/inverting_buck_boost_kel2-top.png)

- Ukuran 150 × 100 mm, 4 lubang M3 di sudut. Tahap daya di atas, kontrol di bawah, terminal di tepi: J1 (+12 V daya) kanan, J3 (−Vout, beban luar) kiri, J2 (±12 V kontrol) bawah.
- **2 layer tanpa via dan tanpa kabel jumper.** Hampir semua jalur di **B.Cu** (bawah). Hanya net `−12V` dan `vcl` yang lewat **F.Cu** (atas, ±24 cm), karena +12 V, GND, dan −12 V harus sampai ke J2, U1, dan U5 sekaligus, dan susunan itu tidak bisa dibuat 1 layer tanpa persilangan.
- Aturan tukang PCB terpenuhi: jalur ≥ 0,8 mm (daya 3 mm, cabang 1–1,5 mm), clearance ≥ 1 mm, jarak tembaga ke tepi ≥ 1 mm, lubang terkecil 0,8 mm. DRC KiCad 0 pelanggaran, 0 belum terhubung, dan cocok dengan skematik (parity 0).
- D2 dan M1 berdiri di tepi atas dengan tab menghadap ke luar. Kotak "HEATSINK" (25 mm) di belakangnya bebas komponen dan bebas jalur atas. Kedua tab ada di node sw (berdenyut 0–30 V): jangan sentuh saat menyala, dan pakai isolator mika jika heatsink disatukan atau dipasang ke casing.
- **Untuk cetak**: kirim `kicad/fab/inverting_buck_boost_kel2-cetak-pcb.pdf` (10 halaman: spesifikasi, tiap layer 1:1, peta bor). Kalau jasa cetak menerima Gerber, lebih baik sertakan juga `kicad/fab/inverting_buck_boost_kel2-gerber.zip`.
- Transfer toner sendiri: cetak 100%. Layer bawah pakai halaman 4 (`B.Cu` **tidak** dicerminkan), layer atas pakai halaman 3 (`F.Cu` cermin), karena kertas ditempel terbalik ke tembaga.
- Jika lubang **tidak** dilapisi tembaga (non-PTH), kaki ini wajib disolder di sisi **atas dan bawah**: U1 pin 11, U5 pin 2 dan 4, J2 pin 3 (−12 V), C12 pin 2, C14 pin 2, D4 pin 1, R10 pin 2.
- PCB dibuat oleh `tools/kicad/route_pcb.sh` (posisi komponen dan jalur daya di `pcb_layout.py`, sisanya Freerouting). Setelah PCB diedit manual di KiCad, file KiCad-lah sumber utamanya; jangan jalankan skrip itu ke folder `kicad/` lagi.

## 7. Batasan simulasi

- Model IRF9540N dan LM311 adalah **pendekatan dari parameter datasheet**, bukan model resmi. TL074 memakai `UniversalOpAmp2` (GBW 3 MHz, 13 V/µs, rail 1,5 V). TL431 dimodelkan sebagai sumber 2,495 V.
- Induktor linear: saturasi inti tidak disimulasikan. Induktansi parasitik PCB juga tidak, jadi node sw nyata akan punya *ringing*. Sediakan tempat snubber RC (mis. 10 Ω + 1 nF) paralel D2.
- Tidak ada proteksi hubung-singkat output. Fuse hanya perlindungan terakhir.

## 8. Yang masih perlu dikerjakan kelompok

- [x] Layout PCB (satu papan untuk semua komponen), lihat bagian 6a
- [ ] Rakit dan ukur: ramp, gate, sw, Vout, ripple, efisiensi; bandingkan dengan tabel bagian 3
- [ ] Laporan **tulis tangan tinta biru**, A4, tanggal di setiap halaman: Teori, Percobaan, Analisa, Kesimpulan, Lampiran
- [ ] Cover diketik, gabung jadi PDF bernama `NRP NAMA`, tiap anggota upload di MyITS Classroom

Sumber rangkaian awal: simulasi CircuitJS kelompok, revisi dengan referensi +2,5 V (L 22 µH, Cc 220 nF, divider 12k + pot 60k / 10k).
