#!/usr/bin/env python3
"""
Simulasi Sensitivitas Debit Aliran Air pada Sistem Tandon Gravitasi.

Mengimplementasikan penurunan rumus analitis (Persamaan Kontinuitas,
Persamaan Bernoulli dengan rugi energi Darcy-Weisbach & hambatan katup)
sesuai rancangan pemodelan fluida.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

GRAVITASI = 9.81
RHO_AIR = 998.2
VISKOSITAS_KINEMATIK = 1.004e-6
KONVERSI_M3S_KE_LMIN = 60_000.0

JenisKatup = Literal["linear", "quick_opening"]


@dataclass(frozen=True)
class ParameterSistem:
    """Parameter fisik instalasi tandon gravitasi dan perpipaan."""

    d_pipa_cm: float
    panjang_pipa_m: float
    faktor_gesekan: float
    d_kran_cm: float
    ketinggian_m: float
    volume_liter: float
    tinggi_air_tandon_m: float = 0.0

    def validasi(self) -> None:
        if self.d_pipa_cm <= 0:
            raise ValueError("Diameter pipa utama (d) harus lebih besar dari 0 cm.")
        if self.panjang_pipa_m < 0:
            raise ValueError("Panjang pipa (L) tidak boleh negatif.")
        if self.faktor_gesekan < 0:
            raise ValueError("Faktor gesekan (f) tidak boleh negatif.")
        if self.d_kran_cm <= 0:
            raise ValueError("Diameter kran (d_k) harus lebih besar dari 0 cm.")
        if self.ketinggian_m < 0:
            raise ValueError("Ketinggian tandon (h) tidak boleh negatif.")
        if self.volume_liter < 0:
            raise ValueError("Volume tandon (V) tidak boleh negatif.")
        if self.tinggi_air_tandon_m < 0:
            raise ValueError("Tinggi kolom air di dalam tandon tidak boleh negatif.")
        if self.ketinggian_m + self.tinggi_air_tandon_m <= 0:
            raise ValueError("Total ketinggian muka air terhadap kran harus > 0 m.")

    @property
    def d_pipa_m(self) -> float:
        return self.d_pipa_cm / 100.0

    @property
    def d_kran_m(self) -> float:
        return self.d_kran_cm / 100.0

    @property
    def luas_pipa_m2(self) -> float:
        return (math.pi / 4.0) * (self.d_pipa_m ** 2)

    @property
    def luas_kran_m2(self) -> float:
        return (math.pi / 4.0) * (self.d_kran_m ** 2)

    @property
    def rasio_diameter(self) -> float:
        return self.d_kran_cm / self.d_pipa_cm

    @property
    def suku_rugi_pipa(self) -> float:
        """Menghitung faktor tak berdimensi rugi gesekan pipa: f * (100*L/d) * (d_k/d)^4."""
        return (
            self.faktor_gesekan
            * (self.panjang_pipa_m / self.d_pipa_m)
            * (self.rasio_diameter ** 4)
        )

    @property
    def head_total_m(self) -> float:
        """Elevasi muka air total dari mulut kran (m)."""
        return self.ketinggian_m + self.tinggi_air_tandon_m

    @property
    def volume_m3(self) -> float:
        return self.volume_liter / 1000.0


@dataclass(frozen=True)
class SpesifikasiKatup:
    """Karakteristik mekanisme katup kran."""

    jenis: JenisKatup
    nama: str
    k_min: float

    def fungsi_bukaan(self, phi: float) -> float:
        """
        Menghitung fungsi karakteristik bukaan C(phi) untuk 0 <= phi <= 1.
        - Kran Putar Ulir (Linear): C(phi) = phi
        - Kran Engkol (Quick-Opening): C(phi) = sqrt(phi)
        """
        if phi <= 0.0:
            return 0.0
        if phi >= 1.0:
            return 1.0
        if self.jenis == "linear":
            return phi
        return math.sqrt(phi)

    def koefisien_hambatan(self, phi: float) -> float:
        """Menghitung koefisien hambatan katup K_v(phi) = K_min / [C(phi)]^2."""
        c_phi = self.fungsi_bukaan(phi)
        if c_phi <= 0.0:
            return math.inf
        return self.k_min / (c_phi ** 2)


KATUP_PRESET: dict[JenisKatup, SpesifikasiKatup] = {
    "linear": SpesifikasiKatup(
        jenis="linear",
        nama="Kran Putar Ulir (Globe Valve / Linear)",
        k_min=2.5,
    ),
    "quick_opening": SpesifikasiKatup(
        jenis="quick_opening",
        nama="Kran Engkol (Ball Valve / Quick-Opening)",
        k_min=0.2,
    ),
}


@dataclass(frozen=True)
class HasilTitikBukaan:
    """Hasil perhitungan aliran pada satu nilai persentase bukaan p (%)."""

    persen_bukaan: float
    phi: float
    c_phi: float
    k_katup: float
    v_kran_ms: float
    v_pipa_ms: float
    debit_m3s: float
    debit_lmin: float
    reynolds_pipa: float
    rezim_aliran: str
    waktu_habis_tunak_menit: float
    waktu_habis_dinamis_menit: float | None


def klasifikasi_reynolds(re_val: float) -> str:
    if re_val == 0:
        return "Diam (Q=0)"
    if re_val < 2300:
        return "Laminar"
    if re_val <= 4000:
        return "Transisi"
    return "Turbulen"


def hitung_aliran_pada_bukaan(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    persen_bukaan: float,
) -> HasilTitikBukaan:
    """
    Menghitung debit aliran air Q(p), kecepatan aliran, bilangan Reynolds,
    dan perkiraan waktu habis air tandon pada persentase bukaan p (0 - 100%).
    """
    p = max(0.0, min(100.0, float(persen_bukaan)))
    phi = p / 100.0

    if phi <= 0.0:
        return HasilTitikBukaan(
            persen_bukaan=0.0,
            phi=0.0,
            c_phi=0.0,
            k_katup=math.inf,
            v_kran_ms=0.0,
            v_pipa_ms=0.0,
            debit_m3s=0.0,
            debit_lmin=0.0,
            reynolds_pipa=0.0,
            rezim_aliran="Diam (Q=0)",
            waktu_habis_tunak_menit=math.inf,
            waktu_habis_dinamis_menit=math.inf if params.tinggi_air_tandon_m > 0 else None,
        )

    c_phi = katup.fungsi_bukaan(phi)
    k_katup = katup.koefisien_hambatan(phi)
    penyebut_rugi = 1.0 + params.suku_rugi_pipa + k_katup

    h_total = params.head_total_m
    v_k = math.sqrt((2.0 * GRAVITASI * h_total) / penyebut_rugi)

    v_p = (params.rasio_diameter ** 2) * v_k

    q_m3s = params.luas_kran_m2 * v_k
    q_lmin = q_m3s * KONVERSI_M3S_KE_LMIN

    re_pipa = (v_p * params.d_pipa_m) / VISKOSITAS_KINEMATIK
    rezim = klasifikasi_reynolds(re_pipa)

    if params.volume_liter == 0:
        t_tunak_menit = 0.0
    else:
        t_tunak_menit = params.volume_liter / q_lmin

    t_dinamis_menit: float | None = None
    if params.tinggi_air_tandon_m > 0:
        if params.volume_liter == 0:
            t_dinamis_menit = 0.0
        else:
            a_tandon = params.volume_m3 / params.tinggi_air_tandon_m
            k_sys = params.luas_kran_m2 * math.sqrt((2.0 * GRAVITASI) / penyebut_rugi)
            t_detik = (2.0 * a_tandon / k_sys) * (
                math.sqrt(params.ketinggian_m + params.tinggi_air_tandon_m)
                - math.sqrt(params.ketinggian_m)
            )
            t_dinamis_menit = t_detik / 60.0

    return HasilTitikBukaan(
        persen_bukaan=p,
        phi=phi,
        c_phi=c_phi,
        k_katup=k_katup,
        v_kran_ms=v_k,
        v_pipa_ms=v_p,
        debit_m3s=q_m3s,
        debit_lmin=q_lmin,
        reynolds_pipa=re_pipa,
        rezim_aliran=rezim,
        waktu_habis_tunak_menit=t_tunak_menit,
        waktu_habis_dinamis_menit=t_dinamis_menit,
    )


def sapuan_parameter(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    jumlah_titik: int = 201,
) -> list[HasilTitikBukaan]:
    """Melakukan sapuan persentase bukaan 0% - 100% menggunakan grid NumPy."""
    grid_persen = np.linspace(0.0, 100.0, jumlah_titik)
    return [hitung_aliran_pada_bukaan(params, katup, float(p)) for p in grid_persen]


def format_waktu(menit: float) -> str:
    if math.isinf(menit):
        return "Tak hingga"
    if menit < 1.0:
        return f"{menit * 60:.1f} detik"
    if menit < 60.0:
        return f"{menit:.2f} menit"
    jam = int(menit // 60)
    sisa_menit = menit % 60
    return f"{jam} jam {sisa_menit:.1f} mnt"


def cetak_penurunan_rumus(params: ParameterSistem, katup_list: list[SpesifikasiKatup]) -> None:
    """Menampilkan ringkasan penurunan rumus dan parameterisasi sistem."""
    print("\n" + "=" * 78)
    print("PENURUNAN RUMUS & PARAMETERISASI SISTEM")
    print("=" * 78)
    print("1. Normalisasi Satuan SI:")
    print(f"   - Diameter pipa utama : d   = {params.d_pipa_cm:.3f} cm = {params.d_pipa_m:.5f} m")
    print(f"     Luas penampang pipa : A_p = (pi/4) * d_m^2 = {params.luas_pipa_m2:.6e} m^2")
    print(f"   - Diameter kran       : d_k = {params.d_kran_cm:.3f} cm = {params.d_kran_m:.5f} m")
    print(f"     Luas penampang kran : A_k = (pi/4) * d_km^2 = {params.luas_kran_m2:.6e} m^2")
    print(f"   - Panjang pipa total  : L   = {params.panjang_pipa_m:.2f} m, faktor gesek f = {params.faktor_gesekan:.4f}")
    print(f"   - Elevasi tandon      : h   = {params.ketinggian_m:.2f} m"
          + (f" + tinggi air {params.tinggi_air_tandon_m:.2f} m = {params.head_total_m:.2f} m"
             if params.tinggi_air_tandon_m > 0 else " (muka air terhadap kran)"))
    print(f"   - Volume air tandon   : V   = {params.volume_liter:.1f} Liter ({params.volume_m3:.4f} m^3)")

    print("\n2. Hukum Kontinuitas & Bernoulli dengan Rugi Energi:")
    print(f"   - Kontinuitas   : Q = A_p * v_p = A_k * v_k  =>  v_p = ({params.rasio_diameter:.4f})^2 * v_k")
    print(f"   - Rugi pipa     : h_L,pipa = f*(L/d_m)*(d_k/d)^4 * (v_k^2 / 2g)")
    print(f"                   = {params.suku_rugi_pipa:.6f} * (v_k^2 / 2g)")
    print("   - Rugi katup    : h_L,kran = [K_min / C(phi)^2] * (v_k^2 / 2g),  phi = p/100")
    for k in katup_list:
        rumus_c = "phi" if k.jenis == "linear" else "sqrt(phi)"
        print(f"     * {k.nama}: C(phi) = {rumus_c}, K_min = {k.k_min}")
    print("\n3. Persamaan Akhir Debit Air Q(p):")
    print("   Q(p) = A_k * sqrt( 2*g*h / [1 + f*(100*L/d)*(d_k/d)^4 + K_min/C(p/100)^2] )")
    print("   Q(0) = 0  (syarat batas diskrit saat bukaan 0%)")
    print("   Q(L/menit) = Q(m^3/s) * 60.000")
    if params.tinggi_air_tandon_m > 0:
        print("   Catatan: Waktu habis tandon dihitung dalam dua model:")
        print("   - Tunak (head konstan) : t = V / Q")
        print("   - Dinamis (dh/dt != 0) : t = (2*A_tandon/k_sys) * (sqrt(h + h_air) - sqrt(h))")
    else:
        print("   Estimasi waktu habis air tandon (asumsi head konstan sesaat): t = V / Q(p)")


def cetak_tabel_hasil(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    langkah_persen: int = 10,
) -> None:
    """Mencetak tabel debit air dari bukaan 0% sampai 100% di terminal."""
    print("\n" + "-" * 78)
    print(f"HASIL SIMULASI: {katup.nama} (K_min = {katup.k_min})")
    print("-" * 78)

    ada_dinamis = params.tinggi_air_tandon_m > 0
    if ada_dinamis:
        header = (
            f"{'Bukaan':>7} | {'K_v':>9} | {'v_k (m/s)':>9} | "
            f"{'Q (m3/s)':>11} | {'Q (L/mnt)':>9} | {'Re pipa':>9} | "
            f"{'t Tunak':>13} | {'t Dinamis':>13}"
        )
    else:
        header = (
            f"{'Bukaan':>7} | {'K_v':>9} | {'v_k (m/s)':>9} | "
            f"{'Q (m3/s)':>11} | {'Q (L/mnt)':>9} | {'Re pipa':>9} | "
            f"{'Est. Habis':>14}"
        )
    print(header)
    print("-" * len(header))

    titik_persen = list(range(0, 101, langkah_persen))
    if titik_persen[-1] != 100:
        titik_persen.append(100)

    for p in titik_persen:
        res = hitung_aliran_pada_bukaan(params, katup, p)
        k_str = "inf" if math.isinf(res.k_katup) else f"{res.k_katup:9.3f}"
        t_tunak_str = format_waktu(res.waktu_habis_tunak_menit)
        if ada_dinamis and res.waktu_habis_dinamis_menit is not None:
            t_din_str = format_waktu(res.waktu_habis_dinamis_menit)
            print(
                f"{res.persen_bukaan:6.0f}% | {k_str:>9} | {res.v_kran_ms:9.3f} | "
                f"{res.debit_m3s:11.3e} | {res.debit_lmin:9.2f} | {res.reynolds_pipa:9.0f} | "
                f"{t_tunak_str:>13} | {t_din_str:>13}"
            )
        else:
            print(
                f"{res.persen_bukaan:6.0f}% | {k_str:>9} | {res.v_kran_ms:9.3f} | "
                f"{res.debit_m3s:11.3e} | {res.debit_lmin:9.2f} | {res.reynolds_pipa:9.0f} | "
                f"{t_tunak_str:>14}"
            )

    maks = hitung_aliran_pada_bukaan(params, katup, 100.0)
    print("-" * len(header))
    print(
        f"Ringkasan 100%: Q_maks = {maks.debit_lmin:.2f} L/menit "
        f"({maks.debit_m3s * 1000:.3f} L/detik), "
        f"v_k = {maks.v_kran_ms:.2f} m/s, v_p = {maks.v_pipa_ms:.2f} m/s, "
        f"Re = {maks.reynolds_pipa:.0f} ({maks.rezim_aliran})"
    )


def ekspor_dat(
    output_path: Path,
    params: ParameterSistem,
    katup_list: list[SpesifikasiKatup],
    jumlah_titik: int = 201,
) -> Path:
    """Mengekspor hasil sapuan 0-100% ke file .dat terstruktur (untuk Gnuplot/analisis)."""
    hasil_per_katup = [sapuan_parameter(params, k, jumlah_titik) for k in katup_list]

    lines = [
        "# Simulasi Debit Aliran Air Tandon Gravitasi",
        f"# d_pipa={params.d_pipa_cm} cm, L={params.panjang_pipa_m} m, f={params.faktor_gesekan}",
        f"# d_kran={params.d_kran_cm} cm, h_total={params.head_total_m} m, V={params.volume_liter} L",
    ]
    kolom = ["p_persen", "phi"]
    for k in katup_list:
        tag = k.jenis
        kolom.extend([f"Q_Lmin_{tag}", f"Q_m3s_{tag}", f"vk_ms_{tag}", f"Re_{tag}"])
    lines.append("# " + "\t".join(kolom))

    for i in range(jumlah_titik):
        p = hasil_per_katup[0][i].persen_bukaan
        phi = hasil_per_katup[0][i].phi
        row = [f"{p:.2f}", f"{phi:.4f}"]
        for hasil in hasil_per_katup:
            titik = hasil[i]
            row.extend([
                f"{titik.debit_lmin:.6f}",
                f"{titik.debit_m3s:.8e}",
                f"{titik.v_kran_ms:.6f}",
                f"{titik.reynolds_pipa:.2f}",
            ])
        lines.append("\t".join(row))

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def simpan_grafik(
    output_png: Path,
    params: ParameterSistem,
    katup_list: list[SpesifikasiKatup],
    jumlah_titik: int = 201,
) -> Path:
    """Menyimpan grafik karakteristik Q(p) ke PNG menggunakan matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.5, 5.0), dpi=150)
    for katup in katup_list:
        data = sapuan_parameter(params, katup, jumlah_titik)
        x = [d.persen_bukaan for d in data]
        y = [d.debit_lmin for d in data]
        ax.plot(x, y, linewidth=2.2, label=f"{katup.nama} ($K_{{min}}={katup.k_min}$)")

    ax.set_title(
        f"Kurva Debit Air $Q(p)$ vs Bukaan Kran "
        f"($h={params.head_total_m:.2f}$ m, $d={params.d_pipa_cm}$ cm, $d_k={params.d_kran_cm}$ cm)"
    )
    ax.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax.set_ylabel("Debit Aliran $Q$ (Liter/menit)")
    ax.set_xlim(0, 100)
    ax.set_ylim(bottom=0)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_png)
    plt.close(fig)
    return output_png


