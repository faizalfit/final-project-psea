# Inverting Inductor Switching Regulator (Inverting Buck-Boost)

Final Project Perancangan Sistem Elektronika Analog, **Kelompok 2**
Batas laporan + demo: **Rabu, 23 Desember 2026, 12.00 WIB**, Lab. Elektronika Industri.

Mengubah **+12 V menjadi −3 s/d −18 V** (beban sampai 23,5 Ω / 0,77 A) dengan kontrol PWM *voltage mode*: error amplifier Type 2, **referensi +2,5 V (TL431)**, dan loop umpan balik negatif. Tidak memakai IC kontroler khusus (MC34063, TL494, dll.), sesuai ketentuan tugas: hanya op-amp, komparator, transistor, dan referensi tegangan.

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
| `tools/kicad/` | Skrip pembuat skematik/PCB KiCad + cek (`build_all.sh`, `route_pcb.sh`, `check_layout.py`, `export_fab.sh`) |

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

| Setelan (beban 23,5 Ω = 2 × 47 Ω paralel) | −18 V | −12 V | −3 V | −18 V, Vin 10,8 V |
|---|---|---|---|---|
| Vout rata-rata | −18,23 V | −12,16 V | −3,06 V | −18,23 V |
| Ripple (p-p) | 87 mV | 51 mV | 18 mV | 93 mV |
| Duty | 62 % | 52 % | 17 % | - |
| Arus puncak L1, tunak | 2,8 A | 1,8 A | 0,44 A | 3,0 A |
| Arus puncak L1, termasuk startup & step beban | 3,2 A | 2,3 A | 0,72 A | 3,3 A |
| Simpangan saat beban 47→23,5 Ω | 0,4 V | 0,9 V | 0,3 V | 0,5 V |
| Efisiensi tahap daya | 91 % | 90 % | 75 % | 91 % |

Arus di atas 3 A hanya terjadi beberapa milidetik saat beban bertambah di −18 V. Pada −3 V arus L1 sempat nol di tiap siklus (mode *discontinuous*), dan Vout berayun pelan sebelum tenang.

Frekuensi 52 kHz. Efisiensi belum termasuk daya rangkaian kontrol dan rugi inti induktor, jadi hasil ukur akan lebih rendah.

![transien](gambar/hasil_nyata_transien.png)
![switching](gambar/hasil_nyata_switching.png)

## 4. Yang diubah dari rangkaian CircuitJS, dan alasannya

| Bagian | CircuitJS | Versi nyata | Alasan |
|---|---|---|---|
| Frekuensi | ~100 kHz | ~52 kHz | Slew rate TL074 (13 V/µs) terlalu lambat. Saat dicoba dengan nilai mendekati aslinya, ramp meluber sampai menabrak rel −12 V |
| R1, R3, R4, C1 | 20k, 470, 9.5k, 1n | 47k, 1.5k, 6.8k, 2.2n | Menyesuaikan slew rate dan arus keluaran TL074 |
| L1 | 22 µH | 100 µH | Frekuensi lebih rendah, dan arus puncak saat tunak harus di bawah 3 A supaya bisa memakai **toroid jadi 3 A** yang dijual umum |
| Beban maksimum | 12 Ω (1,5 A) | 23,5 Ω (0,77 A) | Dengan beban 12 Ω, arus puncak L1 5,7 A, terlalu besar untuk induktor 3 A |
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
| L1 | **100 µH 3 A, toroid jadi** (tidak perlu dililit sendiri) | 150 µH 3 A (arus puncak lebih kecil lagi) | Arus ≥ 3 A, DCR ≤ 100 mΩ. Pilih yang fisiknya besar; yang kecil (±12 mm) cepat panas dan induktansinya turun di arus tinggi |
| C4 | **2 × 470 µF / 35 V low ESR** paralel + 100 nF | 1000 µF/35 V low ESR (105 °C) ×2 | Arus ripple total ≥ 1,1 A rms |
| C6 | **2 × 1000 µF / 25 V low ESR** + 100 nF | 2200 µF/25 V | Sedekat mungkin ke M1 dan D2 |
| Rload | **2 × 47 Ω / 25 W** (aluminium), dipasang paralel = 23,5 Ω | 2 × 12 Ω / 50 W **seri** = 24 Ω | Daya 14 W di −18 V (7 W per resistor), jadi tetap **panas**. Jangan di bawah 23,5 Ω, karena arus L1 bisa melewati 3 A |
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
| 10 Ω | R12, R14 (snubber) | 10 kΩ | R2, R7 |
| 470 Ω (**½ W**) | R6 | 18 kΩ | R11 (`Rlim`) |
| 1 kΩ | R5, bias TL431 | 22 kΩ | R9 |
| 1,5 kΩ | R3 | 39 kΩ | R10 |
| 4,7 kΩ | R13 | 47 kΩ | R1 |
| 6,8 kΩ | R4 | 8,2 kΩ | R8 |

