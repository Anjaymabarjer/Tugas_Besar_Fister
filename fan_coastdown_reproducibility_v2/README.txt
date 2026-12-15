FAN COAST-DOWN REPRODUCIBILITY PACKAGE (V2)

Isi folder:
- fan_coastdown_reproducible_v2.py
  Script simulasi Python. Menghasilkan empat CSV dan empat grafik.
- verify_all_17_scenarios_ode45.m
  Script MATLAB untuk verifikasi seluruh 17 skenario:
  5 skenario q dan 12 skenario beta-gamma.
- data/
  Dataset Python yang menjadi acuan pencocokan.
- figures/
  Grafik hasil Python.
- verification/scipy_independent_crosscheck_all_17.csv
  Pemeriksaan independen menggunakan SciPy solve_ivp terhadap 17 skenario.
  File ini BUKAN hasil MATLAB/ode45.
- verification/
  Direktori keluaran yang akan diisi ketika script MATLAB benar-benar dijalankan.

Cara menjalankan Python:
    python fan_coastdown_reproducible_v2.py

Cara menjalankan MATLAB:
1. Buka MATLAB.
2. Set Current Folder ke folder proyek ini.
3. Jalankan:
       verify_all_17_scenarios_ode45
4. Script akan membaca CSV Python dari ./data dan menyimpan:
   - verification/matlab_verification_summary.csv
   - verification/matlab_ode45_all_scenarios.png
   - verification/verification_status.txt

Hasil pemeriksaan independen SciPy:
- Maksimum selisih kecepatan SciPy terhadap CSV Python:
  sekitar 7.73e-11.
- Maksimum selisih percepatan untuk lima skenario q:
  sekitar 1.52e-10.
- Selisih waktu ambang analitis terhadap CSV Python:
  kurang dari 9e-16.

CATATAN PENTING:
MATLAB dan Octave tidak tersedia pada lingkungan penyusunan paket ini.
Karena itu, script MATLAB telah disiapkan dan diperiksa secara statis,
tetapi belum dieksekusi di MATLAB. Jangan menyebut hasil SciPy sebagai
hasil verifikasi ode45. Jalankan script MATLAB untuk memperoleh bukti
verifikasi MATLAB yang sebenarnya.

Semua parameter q, beta, dan gamma merupakan skenario eksplorasi
ternormalisasi, bukan parameter hasil pengukuran kipas Maspion.