def minta_float(prompt: str, default: float, allow_zero: bool = False) -> float:
    """Meminta input angka float di terminal dengan nilai default dan validasi."""
    while True:
        teks = input(f"{prompt} [default: {default}]: ").strip().replace(",", ".")
        if teks == "":
            return default
        try:
            nilai = float(teks)
        except ValueError:
            print("  -> Masukan harus berupa angka. Silakan coba lagi.")
            continue
        if allow_zero and nilai < 0:
            print("  -> Nilai tidak boleh negatif.")
            continue
        if not allow_zero and nilai <= 0:
            print("  -> Nilai harus lebih besar dari 0.")
            continue
        return nilai


def kumpulkan_input_interaktif() -> tuple[ParameterSistem, list[SpesifikasiKatup], int, bool, bool]:
    """Menjalankan dialog input parameter di terminal."""
    print("=" * 78)
    print("SIMULASI DEBIT ALIRAN AIR TANDON GRAVITASI (0% - 100% BUKAAN KRAN)")
    print("Tekan [Enter] untuk memakai nilai uji standar (default).")
    print("=" * 78)

    d_pipa = minta_float("1. Diameter dalam pipa utama d (cm) [1 inci = 2.54]", 2.54)
    panjang_pipa = minta_float("2. Panjang total pipa distribusi L (m)", 6.0, allow_zero=True)
    faktor_f = minta_float("3. Faktor gesekan pipa Darcy f", 0.02, allow_zero=True)
    d_kran = minta_float("4. Diameter nominal kran d_k (cm) [1/2\"=1.27, 3/4\"=1.91]", 1.27)
    h_tandon = minta_float("5. Ketinggian elevasi tandon terhadap kran h (m)", 3.0)
    volume_l = minta_float("6. Volume air di dalam tandon V (Liter)", 500.0, allow_zero=True)
    h_air = minta_float(
        "7. Tinggi kolom air di dalam tandon h_air (m) [0 = abaikan dh/dt]",
        0.0,
        allow_zero=True,
    )

    print("\n8. Pilih mekanisme katup kran:")
    print("   [1] Kran Putar Ulir / Globe Valve (Linear, K_min = 2.5)")
    print("   [2] Kran Engkol / Ball Valve (Quick-Opening, K_min = 0.2)")
    print("   [3] Bandingkan Keduanya (Linear vs Quick-Opening) [default]")
    pilihan_katup = input("   Pilihan Anda [1/2/3]: ").strip()

    if pilihan_katup == "1":
        katup_list = [KATUP_PRESET["linear"]]
    elif pilihan_katup == "2":
        katup_list = [KATUP_PRESET["quick_opening"]]
    else:
        katup_list = [KATUP_PRESET["linear"], KATUP_PRESET["quick_opening"]]

    langkah_raw = input("\n9. Interval persentase bukaan pada tabel (%) [default: 10]: ").strip()
    langkah = int(langkah_raw) if langkah_raw.isdigit() and 1 <= int(langkah_raw) <= 50 else 10

    simpan_dat_ans = input("10. Ekspor data 201 titik ke file .dat (untuk Gnuplot)? [y/N]: ").strip().lower()
    simpan_png_ans = input("11. Simpan grafik kurva Q(p) ke file .png? [y/N]: ").strip().lower()

    params = ParameterSistem(
        d_pipa_cm=d_pipa,
        panjang_pipa_m=panjang_pipa,
        faktor_gesekan=faktor_f,
        d_kran_cm=d_kran,
        ketinggian_m=h_tandon,
        volume_liter=volume_l,
        tinggi_air_tandon_m=h_air,
    )
    params.validasi()
    return params, katup_list, langkah, simpan_dat_ans == "y", simpan_png_ans == "y"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulasi debit aliran air tandon gravitasi pada bukaan kran 0-100%."
    )
    parser.add_argument("--non-interaktif", action="store_true", help="Jalankan langsung tanpa prompt input.")
    parser.add_argument("--d-pipa", type=float, default=2.54, help="Diameter dalam pipa utama (cm).")
    parser.add_argument("--panjang", type=float, default=6.0, help="Panjang pipa distribusi (m).")
    parser.add_argument("--gesekan", type=float, default=0.02, help="Faktor gesekan pipa Darcy f.")
    parser.add_argument("--d-kran", type=float, default=1.27, help="Diameter kran (cm).")
    parser.add_argument("--tinggi", type=float, default=3.0, help="Ketinggian tandon dari mulut kran (m).")
    parser.add_argument("--volume", type=float, default=500.0, help="Volume air dalam tandon (Liter).")
    parser.add_argument("--tinggi-air", type=float, default=0.0, help="Tinggi kolom air di dalam tandon (m).")
    parser.add_argument(
        "--katup",
        choices=["linear", "quick_opening", "semua"],
        default="semua",
        help="Jenis katup kran.",
    )
    parser.add_argument("--langkah", type=int, default=10, help="Interval bukaan tabel (%%).")
    parser.add_argument("--ekspor-dat", type=Path, default=None, help="Path file output .dat.")
    parser.add_argument("--ekspor-png", type=Path, default=None, help="Path file output grafik .png.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.non_interaktif:
        params = ParameterSistem(
            d_pipa_cm=args.d_pipa,
            panjang_pipa_m=args.panjang,
            faktor_gesekan=args.gesekan,
            d_kran_cm=args.d_kran,
            ketinggian_m=args.tinggi,
            volume_liter=args.volume,
            tinggi_air_tandon_m=args.tinggi_air,
        )
        params.validasi()
        if args.katup == "semua":
            katup_list = [KATUP_PRESET["linear"], KATUP_PRESET["quick_opening"]]
        else:
            katup_list = [KATUP_PRESET[args.katup]]
        langkah = max(1, min(50, args.langkah))
        path_dat = args.ekspor_dat
        path_png = args.ekspor_png
    else:
        params, katup_list, langkah, mau_dat, mau_png = kumpulkan_input_interaktif()
        path_dat = Path("hasil_simulasi_debit.dat") if mau_dat else None
        path_png = Path("grafik_debit_kran.png") if mau_png else None

    cetak_penurunan_rumus(params, katup_list)
    for katup in katup_list:
        cetak_tabel_hasil(params, katup, langkah_persen=langkah)

    if path_dat is not None:
        saved_dat = ekspor_dat(path_dat, params, katup_list)
        print(f"\n[OK] Data sapuan 201 titik diekspor ke: {saved_dat.resolve()}")

    if path_png is not None:
        saved_png = simpan_grafik(path_png, params, katup_list)
        print(f"[OK] Grafik kurva debit disimpan ke: {saved_png.resolve()}")


def simulasi_pengosongan_rk4(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    persen_bukaan: float,
    dt_detik: float = 0.5,
) -> float:
    """
    Menyelesaikan ODE pengosongan dinamis Pers. (13) secara numerik menggunakan
    metode Runge-Kutta orde 4 (RK4) sebagai pembanding solusi analitis Torricelli.
    Mengembalikan waktu pengosongan dalam menit.
    """
    if dt_detik <= 0:
        raise ValueError("Langkah waktu dt_detik harus > 0.")
    if params.tinggi_air_tandon_m <= 0:
        raise ValueError("tinggi_air_tandon_m harus > 0 untuk simulasi dinamis.")
    if params.volume_liter == 0:
        return 0.0

    phi = max(0.0, min(100.0, float(persen_bukaan))) / 100.0
    if phi <= 0.0:
        return math.inf

    k_katup = katup.koefisien_hambatan(phi)
    penyebut_rugi = 1.0 + params.suku_rugi_pipa + k_katup
    k_sys = params.luas_kran_m2 * math.sqrt((2.0 * GRAVITASI) / penyebut_rugi)
    a_tandon = params.volume_m3 / params.tinggi_air_tandon_m
    koef = k_sys / a_tandon
    h_dasar = params.ketinggian_m

    def dh_dt(h_lvl: float) -> float:
        return -koef * math.sqrt(max(0.0, h_dasar + h_lvl))

    def rk4_step(h_lvl: float, dt: float) -> float:
        k1 = dh_dt(h_lvl)
        k2 = dh_dt(h_lvl + 0.5 * dt * k1)
        k3 = dh_dt(h_lvl + 0.5 * dt * k2)
        k4 = dh_dt(h_lvl + dt * k3)
        return h_lvl + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

    t_detik = 0.0
    h_lvl = params.tinggi_air_tandon_m
    max_steps = 50_000_000
    for _ in range(max_steps):
        h_next = rk4_step(h_lvl, dt_detik)
        if h_next <= 0.0:
            # Interpolasi biseksi pada langkah terakhir agar titik potong h=0 akurat
            lo, hi = 0.0, dt_detik
            for _ in range(30):
                mid = 0.5 * (lo + hi)
                if rk4_step(h_lvl, mid) > 0.0:
                    lo = mid
                else:
                    hi = mid
            t_detik += 0.5 * (lo + hi)
            break
        h_lvl = h_next
        t_detik += dt_detik
    return t_detik / 60.0


def faktor_gesekan_haaland(re_val: float, kekasaran_m: float, d_pipa_m: float) -> float:
    """
    Menghitung faktor gesekan Darcy f(Re) untuk verifikasi batas asumsi f konstan:
    laminar (64/Re), transisi (interpolasi), dan turbulen (persamaan Haaland 1983).
    """
    if re_val <= 0:
        return 0.0
    if re_val < 2300.0:
        return 64.0 / re_val

    def haaland(re_t: float) -> float:
        term = ((kekasaran_m / d_pipa_m) / 3.7) ** 1.11 + (6.9 / re_t)
        inv_sqrt_f = -1.8 * math.log10(term)
        return 1.0 / (inv_sqrt_f ** 2)

    if re_val <= 4000.0:
        f_lam = 64.0 / 2300.0
        f_turb = haaland(4000.0)
        w = (re_val - 2300.0) / (4000.0 - 2300.0)
        return (1.0 - w) * f_lam + w * f_turb
    return haaland(re_val)


def hitung_debit_haaland(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    persen_bukaan: float,
    kekasaran_m: float = 1.5e-6,
    iterasi: int = 8,
) -> tuple[float, float, float]:
    """
    Menghitung debit Q (L/menit), Re_p, dan f aktual menggunakan iterasi Haaland
    sebagai pembanding terhadap model f konstan.
    """
    p = max(0.0, min(100.0, float(persen_bukaan)))
    phi = p / 100.0
    if phi <= 0.0:
        return 0.0, 0.0, 0.0

    f_curr = params.faktor_gesekan
    q_lmin = 0.0
    re_pipa = 0.0
    for _ in range(iterasi):
        p_iter = ParameterSistem(
            d_pipa_cm=params.d_pipa_cm,
            panjang_pipa_m=params.panjang_pipa_m,
            faktor_gesekan=f_curr,
            d_kran_cm=params.d_kran_cm,
            ketinggian_m=params.ketinggian_m,
            volume_liter=params.volume_liter,
            tinggi_air_tandon_m=params.tinggi_air_tandon_m,
        )
        hasil = hitung_aliran_pada_bukaan(p_iter, katup, p)
        q_lmin = hasil.debit_lmin
        re_pipa = hasil.reynolds_pipa
        f_curr = faktor_gesekan_haaland(re_pipa, kekasaran_m, params.d_pipa_m)
    return q_lmin, re_pipa, f_curr


if __name__ == "__main__":
    main()
