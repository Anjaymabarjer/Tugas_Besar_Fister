# Skrip Gnuplot untuk menghasilkan 6 grafik sesuai folder figures/
# Pastikan file .dat sudah tersedia di folder data/ (jalankan: python buat_aset_paper.py)
# Jalankan dengan: gnuplot plot_debit.gp

set terminal pdfcairo enhanced font "Serif,11" size 14cm,10.5cm
set datafile separator "\t"
set grid lc rgb "#e5e7eb" lt 1 lw 0.8

# ==============================================================================
# 1. fig_katup: Variasi Jenis Katup & Diameter Kran (h = 3,0 m)
# ==============================================================================
set output "figures/fig_katup.pdf"
unset title
set xlabel "Persentase Bukaan Kran {/Times-Italic p} (%)"
set ylabel "Debit Aliran Air {/Times-Italic Q} (L/menit)"
set xrange [0:100]
set yrange [0:115]
set key top left box opaque

plot "data/data_katup.dat" using 1:2 with lines lw 2.0 lc rgb "#c62828" title 'Kran Engkol 3/4" (1,91 cm)', \
     "data/data_katup.dat" using 1:3 with lines lw 2.0 lc rgb "#1565c0" title 'Kran Putar Ulir 3/4" (1,91 cm)', \
     "data/data_katup.dat" using 1:4 with lines lw 2.0 lc rgb "#ef6c00" title 'Kran Engkol 1/2" (1,27 cm)', \
     "data/data_katup.dat" using 1:5 with lines lw 2.0 lc rgb "#2e7d32" title 'Kran Putar Ulir 1/2" (1,27 cm)'

# ==============================================================================
# 2. fig_tinggi: Variasi Ketinggian Tandon (h = 3,0 m vs 5,0 m, d_k = 1,27 cm)
# ==============================================================================
set output "figures/fig_tinggi.pdf"
set xlabel "Persentase Bukaan Kran {/Times-Italic p} (%)"
set ylabel "Debit Aliran Air {/Times-Italic Q} (L/menit)"
set xrange [0:100]
set yrange [0:70]
set key top left box opaque

plot "data/data_tinggi.dat" using 1:2 with lines lw 2.0 lc rgb "#c62828" title "Engkol, {/Times-Italic h} = 5,0 m", \
     "data/data_tinggi.dat" using 1:3 with lines lw 2.0 lc rgb "#ef6c00" title "Engkol, {/Times-Italic h} = 3,0 m", \
     "data/data_tinggi.dat" using 1:4 with lines lw 2.0 lc rgb "#1565c0" title "Putar Ulir, {/Times-Italic h} = 5,0 m", \
     "data/data_tinggi.dat" using 1:5 with lines lw 2.0 lc rgb "#2e7d32" title "Putar Ulir, {/Times-Italic h} = 3,0 m"

# ==============================================================================
# 3. fig_sens: Sensitivitas Debit Maksimum Q_{100%} terhadap Ketinggian h
# ==============================================================================
set output "figures/fig_sens.pdf"
set xlabel "Ketinggian Tandon {/Times-Italic h} (m)"
set ylabel "Debit Maksimum {/Times-Italic Q}_{100%} (L/menit)"
set xrange [1:10]
set yrange [0:155]
set key top left box opaque

plot "data/data_sens.dat" using 1:2 with lines lw 2.0 lc rgb "#c62828" title 'Engkol 3/4"', \
     "data/data_sens.dat" using 1:3 with lines lw 2.0 lc rgb "#1565c0" title 'Putar Ulir 3/4"', \
     "data/data_sens.dat" using 1:4 with lines lw 2.0 lc rgb "#ef6c00" title 'Engkol 1/2"', \
     "data/data_sens.dat" using 1:5 with lines lw 2.0 lc rgb "#2e7d32" title 'Putar Ulir 1/2"'

