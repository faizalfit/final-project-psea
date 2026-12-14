# Skrip pembuat simulasi

Tidak diperlukan untuk membuka atau menjalankan simulasi; hanya untuk membuat ulang file.

- `gen_asc.py`: membuat `ltspice/01_ideal_circuitjs.asc` dan `ltspice/02_komponen_nyata.asc`.
- `run.sh tag nama_file "ekspresi-sed"`: menyalin folder `ltspice`, menerapkan perubahan parameter (sed), menjalankan `LTspice.exe -b`, lalu menampilkan hasil `.meas`. Path LTspice di dalamnya perlu disesuaikan.
- `raw.py`: pembaca file `.raw` biner LTspice.
- `draw.py`: menggambar skematik ke `gambar/`. `fin.py`, `pl.py`: membuat grafik hasil dari folder `sim_*`.
