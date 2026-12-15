import math
import tempfile
import unittest
from pathlib import Path

from simulasi_kran import (
    GRAVITASI,
    KATUP_PRESET,
    KONVERSI_M3S_KE_LMIN,
    ParameterSistem,
    ekspor_dat,
    faktor_gesekan_haaland,
    hitung_aliran_pada_bukaan,
    hitung_debit_haaland,
    sapuan_parameter,
    simulasi_pengosongan_rk4,
)


class TestSimulasiKran(unittest.TestCase):
    def setUp(self) -> None:
        # Parameter kontrol sesuai Bagian 3 draft
        self.params = ParameterSistem(
            d_pipa_cm=2.54,
            panjang_pipa_m=6.0,
            faktor_gesekan=0.02,
            d_kran_cm=1.27,
            ketinggian_m=3.0,
            volume_liter=500.0,
        )

    def test_syarat_batas_nol_persen(self) -> None:
        for katup in KATUP_PRESET.values():
            hasil = hitung_aliran_pada_bukaan(self.params, katup, 0.0)
            self.assertEqual(hasil.debit_m3s, 0.0)
            self.assertEqual(hasil.debit_lmin, 0.0)
            self.assertEqual(hasil.v_kran_ms, 0.0)
            self.assertEqual(hasil.v_pipa_ms, 0.0)
            self.assertTrue(math.isinf(hasil.k_katup))

    def test_rumus_analitis_bukaan_penuh_dan_parsial(self) -> None:
        # Verifikasi manual untuk Kran Putar Ulir (Linear, K_min=2.5) pada p = 50%
        katup_linear = KATUP_PRESET["linear"]
        hasil_50 = hitung_aliran_pada_bukaan(self.params, katup_linear, 50.0)

        d_m = 2.54 / 100.0
        dk_m = 1.27 / 100.0
        ak = (math.pi / 4.0) * (dk_m ** 2)
        rugi_pipa = 0.02 * (6.0 / d_m) * ((1.27 / 2.54) ** 4)
        k_v = 2.5 / (0.5 ** 2)  # C(0.5) = 0.5 -> K_v = 10.0
        vk_expected = math.sqrt((2.0 * GRAVITASI * 3.0) / (1.0 + rugi_pipa + k_v))
        q_expected_m3s = ak * vk_expected

        self.assertAlmostEqual(hasil_50.k_katup, 10.0, places=9)
        self.assertAlmostEqual(hasil_50.v_kran_ms, vk_expected, places=9)
        self.assertAlmostEqual(hasil_50.debit_m3s, q_expected_m3s, places=12)
        self.assertAlmostEqual(
            hasil_50.debit_lmin, q_expected_m3s * KONVERSI_M3S_KE_LMIN, places=9
        )

    def test_quick_opening_lebih_besar_pada_bukaan_rendah(self) -> None:
        # Sesuai teori pada draft: kran engkol (quick-opening) membuka lebih cepat
        # dan memiliki K_min lebih kecil dibanding kran putar ulir (globe)
        for p in (10.0, 25.0, 50.0, 75.0, 100.0):
            q_linear = hitung_aliran_pada_bukaan(
                self.params, KATUP_PRESET["linear"], p
            ).debit_lmin
            q_engkol = hitung_aliran_pada_bukaan(
                self.params, KATUP_PRESET["quick_opening"], p
            ).debit_lmin
            self.assertGreater(q_engkol, q_linear)

    def test_monotonisitas_debit(self) -> None:
        for katup in KATUP_PRESET.values():
            hasil = sapuan_parameter(self.params, katup, jumlah_titik=101)
            debit = [h.debit_lmin for h in hasil]
            for i in range(1, len(debit)):
                self.assertGreaterEqual(debit[i], debit[i - 1])

    def test_batas_waktu_dinamis_menuju_tunak(self) -> None:
        # Jika tinggi air dalam tandon sangat kecil (h_air -> 0) dengan V tetap,
        # waktu pengosongan dinamis (dh/dt) harus konvergen ke waktu tunak V/Q
        params_tipis = ParameterSistem(
            d_pipa_cm=2.54,
            panjang_pipa_m=6.0,
            faktor_gesekan=0.02,
            d_kran_cm=1.27,
            ketinggian_m=3.0,
            volume_liter=500.0,
            tinggi_air_tandon_m=1e-4,
        )
        hasil = hitung_aliran_pada_bukaan(params_tipis, KATUP_PRESET["quick_opening"], 100.0)
        self.assertIsNotNone(hasil.waktu_habis_dinamis_menit)
        assert hasil.waktu_habis_dinamis_menit is not None
        self.assertAlmostEqual(
            hasil.waktu_habis_dinamis_menit,
            hasil.waktu_habis_tunak_menit,
            places=3,
        )

    def test_waktu_dinamis_lebih_lama_dari_tunak_saat_h_air_positif(self) -> None:
        # Ketika h_air > 0, muka air turun selama pengurasan sehingga debit mengecil,
        # maka waktu habis dinamis harus lebih lama dibanding asumsi head puncak konstan
        params_dinamis = ParameterSistem(
            d_pipa_cm=2.54,
            panjang_pipa_m=6.0,
            faktor_gesekan=0.02,
            d_kran_cm=1.27,
            ketinggian_m=3.0,
            volume_liter=500.0,
            tinggi_air_tandon_m=1.0,
        )
        hasil = hitung_aliran_pada_bukaan(params_dinamis, KATUP_PRESET["linear"], 100.0)
        assert hasil.waktu_habis_dinamis_menit is not None
        self.assertGreater(hasil.waktu_habis_dinamis_menit, hasil.waktu_habis_tunak_menit)

    def test_ekspor_dat(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "uji.dat"
            ekspor_dat(
                out,
                self.params,
                [KATUP_PRESET["linear"], KATUP_PRESET["quick_opening"]],
                jumlah_titik=201,
            )
            lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
            self.assertEqual(len(lines), 201)

    def test_rk4_konvergen_ke_analitis_torricelli(self) -> None:
        params_dinamis = ParameterSistem(
            d_pipa_cm=2.54,
            panjang_pipa_m=6.0,
            faktor_gesekan=0.02,
            d_kran_cm=1.27,
            ketinggian_m=3.0,
            volume_liter=500.0,
            tinggi_air_tandon_m=1.0,
        )
        for jenis in ("linear", "quick_opening"):
            katup = KATUP_PRESET[jenis]
            t_analitis = hitung_aliran_pada_bukaan(params_dinamis, katup, 100.0).waktu_habis_dinamis_menit
            assert t_analitis is not None
            t_rk4 = simulasi_pengosongan_rk4(params_dinamis, katup, 100.0, dt_detik=1.0)
            galat_relatif = abs(t_rk4 - t_analitis) / t_analitis
            self.assertLess(galat_relatif, 1e-5)

    def test_validasi_input_tidak_fisis(self) -> None:
        kasus_invalid = [
            ParameterSistem(0.0, 6.0, 0.02, 1.27, 3.0, 500.0),
            ParameterSistem(2.54, -1.0, 0.02, 1.27, 3.0, 500.0),
            ParameterSistem(2.54, 6.0, -0.01, 1.27, 3.0, 500.0),
            ParameterSistem(2.54, 6.0, 0.02, 0.0, 3.0, 500.0),
            ParameterSistem(2.54, 6.0, 0.02, 1.27, 0.0, 500.0, tinggi_air_tandon_m=0.0),
        ]
        for p_bad in kasus_invalid:
            with self.assertRaises(ValueError):
                p_bad.validasi()

    def test_batas_reynolds_haaland_konsisten(self) -> None:
        # Pada aliran laminar murni f = 64 / Re
        self.assertAlmostEqual(faktor_gesekan_haaland(1000.0, 1.5e-6, 0.0254), 0.064, places=9)
        q_haaland, re_p, f_eff = hitung_debit_haaland(self.params, KATUP_PRESET["quick_opening"], 100.0)
        self.assertGreater(q_haaland, 0.0)
        self.assertGreater(re_p, 4000.0)
        self.assertTrue(0.01 < f_eff < 0.04)


if __name__ == "__main__":
    unittest.main()
