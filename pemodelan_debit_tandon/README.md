# Simulasi Sensitivitas Debit Aliran Air pada Sistem Tandon Gravitasi

Proyek studi kasus terbuka dan simulasi Python untuk memodelkan serta menganalisis sensitivitas debit aliran air $Q(p)$ terhadap variasi bukaan katup ($0\text{--}100\%$), jenis mekanisme keran (*linear / globe valve* vs *quick-opening / ball valve*), dimensi pipa, elevasi tandon, serta waktu pengosongan tandon (model tunak dan dinamis).

**Penulis:** Mi'raj Fahri Abdillah dan Ardhana Rassya Racha Ramadhan  
**Afiliasi:** Departemen Teknik Instrumentasi, Fakultas Vokasi, Institut Teknologi Sepuluh Nopember (ITS)

---

## 1. Struktur Berkas

```text
pemodelan_debit_tandon/
├── simulasi_kran.py                        # Program utama simulasi (interaktif & CLI), RK4, dan Haaland
├── test_simulasi_kran.py                   # 10 unit test verifikasi model & validasi batas input
├── buat_aset_paper.py                      # Generator grafik, diagram skematik, rantai ukur, & file .dat
├── plot_debit.gp                           # Skrip Gnuplot opsional untuk ekspor grafik PDF
├── paper_tandon_gravitasi_IEEEtran.tex     # Naskah laporan ilmiah format IEEEtran
├── IEEEtran.cls                            # Kelas dokumen LaTeX IEEEtran
├── requirements.txt                        # Daftar pustaka Python yang diperlukan
├── README.md                               # Panduan penggunaan dan keterulangan hasil
├── data/                                   # Data hasil sapuan parameter (.dat)
│   ├── data_katup.dat
│   ├── data_tinggi.dat
│   ├── data_sens.dat
│   ├── data_reynolds.dat
│   ├── data_waktu.dat
│   └── data_rasio.dat
└── figures/                                # Aset gambar untuk laporan (.png)
```

---

## 2. Prasyarat dan Instalasi

Proyek ini diuji pada **Python 3.10+**. Pasang seluruh pustaka pendukung menggunakan `pip`:

```bash
pip install -r requirements.txt
```

Isi dependensi:
- `numpy` — pembentukan grid sapuan parameter (`np.linspace`)
- `matplotlib` — pembuatan grafik analisis, diagram skematik sistem, kurva galat, dan diagram rantai pengukuran
- `Pillow` & `pygments` — perenderan cuplikan kode Python dan tampilan sesi terminal untuk laporan

---

## 3. Cara Menjalankan Program

### A. Mode Interaktif (Terminal)
Jalankan skrip utama tanpa argumen; tekan **Enter** pada setiap prompt untuk memakai nilai uji standar (default):

```bash
python simulasi_kran.py
```

Program akan meminta 11 masukan berurutan:
1. Diameter dalam pipa utama $d$ (cm, default `2.54`)
2. Panjang total pipa distribusi $L$ (m, default `6.0`)
3. Faktor gesekan Darcy $f$ (tak berdimensi, default `0.02`)
4. Diameter nominal keran $d_k$ (cm, default `1.27`)
5. Ketinggian elevasi tandon terhadap mulut keran $h$ (m, default `3.0`)
6. Volume air dalam tandon $V$ (Liter, default `500.0`)
7. Tinggi kolom air dalam tandon $h_{\mathrm{air}}$ (m, default `0.0`; isi $>0$ untuk mengaktifkan model pengosongan dinamis)
8. Pilihan mekanisme katup (`1` = Linear, `2` = Quick-Opening, `3` = Keduanya)
9. Interval bukaan pada tabel keluaran (%, default `10`)
10. Opsi ekspor data sapuan 201 titik ke `.dat` (`y/N`)
11. Opsi simpan grafik kurva $Q(p)$ ke `.png` (`y/N`)

### B. Mode Non-Interaktif (CLI / Reproducible Run)
Untuk menjalankan simulasi secara langsung dan berulang dari baris perintah:

```bash
python simulasi_kran.py --non-interaktif --d-pipa 2.54 --panjang 6.0 --gesekan 0.02 --d-kran 1.27 --tinggi 3.0 --volume 500 --tinggi-air 1.0 --katup semua --langkah 20 --ekspor-dat data/hasil_uji.dat --ekspor-png figures/hasil_uji.png
```

Daftar lengkap opsi dapat dilihat dengan:

```bash
python simulasi_kran.py --help
```

---

## 4. Verifikasi Kode dan Unit Test

Jalankan seluruh rangkaian pengujian unit untuk memverifikasi syarat batas $Q(0)=0$, kecocokan dengan hitungan analitis manual, monotonisitas debit, limit waktu pengosongan dinamis menuju tunak ($h_{\mathrm{air}} \to 0$), konvergensi solver numerik **Runge-Kutta orde-4 (RK4)** terhadap solusi analitis Torricelli, konsistensi faktor gesekan **Haaland (1983)**, validasi input tak fisis (`ValueError`), dan ekspor data `.dat`:

```bash
python -m unittest -v test_simulasi_kran.py
```

Seluruh 10 skenario uji harus menghasilkan status `OK`.

---

## 5. Reproduksi Data dan Seluruh Gambar Laporan

Untuk menghasilkan ulang seluruh 6 berkas `.dat` di `data/`, 6 grafik analisis (`fig_katup.png`, `fig_tinggi.png`, `fig_sens.png`, `fig_reynolds.png`, `fig_waktu.png`, `fig_rasio.png`), diagram skematik sistem (`fig_skema_sistem.png`), grafik verifikasi galat (`fig_verifikasi_galat.png`), diagram rantai pengukuran (`fig_rantai_pengukuran.png`), serta cuplikan kode Python (`fig_kode_*.png`):

```bash
python buat_aset_paper.py
```

Jika Gnuplot terpasang dan Anda ingin membuat grafik berformat `.pdf` dari berkas `.dat`:

```bash
gnuplot plot_debit.gp
```

Kompilasi naskah laporan LaTeX (`paper_tandon_gravitasi_IEEEtran.tex`) dilakukan dengan `pdflatex` (misalnya melalui Overleaf atau distribusi TeX lokal bersama `IEEEtran.cls` dan folder `figures/`).

---

## 6. Contoh Keluaran Ringkas (Nilai Uji Default)

Dengan parameter standar ($d=2{,}54\text{ cm}$, $L=6{,}0\text{ m}$, $f=0{,}02$, $d_k=1{,}27\text{ cm}$, $h=3{,}0\text{ m}$, $V=500\text{ L}$, $h_{\mathrm{air}}=0\text{ m}$):
- **Kran Putar Ulir (Linear, $K_{\min}=2{,}5$):** $Q_{100\%} = 29{,}93\text{ L/menit}$, $v_k = 3{,}94\text{ m/s}$, $Re_p = 24\,907$ (Turbulen), $t_{\mathrm{habis}} \approx 16{,}70\text{ menit}$.
- **Kran Engkol (Quick-Opening, $K_{\min}=0{,}2$):** $Q_{100\%} = 47{,}69\text{ L/menit}$, $v_k = 6{,}27\text{ m/s}$, $Re_p = 39\,682$ (Turbulen), $t_{\mathrm{habis}} \approx 10{,}49\text{ menit}$.
- **Model Dinamis ($h_{\mathrm{air}}=1{,}0\text{ m}$):** Waktu pengosongan dinamis ($15{,}51\text{ mnt}$ ulir; $9{,}73\text{ mnt}$ engkol) lebih lama sekitar $7{,}2\%$ dibanding model tunak pada $h_{\mathrm{total}}=4{,}0\text{ m}$, dan diverifikasi dengan metode RK4 dengan galat relatif $< 10^{-10}\%$.

---

## 7. Kontribusi Penulis

| Anggota | Kontribusi Utama |
| :--- | :--- |
| **Mi'raj Fahri Abdillah** | Perumusan kasus, penurunan model fisika & persamaan energi, analisis sensitivitas numerik, dan penyusunan naskah laporan. |
| **Ardhana Rassya Racha Ramadhan** | Implementasi program Python (`simulasi_kran.py`), perancangan unit test (`test_simulasi_kran.py`), generator aset visual (`buat_aset_paper.py`), dan kajian kaitan instrumentasi. |