# ==============================================================================
# 4. fig_reynolds: Bilangan Reynolds Pipa Utama (h = 3,0 m)
# ==============================================================================
set output "figures/fig_reynolds.pdf"
set xlabel "Persentase Bukaan Kran {/Times-Italic p} (%)"
set ylabel "Bilangan Reynolds {/Times-Italic Re}_p (×10^3)"
set xrange [0:100]
set yrange [0:88]
set key top left box opaque maxrows 3

plot "data/data_reynolds.dat" using 1:2 with lines lw 2.0 lc rgb "#c62828" title 'Engkol 3/4"', \
     "data/data_reynolds.dat" using 1:3 with lines lw 2.0 lc rgb "#1565c0" title 'Putar Ulir 3/4"', \
     "data/data_reynolds.dat" using 1:4 with lines lw 2.0 lc rgb "#ef6c00" title 'Engkol 1/2"', \
     "data/data_reynolds.dat" using 1:5 with lines lw 2.0 lc rgb "#2e7d32" title 'Putar Ulir 1/2"', \
     2.3 with lines lw 1.3 lc rgb "#6b7280" title "Batas Laminar ({/Times-Italic Re} = 2300)", \
     4.0 with lines lw 1.3 lc rgb "#111827" title "Batas Turbulen ({/Times-Italic Re} = 4000)"

# ==============================================================================
# 5. fig_waktu: Waktu Pengosongan Tandon V = 500 L (h = 3,0 m, h_air = 1,0 m)
# ==============================================================================
set output "figures/fig_waktu.pdf"
set xlabel "Persentase Bukaan Kran {/Times-Italic p} (%)"
set ylabel "Waktu Pengosongan (menit)"
set xrange [20:100]
set yrange [0:67]
set key top right box opaque

plot "data/data_waktu.dat" using 1:2 with lines lw 2.0 dt 1 lc rgb "#1565c0" title "Ulir - Dinamis ({/Times-Italic dh/dt})", \
     "data/data_waktu.dat" using 1:3 with lines lw 2.0 dt 2 lc rgb "#64b5f6" title "Ulir - Tunak (head konstan)", \
     "data/data_waktu.dat" using 1:4 with lines lw 2.0 dt 1 lc rgb "#c62828" title "Engkol - Dinamis ({/Times-Italic dh/dt})", \
     "data/data_waktu.dat" using 1:5 with lines lw 2.0 dt 2 lc rgb "#fb8c00" title "Engkol - Tunak (head konstan)"

# ==============================================================================
# 6. fig_rasio: Suku Rugi Gesekan Pipa vs Rasio Diameter (d = 2,54 cm)
# ==============================================================================
set output "figures/fig_rasio.pdf"
set xlabel "Rasio Diameter {/Times-Italic d}_k / {/Times-Italic d}"
set ylabel "Suku Rugi Pipa {/Times-Italic f}({/Times-Italic L}/{/Times-Italic d}_m)({/Times-Italic d}_k/{/Times-Italic d})^4"
set xrange [0.25:1.0]
set yrange [0:9.9]
set key top left box opaque

set arrow 1 from 0.5, graph 0 to 0.5, graph 1 nohead lc rgb "#9ca3af" lw 1.1
set arrow 2 from 0.752, graph 0 to 0.752, graph 1 nohead lc rgb "#6b7280" lw 1.1
set label 1 '1/2"' at 0.51, 5.5 tc rgb "#374151"
set label 2 '3/4"' at 0.76, 5.5 tc rgb "#374151"

plot "data/data_rasio.dat" using 1:2 with lines lw 2.0 lc rgb "#c62828" title "{/Times-Italic L} = 12 m", \
     "data/data_rasio.dat" using 1:3 with lines lw 2.0 lc rgb "#1565c0" title "{/Times-Italic L} = 6 m", \
     "data/data_rasio.dat" using 1:4 with lines lw 2.0 lc rgb "#2e7d32" title "{/Times-Italic L} = 3 m"

unset arrow 1
unset arrow 2
unset label 1
unset label 2
unset output