`Rsrc`, `Rstep`, `S1`, dan `V3` hanya untuk simulasi, tidak perlu dibeli.

**Suplai:** +12 V minimal 2 A untuk daya, ditambah ±12 V arus kecil untuk kontrol (power supply lab dual, atau trafo CT + 7812/7912).

**Tempat mencari:** Tokopedia/Shopee dengan kata kunci nama part di atas, atau toko elektronik lokal. Semua komponen adalah barang jadi, tidak ada yang dililit sendiri. Waspadai part palsu, terutama IRF9540N dan elco "low ESR" yang sangat murah.

### 5.4 Tabel harga

Harga "Tokopedia" adalah hasil pencarian 12 Desember 2026 (link ke listing). Harga **perkiraan** adalah kisaran umum di toko online, bukan dari listing tertentu, jadi cek ulang sebelum membeli. Ongkir, suplai daya, dan ongkos cetak PCB belum termasuk.

| No | Komponen | Ref | Jml | Harga satuan | Subtotal | Sumber |
|---|---|---|---|---|---|---|
| 1 | IRF9540N (TO-220) | M1 | 1 | Rp7.800 | Rp7.800 | [Tokopedia](https://www.tokopedia.com/protronics-robotics/mosfet-irf-9540-irf9540) |
| 2 | MBRF20100CT (TO-220, isolated) | D2 | 1 | Rp7.000 | Rp7.000 | [Tokopedia](https://tokopedia.com/jualanled/diode-schottky-power-rectifier-20a-mbrf20100ct-mbrf20100) |
| 3 | TL074CN (DIP-14) | U1–U4 | 1 | Rp2.400 | Rp2.400 | [Tokopedia](https://www.tokopedia.com/arselantronik/ic-tl074cn-low-noise-jfet-tl074-quad-op-amp-dip-14) |
| 4 | LM311P (DIP-8) | U5 | 1 | Rp4.000 | Rp4.000 | [Tokopedia](https://www.tokopedia.com/easyware-id/lm311p-texas-instrument-dip-8-differential-comparator-lm311) |
| 5 | TL431 (TO-92) | Vref | 1 | Rp2.500 | Rp2.500 | [Tokopedia](https://www.tokopedia.com/elantech/tl431-original-texas-instruments-ti-precision-programmable-voltage-reference-tl431aclp-tl-431-elantech) |
| 6 | Induktor toroid jadi 100 µH 3 A | L1 | 1 | Rp10.000 | Rp10.000 | perkiraan |
| 7 | Elco 470 µF / 35 V low ESR | C4 | 2 | Rp3.000 | Rp6.000 | perkiraan |
| 8 | Elco 1000 µF / 25 V low ESR | C6 | 2 | Rp3.000 | Rp6.000 | perkiraan |
| 9 | Elco 10 µF / 25 V | decoupling rel | 3 | Rp300 | Rp900 | perkiraan |
| 10 | Elco 2,2 µF / 25 V | C5 | 1 | Rp300 | Rp300 | perkiraan |
| 11 | Kapasitor keramik 100 nF | C8, C10–C14, C18 (+1 cadangan) | 8 | Rp200 | Rp1.600 | perkiraan |
| 12 | Kapasitor film 2,2 nF / 220 nF / 1 nF / 1 nF 100 V | C1, C2, C3, C19 (snubber) | 4 | Rp1.000 | Rp4.000 | perkiraan |
| 13 | 2N2222A | Q1 | 1 | Rp500 | Rp500 | perkiraan |
| 14 | 2N2907A | Q2 | 1 | Rp500 | Rp500 | perkiraan |
| 15 | 1N4148 | D1, D3, D4 | 3 | Rp100 | Rp300 | perkiraan |
| 16 | Resistor ¼ W metal film 1 % | lihat tabel resistor | 14 | Rp150 | Rp2.100 | perkiraan |
| 17 | Resistor 470 Ω ½ W | R6 | 1 | Rp200 | Rp200 | perkiraan |
| 18 | Potensiometer B50K + knob | Rpot | 1 | Rp4.000 | Rp4.000 | perkiraan |
| 19 | Resistor 47 Ω / 25 W aluminium | Rload (paralel) | 2 | Rp10.000 | Rp20.000 | perkiraan |
| 20 | Heatsink TO-220 + mika + ring isolator | M1, D2 | 2 | Rp3.500 | Rp7.000 | perkiraan |
| 21 | Sekring (fuse) kaca 5 A 5 × 20 mm + dudukan PCB | F1 (input +12 V) | 1 | Rp3.000 | Rp3.000 | perkiraan |
| 22 | Terminal blok jarak 5,08 mm: 2 × 2 pin + 1 × 3 pin | J1, J3 (2 pin), J2 (3 pin) | 3 | Rp1.500 | Rp4.500 | perkiraan |
| 23 | Soket IC DIP-14 + DIP-8 | U1–U5 | 1 | Rp1.500 | Rp1.500 | perkiraan |
| 24 | Jasa cetak PCB 2 layer 150 × 100 mm | - | 1 | sesuai jasa cetak | belum dihitung | - |
| | **Total tanpa PCB** | | | | **Rp96.100** | |

Dari total itu, Rp23.700 berasal dari harga listing yang ditemukan, sisanya perkiraan. Untuk C4 yang lebih awet bisa dipakai Panasonic FM 470 µF/35 V, [listing Rp44.700](https://www.tokopedia.com/pulseindonesia/capacitor-elco-panasonic-35v-470uf-low-impedance-esr-low-esr) dengan minimal beli 3 pcs (cek apakah harga itu per pcs atau per paket).

## 6. Catatan perakitan

- **Pin TL074:** 4 = +12 V, 11 = −12 V. **Pin LM311:** 1 = GND (emitter), 2 = In+ (`vcl`), 3 = In− (`ramp`), 4 = −12 V, 5 & 6 disambung, 7 = out, 8 = +12 V.
- **IRF9540N (tampak depan):** G – D – S. Source ke +12 V, drain ke node sw.
- **Polaritas C4 terbalik dari biasanya: kaki + ke GND, kaki − ke Vout.** Salah pasang bisa meledak.
- Nyalakan ±12 V kontrol **sebelum** +12 V daya. Uji awal memakai *current limit* 0,5 A dan beban ringan.
- PCB: loop C6–M1–D2–C4 sependek mungkin; jalur daya ≥ 3 mm; ground kontrol dan daya bertemu di satu titik; jauhkan `sum`, `ramp`, dan `vc` dari node sw dan L1.
- **J1 (masukan +12 V daya): pin 1 = GND, pin 2 = +12 V.** Sengaja dibalik dari urutan biasa agar jalur daya cukup di satu layer. Ikuti tulisan `+12V` / `GND` di PCB.
- Pastikan `ramp` (sekitar −6,8 s/d +3,4 V, 52 kHz) sudah benar sebelum memasang M1. Jika puncak bawah ramp lebih tinggi dari −3,8 V, batas duty tidak bekerja; kecilkan R11.
- Ukur L1 dengan LCR meter (sekitar 100 µH). Saat uji beban penuh, cek suhunya dan bentuk arusnya: induktansi toroid turun saat dialiri arus besar, sehingga arus puncak bisa lebih tinggi dari simulasi.
- Uji beban bertahap: pasang satu resistor 47 Ω dulu, lalu tambahkan yang kedua secara paralel.

## 6a. PCB (Rev 2)

![PCB 3D](kicad/fab/3d/inverting_buck_boost_kel2-top.png)

- Ukuran 150 × 100 mm, 4 lubang M3. Tahap daya di atas, kontrol di bawah, terminal di tepi: J1 (+12 V daya) kanan, J3 (−Vout, beban luar) kiri, J2 (±12 V kontrol) bawah.
- **2 layer, tanpa via dan tanpa kabel jumper.** Hampir semua jalur di **B.Cu** (bawah), ditambah *copper pour* GND dan PGND yang hanya bertemu di NT1. **F.Cu** (atas, ±28 cm) hanya berisi 4 penyeberangan: `+12V`, `−12V`, `vc`, dan `ss`.
- Aturan tukang PCB terpenuhi: jalur ≥ 0,8 mm (daya 3 mm), clearance ≥ 1 mm, jarak tembaga ke tepi ≥ 1 mm, lubang terkecil 0,8 mm. DRC KiCad 0 pelanggaran, 0 belum terhubung, dan semua sambungan cocok dengan skematik. Saat dicek terhadap skematik, KiCad memberi 2 peringatan untuk L1 karena nilai dan catatannya di PCB masih yang lama (47 µH); jalur tembaganya tidak terpengaruh.
- Yang diperbaiki dari Rev 1 (diukur di tembaga dengan `tools/kicad/check_layout.py`):

  | Besaran | Rev 1 | Rev 2 |
  |---|---|---|
  | Loop daya C6–M1–D2–C4 | 2.000 mm² | 617 mm² |
  | Loop frekuensi tinggi C10–M1–D2–C8 | 2.022 mm² | 455 mm² |
  | C11 → U1 pin 4 (+12 V) | 92 mm | 10 mm |
  | C12 → U1 pin 11 (−12 V) | 37 mm | 10 mm |
  | GND C14 → U5 pin 1 | 176 mm | 15 mm |
  | Jalur `vcl` ke komparator | 119 mm | 8 mm |
  | Kaki layer atas yang tertutup badan komponen | 4 | 0 |

- **Jika lubang tidak dilapisi tembaga (non-PTH)**, 9 titik ini wajib disolder di sisi **atas dan bawah**: kaki **C11 (+12V)**, **C12 (−12V)**, **C13 (+12V)**, **C14 (−12V)**, **R10 (kaki yang dekat tepi bawah papan)**, **R13 (kaki kiri, dekat R2)**, **D4 (anoda, tanpa tanda K)**, serta **TP2** dan **TP3** (isi lubangnya dengan potongan kaki resistor). Pasang komponen itu sedikit terangkat supaya solder bisa masuk. Cek dengan multimeter sebelum memasang IC.
- D2 dan M1 berdiri di tepi atas dengan tab menghadap ke luar. Pakai heatsink yang siripnya mengarah **ke luar papan**, karena C19 dan R14 ada di antara D2 dan M1. Kedua tab ada di node sw (berdenyut 0–30 V): jangan sentuh saat menyala, dan pakai isolator mika jika heatsink disatukan atau dipasang ke casing.
- **L1 memakai toroid jadi 100 µH 3 A**, padahal sablon di papan masih bertuliskan `T106 47uH`; abaikan tulisan itu. Kakinya ditekuk ke dua lubang yang berjarak 10,16 mm (bor 1,4 mm). Rekatkan badannya dengan lem silikon. Kalau memakai lubang tengah, bautnya harus **nilon**, karena ada tembaga PGND di bawahnya.
- **Sebelum memesan**, cetak halaman 6 PDF pada skala 100% lalu cocokkan dengan part asli, terutama kaki potensio RV1 (jarak 5 mm, lubang 1,3 mm), dudukan fuse F1 (jarak kaki 22,5 mm), dan L1.
- **Untuk cetak**: kirim `kicad/fab/inverting_buck_boost_kel2-cetak-pcb.pdf` (7 halaman skala 1:1: spesifikasi, F.Cu, B.Cu, F.Mask, B.Mask, F.Silkscreen, peta bor). Kalau jasa cetak menerima Gerber, lebih baik sertakan juga `kicad/fab/inverting_buck_boost_kel2-gerber.zip`.
- Transfer toner sendiri: cetak 100%. Layer bawah pakai `kicad/fab/pdf/*-B_Cu.pdf` (**tidak** dicerminkan), layer atas pakai `*-F_Cu_mirror.pdf` (cermin), karena kertas ditempel terbalik ke tembaga.
- PCB dibuat oleh `tools/kicad/route_pcb.sh` dari `pcb_layout.py` (posisi komponen dan semua jalur). Setelah PCB diedit manual di KiCad, file KiCad-lah sumber utamanya; jangan jalankan skrip itu ke folder `kicad/` lagi.

## 7. Batasan simulasi

- Model IRF9540N dan LM311 adalah **pendekatan dari parameter datasheet**, bukan model resmi. TL074 memakai `UniversalOpAmp2` (GBW 3 MHz, 13 V/µs, rail 1,5 V). TL431 dimodelkan sebagai sumber 2,495 V.
- Induktor linear: saturasi inti tidak disimulasikan, dan resistansi L1 diasumsikan 80 mΩ. Induktansi parasitik PCB juga tidak, jadi node sw nyata akan punya *ringing*. Tempat snubber RC (R14 10 Ω + C19 1 nF, paralel D2) sudah ada di PCB.
- Tidak ada proteksi hubung-singkat output. Fuse hanya perlindungan terakhir.

## 8. Yang masih perlu dikerjakan kelompok

- [x] Layout PCB (satu papan untuk semua komponen), lihat bagian 6a
- [ ] Rakit dan ukur: ramp, gate, sw, Vout, ripple, efisiensi; bandingkan dengan tabel bagian 3
- [ ] Laporan **tulis tangan tinta biru**, A4, tanggal di setiap halaman: Teori, Percobaan, Analisa, Kesimpulan, Lampiran
- [ ] Cover diketik, gabung jadi PDF bernama `NRP NAMA`, tiap anggota upload di MyITS Classroom

Sumber rangkaian awal: simulasi CircuitJS kelompok, revisi dengan referensi +2,5 V (L 22 µH, Cc 220 nF, divider 12k + pot 60k / 10k).
