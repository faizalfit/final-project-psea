"""make_fab_pdf.py <folder_proyek>: buat peta bor skala 1:1 dan satu PDF siap kirim ke jasa cetak PCB.

Hanya membaca hasil export_fab.sh (tidak mengubah file KiCad). Butuh: pip install pymupdf
Hasil: fab/pdf/*-Peta_Bor.pdf dan fab/*-cetak-pcb.pdf (hanya halaman yang perlu dikirim; versi
cermin tetap terpisah di fab/pdf). Semua halaman skala 1:1; label ditulis di luar garis tepi papan.
"""
import os
import re
import sys
import pymupdf

N = "inverting_buck_boost_kel2"
fab = os.path.join(sys.argv[1], "fab")
MM = 72 / 25.4
pdf = lambda s: os.path.join(fab, "pdf", f"{N}-{s}.pdf")

# kegunaan tiap ukuran lubang (untuk tabel di peta bor)
PAKAI = {
    0.8: "IC, transistor, TL431, NT1", 0.9: "resistor, dioda kecil, kapasitor kecil", 1.0: "elco besar C4 C6 C7 C9",
    1.2: "titik ukur TP1-TP7", 1.3: "terminal, M1, D2, fuse, potensio", 1.4: "induktor L1",
    2.7: "pasak dudukan fuse", 3.2: "baut M3 di sudut papan", 3.5: "baut tengah L1",
}


def holes():
    """[(diameter, [(x, y) mm di halaman], pth?)] dari file Excellon"""
    res = []
    for kind in ("PTH", "NPTH"):
        tools, cur = {}, None
        for line in open(os.path.join(fab, "gerber", f"{N}-{kind}.drl"), encoding="utf-8"):
            if m := re.match(r"T(\d+)C([\d.]+)", line):
                tools[m[1]] = (float(m[2]), [])
            elif m := re.match(r"T(\d+)\s*$", line):
                cur = m[1]
            elif m := re.match(r"X([-\d.]+)Y([-\d.]+)\s*$", line):
                tools[cur][1].append((float(m[1]), -float(m[2])))
            elif line.startswith("X"):
                raise SystemExit("lubang slot belum didukung: " + line)
        res += [(d, pts, kind == "PTH") for d, pts in tools.values()]
    return res


def drill_map():
    d = pymupdf.open()
    p = d.new_page(width=297 * MM, height=210 * MM)
    p.draw_rect(pymupdf.Rect(40 * MM, 40 * MM, 190 * MM, 140 * MM), width=0.1 * MM)
    x0, y = 196, 46
    p.insert_text((x0 * MM, y * MM), "Kode   Bor (mm)   Jumlah   Untuk", fontsize=8, fontname="hebo")
    hs = holes()
    for code, (dia, pts, pth) in zip("ABCDEFGHJK", hs):
        for cx, cy in pts:
            c, r = pymupdf.Point(cx * MM, cy * MM), dia / 2 * MM
            p.draw_circle(c, r, width=0.12 * MM)
            for dx, dy in ((r, 0), (0, r)):        # titik pusat untuk mata bor
                p.draw_line(c - (dx, dy), c + (dx, dy), width=0.08 * MM)
            p.insert_text((c.x + r * 0.75 + 0.15 * MM, c.y - r * 0.75), code, fontsize=4)
        y += 6
        for dx, t in ((1, code), (11, f"{dia:.1f}".replace(".", ",")), (28, str(len(pts))), (39, PAKAI[dia])):
            p.insert_text(((x0 + dx) * MM, y * MM), t, fontsize=8)
    y += 8
    p.insert_text((x0 * MM, y * MM), f"Total {sum(len(h[1]) for h in hs)} lubang", fontsize=8, fontname="hebo")
    for t in ("A - F: lubang kaki komponen (sebaiknya PTH)", "G - J: lubang mekanik, tanpa lapisan tembaga"):
        y += 5
        p.insert_text((x0 * MM, y * MM), t, fontsize=8)
    d.save(pdf("Peta_Bor"), deflate=True)
    return hs


PAGES = [   # (file, judul, keterangan)
    (pdf("F_Cu"), "F.Cu - TEMBAGA ATAS", "Hitam = tembaga. Dilihat dari sisi atas (sisi komponen), tidak dicerminkan."),
    (pdf("B_Cu"), "B.Cu - TEMBAGA BAWAH", "Hitam = tembaga. Dilihat TEMBUS dari sisi atas, tidak dicerminkan."),
    (pdf("F_Mask"), "F.Mask - SOLDER MASK ATAS", "Hitam = bukaan mask (tanpa cat). Dilihat dari sisi atas."),
    (pdf("B_Mask"), "B.Mask - SOLDER MASK BAWAH", "Hitam = bukaan mask (tanpa cat). Dilihat TEMBUS dari sisi atas, tidak dicerminkan."),
    (pdf("F_Silkscreen"), "F.Silkscreen - SABLON ATAS", "Dilihat dari sisi atas. Tidak ada sablon bawah."),
    (pdf("Peta_Bor"), "PETA BOR", "Dilihat dari sisi atas. Lingkaran = ukuran lubang sebenarnya, huruf = kode ukuran di tabel."),
]
SPEC = [
    "Jumlah layer tembaga: 2 (F.Cu atas + B.Cu bawah), tanpa via",
    "Ukuran papan: 150 x 100 mm (garis tepi = garis potong)",
    "Tebal papan: 1,6 mm",
    "Jalur minimum 0,8 mm; jarak antar tembaga minimum 1 mm",
    "Lubang kaki komponen 0,8 - 1,4 mm; lubang mekanik 2,7 / 3,2 / 3,5 mm",
    "Lubang kaki komponen sebaiknya PTH; tanpa PTH papan tetap bisa dirakit",
    "SEMUA halaman dilihat dari sisi ATAS dan belum dicerminkan",
    "Cetak skala 100% (Actual size), jangan Fit to page",
    "File Gerber tersedia bila diperlukan",
]

drill_map()
out = pymupdf.open()
total = len(PAGES) + 1


def footer(page, i):
    page.insert_text((42 * MM, page.rect.height - 14 * MM),
                     f"Inverting Buck-Boost Kelompok 2 - Rev 2   |   Skala 1:1, papan 150 x 100 mm   |   Halaman {i}/{total}", fontsize=8)


out.insert_pdf(pymupdf.open(pdf("overview")))
p = out[0]
p.insert_text((42 * MM, 146 * MM), "GAMBARAN UMUM + SPESIFIKASI (merah = atas, biru = bawah)", fontsize=12, fontname="hebo")
for k, s in enumerate(SPEC):
    p.insert_text((42 * MM, (152 + 4.8 * k) * MM), "-  " + s, fontsize=9)
for i, (f, title, note) in enumerate(PAGES, 2):
    out.insert_pdf(pymupdf.open(f))
    p = out[-1]
    h = p.rect.height
    p.insert_text((42 * MM, h - 60 * MM), title, fontsize=13, fontname="hebo")
    p.insert_text((42 * MM, h - 54 * MM), note, fontsize=9)
    footer(p, i)

out.set_metadata({"title": "PCB Inverting Buck-Boost Kelompok 2 - siap cetak (2 layer)"})
dst = os.path.join(fab, f"{N}-cetak-pcb.pdf")
out.save(dst, garbage=3, deflate=True)
print(dst, len(out), "halaman")
