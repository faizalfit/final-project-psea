"""make_fab_pdf.py <folder_proyek>: gabungkan PDF di fab/ jadi satu PDF siap kirim ke jasa cetak PCB.

Hanya membaca hasil export_fab.sh (tidak mengubah file KiCad). Butuh: pip install pymupdf
Semua halaman layer tetap skala 1:1 (peta bor tidak, KiCad memperbesarnya); label ditulis di luar garis tepi papan.
"""
import os
import sys
import pymupdf

N = "inverting_buck_boost_kel2"
fab = os.path.join(sys.argv[1], "fab")
MM = 72 / 25.4
pdf = lambda s: os.path.join(fab, "pdf", f"{N}-{s}.pdf")
drl = lambda s: os.path.join(fab, "gerber", f"{N}-{s}-drl_map.pdf")

# (file, dicerminkan oleh skrip ini?, judul, keterangan)
PAGES = [
    (pdf("F_Cu"), False, "F.Cu - TEMBAGA ATAS (tidak dicerminkan)", "Dilihat dari sisi atas / komponen."),
    (pdf("F_Cu"), True, "F.Cu - TEMBAGA ATAS (CERMIN)", "Untuk transfer toner layer atas: cetak halaman ini, tempel sisi toner ke tembaga."),
    (pdf("B_Cu"), False, "B.Cu - TEMBAGA BAWAH (tidak dicerminkan)",
     "Dilihat tembus dari sisi atas. Untuk transfer toner layer bawah: cetak halaman ini, tempel sisi toner ke tembaga."),
    (pdf("B_Cu_mirror"), False, "B.Cu - TEMBAGA BAWAH (CERMIN)", "Dilihat langsung dari sisi bawah / solder. Ini tampilan papan jadi."),
    (pdf("F_Mask"), False, "F.Mask - SOLDER MASK ATAS", "Hitam = bukaan mask (tanpa cat). Dilihat dari sisi atas."),
    (pdf("B_Mask"), False, "B.Mask - SOLDER MASK BAWAH", "Hitam = bukaan mask (tanpa cat). Dilihat tembus dari sisi atas."),
    (pdf("F_Silkscreen"), False, "F.Silkscreen - SABLON ATAS", "Dilihat dari sisi atas. Tidak ada sablon bawah."),
    (drl("PTH"), False, "PETA BOR - LUBANG KAKI KOMPONEN (PTH)", "Dilihat dari sisi atas. BUKAN skala 1:1, hanya untuk membaca ukuran lubang. Koordinat bor ada di file .drl."),
    (drl("NPTH"), False, "PETA BOR - LUBANG MEKANIK (NPTH, tanpa lapisan tembaga)", "Dilihat dari sisi atas. BUKAN skala 1:1, hanya untuk membaca ukuran lubang."),
]
SPEC = [
    "Jumlah layer tembaga: 2 (F.Cu atas + B.Cu bawah), tanpa via",
    "Ukuran papan: 150 x 100 mm (garis tepi = garis potong)",
    "Tebal papan: 1,6 mm",
    "Jalur minimum 0,8 mm; jarak antar tembaga minimum 1 mm",
    "Lubang kaki komponen 0,8 - 1,4 mm; lubang mekanik 2,7 / 3,2 / 3,5 mm",
    "Lubang kaki komponen sebaiknya PTH; tanpa PTH papan tetap bisa dirakit",
    "Cetak skala 100% (Actual size), jangan Fit to page.",
    "Jika bisa menerima Gerber, pakai " + N + "-gerber.zip",
]

out = pymupdf.open()
total = len(PAGES) + 1


def label(page, title, note, i):
    skala = "Peta bor, bukan skala 1:1" if title.startswith("PETA BOR") else "Skala 1:1"
    h = page.rect.height
    page.insert_text((42 * MM, h - 60 * MM), title, fontsize=13, fontname="hebo")
    page.insert_text((42 * MM, h - 54 * MM), note, fontsize=9)
    page.insert_text((42 * MM, h - 14 * MM), f"Inverting Buck-Boost Kelompok 2   |   {skala}, papan 150 x 100 mm   |   Halaman {i}/{total}", fontsize=8)


src = pymupdf.open(pdf("overview"))
out.insert_pdf(src)
p = out[0]
p.insert_text((42 * MM, 146 * MM), "GAMBARAN UMUM + SPESIFIKASI (merah = atas, biru = bawah)", fontsize=12, fontname="hebo")
for k, s in enumerate(SPEC):
    p.insert_text((42 * MM, (152 + 5.2 * k) * MM), "-  " + s, fontsize=9)

for i, (f, mirror, title, note) in enumerate(PAGES, 2):
    d = pymupdf.open(f)
    out.insert_pdf(d)
    p = out[-1]
    if mirror:
        p.clean_contents()
        x = p.get_contents()[0]
        w = p.rect.width
        out.update_stream(x, b"q -1 0 0 1 %.4f 0 cm\n" % w + out.xref_stream(x) + b"\nQ\n")
    label(p, title, note, i)

out.set_metadata({"title": "PCB Inverting Buck-Boost Kelompok 2 - siap cetak (2 layer)"})
dst = os.path.join(fab, f"{N}-cetak-pcb.pdf")
out.save(dst, garbage=3, deflate=True)
print(dst, len(out), "halaman")
