#!/usr/bin/env python3
"""
Menghasilkan seluruh aset gambar (grafik perbandingan, foto kode Python bersih,
dan foto tampilan input terminal) untuk paper LaTeX pemodelan fluida.
"""

from __future__ import annotations

import io
import math
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patches
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

from simulasi_kran import (
    GRAVITASI,
    KATUP_PRESET,
    ParameterSistem,
    hitung_aliran_pada_bukaan,
    hitung_debit_haaland,
    sapuan_parameter,
    simulasi_pengosongan_rk4,
)

OUT_DIR = Path(__file__).parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

POTONGAN_KODE_SIMULASI: list[tuple[int, int]] = [
    (20, 23),
    (58, 76),
    (78, 94),
    (105, 138),
    (159, 166),
    (178, 195),
    (197, 207),
    (209, 215),
    (217, 228),
    (246, 253),
]


def setup_matplotlib_style() -> None:
    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 10,
        "axes.titlesize": 10.5,
        "axes.labelsize": 10,
        "legend.fontsize": 8.5,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    })


def buat_grafik_utama() -> Path:
    """Gambar 1: Perbandingan utama bukaan kran (0-100%) terhadap laju debit air (garis solid tipis tanpa titik)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.4), sharey=False)

    # Panel (a): Variasi jenis katup & diameter kran pada h = 3.0 m
    skenario_a = [
        ("Kran Engkol 3/4\" (1,91 cm)", 1.91, "quick_opening", "#c62828"),
        ("Kran Putar Ulir 3/4\" (1,91 cm)", 1.91, "linear", "#1565c0"),
        ("Kran Engkol 1/2\" (1,27 cm)", 1.27, "quick_opening", "#ef6c00"),
        ("Kran Putar Ulir 1/2\" (1,27 cm)", 1.27, "linear", "#2e7d32"),
    ]
    for label, dk, jenis, warna in skenario_a:
        p = ParameterSistem(2.54, 6.0, 0.02, dk, 3.0, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax1.plot(
            [d.persen_bukaan for d in data],
            [d.debit_lmin for d in data],
            color=warna,
            linestyle="-",
            linewidth=1.25,
            label=label,
        )

    ax1.set_title("(a) Variasi Jenis Katup & Diameter Kran ($h = 3{,}0$ m)")
    ax1.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax1.set_ylabel("Debit Aliran Air $Q$ (L/menit)")
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 115)
    ax1.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax1.legend(loc="upper left", frameon=True)

    # Panel (b): Variasi ketinggian tandon h = 3.0 m vs 5.0 m untuk d_k = 1.27 cm
    skenario_b = [
        ("Engkol, $h = 5{,}0$ m", 5.0, "quick_opening", "#c62828"),
        ("Engkol, $h = 3{,}0$ m", 3.0, "quick_opening", "#ef6c00"),
        ("Putar Ulir, $h = 5{,}0$ m", 5.0, "linear", "#1565c0"),
        ("Putar Ulir, $h = 3{,}0$ m", 3.0, "linear", "#2e7d32"),
    ]
    for label, h_val, jenis, warna in skenario_b:
        p = ParameterSistem(2.54, 6.0, 0.02, 1.27, h_val, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax2.plot(
            [d.persen_bukaan for d in data],
            [d.debit_lmin for d in data],
            color=warna,
            linestyle="-",
            linewidth=1.25,
            label=label,
        )

    ax2.set_title("(b) Variasi Ketinggian Tandon ($d_k = 1{,}27$ cm)")
    ax2.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax2.set_ylabel("Debit Aliran Air $Q$ (L/menit)")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 70)
    ax2.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax2.legend(loc="upper left", frameon=True)

    fig.tight_layout()
    out_path = OUT_DIR / "fig1_debit_vs_bukaan.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def buat_grafik_besaran_lainnya() -> Path:
    """Gambar 2: Perbandingan besaran fisis lainnya dengan garis solid tipis tanpa titik."""
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 8.2))
    ax_h, ax_re, ax_t, ax_rugi = axes.flat

    # (a) Pengaruh ketinggian tandon h terhadap debit maksimum Q(100%)
    h_grid = np.linspace(1.0, 10.0, 100)
    kurva_h = [
        ("Engkol 3/4\"", 1.91, "quick_opening", "#c62828"),
        ("Putar Ulir 3/4\"", 1.91, "linear", "#1565c0"),
        ("Engkol 1/2\"", 1.27, "quick_opening", "#ef6c00"),
        ("Putar Ulir 1/2\"", 1.27, "linear", "#2e7d32"),
    ]
    for label, dk, jenis, warna in kurva_h:
        q_vals = [
            hitung_aliran_pada_bukaan(
                ParameterSistem(2.54, 6.0, 0.02, dk, float(hv), 500.0),
                KATUP_PRESET[jenis],
                100.0,
            ).debit_lmin
            for hv in h_grid
        ]
        ax_h.plot(h_grid, q_vals, color=warna, linestyle="-", linewidth=1.25, label=label)
    ax_h.set_title("(a) Sensitivitas Debit Maksimum terhadap Ketinggian $h$")
    ax_h.set_xlabel("Ketinggian Tandon $h$ (m)")
    ax_h.set_ylabel("Debit Maksimum $Q_{100\\%}$ (L/menit)")
    ax_h.set_xlim(1, 10)
    ax_h.set_ylim(bottom=0)
    ax_h.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax_h.legend(loc="upper left", frameon=True)

    # (b) Bilangan Reynolds pipa utama vs bukaan p (%)
    for label, dk, jenis, warna in kurva_h:
        p = ParameterSistem(2.54, 6.0, 0.02, dk, 3.0, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax_re.plot(
            [d.persen_bukaan for d in data],
            [d.reynolds_pipa / 1000.0 for d in data],
            color=warna,
            linestyle="-",
            linewidth=1.25,
            label=label,
        )
    ax_re.axhline(2.3, color="#6b7280", linestyle="-", linewidth=0.85, label="Batas Laminar ($Re=2300$)")
    ax_re.axhline(4.0, color="#111827", linestyle="-", linewidth=0.85, label="Batas Turbulen ($Re=4000$)")
    ax_re.set_title("(b) Bilangan Reynolds Pipa Utama ($h = 3{,}0$ m)")
    ax_re.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax_re.set_ylabel("Bilangan Reynolds $Re_p$ ($\\times 10^3$)")
    ax_re.set_xlim(0, 100)
    ax_re.set_ylim(0, 88)
    ax_re.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax_re.legend(loc="upper left", ncol=2, frameon=True, fontsize=7.6)

    # (c) Perbandingan waktu pengosongan tandon Tunak vs Dinamis (V=500 L, h=3.0 m, h_air=1.0 m)
    p_din = ParameterSistem(2.54, 6.0, 0.02, 1.27, 3.0, 500.0, tinggi_air_tandon_m=1.0)
    p_grid = np.linspace(20.0, 100.0, 81)
    t_tunak_lin, t_din_lin = [], []
    t_tunak_eng, t_din_eng = [], []
    for pv in p_grid:
        hl = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["linear"], float(pv))
        he = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["quick_opening"], float(pv))
        t_tunak_lin.append(hl.waktu_habis_tunak_menit)
        t_din_lin.append(hl.waktu_habis_dinamis_menit)
        t_tunak_eng.append(he.waktu_habis_tunak_menit)
        t_din_eng.append(he.waktu_habis_dinamis_menit)

    ax_t.plot(p_grid, t_din_lin, color="#1565c0", linestyle="-", linewidth=1.25, label="Ulir - Dinamis ($dh/dt$)")
    ax_t.plot(p_grid, t_tunak_lin, color="#64b5f6", linestyle="-", linewidth=1.25, label="Ulir - Tunak (head konstan)")
    ax_t.plot(p_grid, t_din_eng, color="#c62828", linestyle="-", linewidth=1.25, label="Engkol - Dinamis ($dh/dt$)")
    ax_t.plot(p_grid, t_tunak_eng, color="#fb8c00", linestyle="-", linewidth=1.25, label="Engkol - Tunak (head konstan)")
    ax_t.set_title("(c) Waktu Habis Tandon $V = 500$ L ($h=3$ m, $h_{\\mathrm{air}}=1$ m)")
    ax_t.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax_t.set_ylabel("Waktu Pengosongan (menit)")
    ax_t.set_xlim(20, 100)
    ax_t.set_ylim(bottom=0)
    ax_t.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax_t.legend(loc="upper right", frameon=True, fontsize=8)

    # (d) Pengaruh rasio diameter d_k / d terhadap koefisien rugi pipa f*(L/d)*(d_k/d)^4
    rasio = np.linspace(0.25, 1.0, 100)
    for L_val, warna in [(12.0, "#c62828"), (6.0, "#1565c0"), (3.0, "#2e7d32")]:
        faktor_pipa = 0.02 * (L_val / 0.0254) * (rasio ** 4)
        ax_rugi.plot(rasio, faktor_pipa, color=warna, linestyle="-", linewidth=1.25, label=f"$L = {L_val:.0f}$ m")
    ax_rugi.axvline(0.5, color="#9ca3af", linestyle="-", linewidth=0.8)
    ax_rugi.axvline(0.752, color="#6b7280", linestyle="-", linewidth=0.8)
    ax_rugi.text(0.51, 5.5, "1/2\"", fontsize=8.5, color="#374151")
    ax_rugi.text(0.76, 5.5, "3/4\"", fontsize=8.5, color="#374151")
    ax_rugi.set_title("(d) Suku Rugi Gesekan Pipa vs Rasio Diameter ($d=2{,}54$ cm)")
    ax_rugi.set_xlabel("Rasio Diameter $d_k / d$")
    ax_rugi.set_ylabel("Suku Rugi Pipa $f(L/d_{\\mathrm{m}})(d_k/d)^4$")
    ax_rugi.set_xlim(0.25, 1.0)
    ax_rugi.set_ylim(bottom=0)
    ax_rugi.grid(True, linestyle="-", linewidth=0.4, alpha=0.25)
    ax_rugi.legend(loc="upper left", frameon=True)

    fig.tight_layout()
    out_path = OUT_DIR / "fig2_perbandingan_besaran.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def buat_grafik_terpisah_paper() -> list[Path]:
    """Menghasilkan 6 grafik individu PNG sesuai referensi LaTeX (fig_katup..fig_rasio)."""
    outputs: list[Path] = []

    # 1. fig_katup.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    skenario_a = [
        ("Kran Engkol 3/4\" (1,91 cm)", 1.91, "quick_opening", "#c62828"),
        ("Kran Putar Ulir 3/4\" (1,91 cm)", 1.91, "linear", "#1565c0"),
        ("Kran Engkol 1/2\" (1,27 cm)", 1.27, "quick_opening", "#ef6c00"),
        ("Kran Putar Ulir 1/2\" (1,27 cm)", 1.27, "linear", "#2e7d32"),
    ]
    for label, dk, jenis, warna in skenario_a:
        p = ParameterSistem(2.54, 6.0, 0.02, dk, 3.0, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax.plot([d.persen_bukaan for d in data], [d.debit_lmin for d in data], color=warna, linewidth=1.6, label=label)
    ax.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax.set_ylabel("Debit Aliran Air $Q$ (L/menit)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 115)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_katup.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    # 2. fig_tinggi.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    skenario_b = [
        ("Engkol, $h = 5{,}0$ m", 5.0, "quick_opening", "#c62828"),
        ("Engkol, $h = 3{,}0$ m", 3.0, "quick_opening", "#ef6c00"),
        ("Putar Ulir, $h = 5{,}0$ m", 5.0, "linear", "#1565c0"),
        ("Putar Ulir, $h = 3{,}0$ m", 3.0, "linear", "#2e7d32"),
    ]
    for label, h_val, jenis, warna in skenario_b:
        p = ParameterSistem(2.54, 6.0, 0.02, 1.27, h_val, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax.plot([d.persen_bukaan for d in data], [d.debit_lmin for d in data], color=warna, linewidth=1.6, label=label)
    ax.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax.set_ylabel("Debit Aliran Air $Q$ (L/menit)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_tinggi.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    # 3. fig_sens.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    h_grid = np.linspace(1.0, 10.0, 100)
    kurva_h = [
        ("Engkol 3/4\"", 1.91, "quick_opening", "#c62828"),
        ("Putar Ulir 3/4\"", 1.91, "linear", "#1565c0"),
        ("Engkol 1/2\"", 1.27, "quick_opening", "#ef6c00"),
        ("Putar Ulir 1/2\"", 1.27, "linear", "#2e7d32"),
    ]
    for label, dk, jenis, warna in kurva_h:
        q_vals = [
            hitung_aliran_pada_bukaan(
                ParameterSistem(2.54, 6.0, 0.02, dk, float(hv), 500.0),
                KATUP_PRESET[jenis],
                100.0,
            ).debit_lmin
            for hv in h_grid
        ]
        ax.plot(h_grid, q_vals, color=warna, linewidth=1.6, label=label)
    ax.set_xlabel("Ketinggian Tandon $h$ (m)")
    ax.set_ylabel("Debit Maksimum $Q_{100\\%}$ (L/menit)")
    ax.set_xlim(1, 10)
    ax.set_ylim(0, 155)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_sens.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    # 4. fig_reynolds.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    for label, dk, jenis, warna in kurva_h:
        p = ParameterSistem(2.54, 6.0, 0.02, dk, 3.0, 500.0)
        data = sapuan_parameter(p, KATUP_PRESET[jenis], 201)
        ax.plot([d.persen_bukaan for d in data], [d.reynolds_pipa / 1000.0 for d in data], color=warna, linewidth=1.6, label=label)
    ax.axhline(2.3, color="#6b7280", linestyle="-", linewidth=1.0, label="Batas Laminar ($Re=2300$)")
    ax.axhline(4.0, color="#111827", linestyle="-", linewidth=1.0, label="Batas Turbulen ($Re=4000$)")
    ax.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax.set_ylabel("Bilangan Reynolds $Re_p$ ($\\times 10^3$)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 88)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper left", ncol=2, frameon=True, fontsize=7.6)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_reynolds.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    # 5. fig_waktu.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    p_din = ParameterSistem(2.54, 6.0, 0.02, 1.27, 3.0, 500.0, tinggi_air_tandon_m=1.0)
    p_grid = np.linspace(20.0, 100.0, 81)
    t_tunak_lin, t_din_lin, t_tunak_eng, t_din_eng = [], [], [], []
    for pv in p_grid:
        hl = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["linear"], float(pv))
        he = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["quick_opening"], float(pv))
        t_tunak_lin.append(hl.waktu_habis_tunak_menit)
        t_din_lin.append(hl.waktu_habis_dinamis_menit)
        t_tunak_eng.append(he.waktu_habis_tunak_menit)
        t_din_eng.append(he.waktu_habis_dinamis_menit)
    ax.plot(p_grid, t_din_lin, color="#1565c0", linestyle="-", linewidth=1.6, label="Ulir - Dinamis ($dh/dt$)")
    ax.plot(p_grid, t_tunak_lin, color="#64b5f6", linestyle="--", linewidth=1.6, label="Ulir - Tunak (head konstan)")
    ax.plot(p_grid, t_din_eng, color="#c62828", linestyle="-", linewidth=1.6, label="Engkol - Dinamis ($dh/dt$)")
    ax.plot(p_grid, t_tunak_eng, color="#fb8c00", linestyle="--", linewidth=1.6, label="Engkol - Tunak (head konstan)")
    ax.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax.set_ylabel("Waktu Pengosongan (menit)")
    ax.set_xlim(20, 100)
    ax.set_ylim(0, 67)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper right", frameon=True, fontsize=8.0)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_waktu.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    # 6. fig_rasio.png
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    rasio = np.linspace(0.25, 1.0, 100)
    for L_val, warna in [(12.0, "#c62828"), (6.0, "#1565c0"), (3.0, "#2e7d32")]:
        ax.plot(rasio, 0.02 * (L_val / 0.0254) * (rasio ** 4), color=warna, linewidth=1.6, label=f"$L = {L_val:.0f}$ m")
    ax.axvline(0.5, color="#9ca3af", linestyle="-", linewidth=0.9)
    ax.axvline(0.752, color="#6b7280", linestyle="-", linewidth=0.9)
    ax.text(0.51, 5.5, "1/2\"", fontsize=8.5, color="#374151")
    ax.text(0.76, 5.5, "3/4\"", fontsize=8.5, color="#374151")
    ax.set_xlabel("Rasio Diameter $d_k / d$")
    ax.set_ylabel("Suku Rugi Pipa $f(L/d_{\\mathrm{m}})(d_k/d)^4$")
    ax.set_xlim(0.25, 1.0)
    ax.set_ylim(0, 9.9)
    ax.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    p_out = OUT_DIR / "fig_rasio.png"
    fig.savefig(p_out, bbox_inches="tight")
    plt.close(fig)
    outputs.append(p_out)

    return outputs


def buat_diagram_skema_sistem() -> Path:
    """Membuat diagram skematik fisis sistem tandon gravitasi, pipa, dan keran (Kriteria B)."""
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    # Tandon (Tangki terbuka di atas)
    tank_x, tank_y, tank_w, tank_h = 0.9, 3.0, 2.3, 2.7
    water_h = 2.0
    ax.add_patch(patches.Rectangle((tank_x, tank_y), tank_w, water_h, facecolor="#dbeafe", edgecolor="none", zorder=1))
    # Dinding tandon terbuka di atas
    ax.plot([tank_x, tank_x, tank_x + tank_w, tank_x + tank_w],
            [tank_y + tank_h, tank_y, tank_y, tank_y + tank_h],
            color="#1e293b", linewidth=2.2, zorder=3)
    # Permukaan air (Titik 1)
    surf_y = tank_y + water_h
    ax.plot([tank_x, tank_x + tank_w], [surf_y, surf_y], color="#0284c7", linewidth=2.0, zorder=2)
    ax.plot(tank_x + tank_w / 2, surf_y, "o", color="#b91c1c", markersize=6, zorder=5)
    ax.annotate("Titik (1): $P_1 = P_{\\mathrm{atm}},\\ v_1 \\approx 0$",
                xy=(tank_x + tank_w / 2, surf_y + 0.08),
                xytext=(tank_x + tank_w / 2, tank_y + tank_h + 0.22),
                ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#7f1d1d",
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.1), zorder=6)
    ax.text(tank_x + tank_w / 2, tank_y + 0.35, "Tandon\n$V,\\ A_{\\mathrm{tandon}}$",
            ha="center", va="bottom", fontsize=8.5, color="#1e3a8a")

    # Pipa vertikal turun lalu horizontal ke kanan menuju keran
    pipe_y = 1.05
    pipe_x_start = tank_x + tank_w / 2
    pipe_x_valve = 7.45
    pipe_x_end = 8.45
    # Gambar pipa sebagai garis ganda (dinding pipa)
    pw = 0.14
    # Vertikal
    ax.add_patch(patches.Rectangle((pipe_x_start - pw, pipe_y - pw), 2 * pw, tank_y - pipe_y + pw,
                                   facecolor="#e0f2fe", edgecolor="#334155", linewidth=1.4, zorder=2))
    # Horizontal
    ax.add_patch(patches.Rectangle((pipe_x_start - pw, pipe_y - pw), pipe_x_valve - pipe_x_start + pw, 2 * pw,
                                   facecolor="#e0f2fe", edgecolor="#334155", linewidth=1.4, zorder=2))
    # Sambungan belokan bersih
    ax.add_patch(patches.Rectangle((pipe_x_start - pw + 0.02, pipe_y - pw + 0.02), 2 * pw - 0.04, 2 * pw - 0.04,
                                   facecolor="#e0f2fe", edgecolor="none", zorder=3))

    # Panah kecepatan dalam pipa v_p
    ax.annotate("", xy=(5.7, pipe_y), xytext=(4.3, pipe_y),
                arrowprops=dict(arrowstyle="->", color="#0369a1", lw=1.8), zorder=4)
    ax.text(5.0, pipe_y + 0.28, "Pipa utama: $d,\\ L,\\ f,\\ v_p$\n$Re_p = v_p d_m / \\nu$",
            ha="center", va="bottom", fontsize=8.3, color="#0f172a")

    # Simbol Katup / Keran (d_k, p, K_L(phi))
    vx, vy = pipe_x_valve, pipe_y
    tri1 = patches.Polygon([[vx - 0.25, vy - 0.28], [vx - 0.25, vy + 0.28], [vx, vy]],
                           closed=True, facecolor="#fef3c7", edgecolor="#b45309", linewidth=1.6, zorder=5)
    tri2 = patches.Polygon([[vx + 0.25, vy - 0.28], [vx + 0.25, vy + 0.28], [vx, vy]],
                           closed=True, facecolor="#fef3c7", edgecolor="#b45309", linewidth=1.6, zorder=5)
    ax.add_patch(tri1)
    ax.add_patch(tri2)
    # Tuas katup
    ax.plot([vx, vx], [vy, vy + 0.48], color="#b45309", linewidth=2.0, zorder=5)
    ax.plot([vx - 0.26, vx + 0.26], [vy + 0.48, vy + 0.48], color="#b45309", linewidth=2.4, zorder=5)
    ax.text(vx, vy + 0.62, "Katup/Keran ($d_k$)\nBukaan $p$ ($\\phi=p/100$)\n$K_L(\\phi)=K_{\\min}/[C(\\phi)]^2$",
            ha="center", va="bottom", fontsize=8.2, color="#78350f")

    # Mulut keran & pancaran (Titik 2)
    ax.add_patch(patches.Rectangle((vx + 0.25, vy - 0.09), pipe_x_end - (vx + 0.25), 0.18,
                                   facecolor="#bae6fd", edgecolor="#334155", linewidth=1.3, zorder=3))
    ax.plot(pipe_x_end, vy, "o", color="#b91c1c", markersize=6, zorder=6)
    # Jet air keluar
    t_jet = np.linspace(0, 0.85, 30)
    ax.plot(pipe_x_end + t_jet, vy - 0.55 * (t_jet ** 2), color="#0284c7", linewidth=2.5, zorder=2)
    ax.annotate("", xy=(pipe_x_end + 0.72, vy), xytext=(pipe_x_end + 0.05, vy),
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.8), zorder=5)
    ax.text(pipe_x_end + 0.15, vy + 0.22, "Titik (2): $P_2 = P_{\\mathrm{atm}}$\n$v_2 = v_k,\\ Q = A_k v_k$",
            ha="left", va="bottom", fontsize=8.3, fontweight="bold", color="#7f1d1d")

    # Garis datum (z2 = 0)
    ax.plot([0.3, 9.6], [pipe_y, pipe_y], color="#64748b", linestyle=":", linewidth=1.0, zorder=1)
    ax.text(9.65, pipe_y, "Datum ($z_2=0$)", ha="left", va="center", fontsize=8.0, color="#475569")

    # Dimensi vertikal h, h_air, dan h_total
    def dim_arrow(x_pos: float, y1: float, y2: float, label: str, x_off: float = -0.1) -> None:
        ax.annotate("", xy=(x_pos, y2), xytext=(x_pos, y1),
                    arrowprops=dict(arrowstyle="<->", color="#1e293b", lw=1.2))
        ax.plot([x_pos - 0.12, x_pos + 0.12], [y1, y1], color="#1e293b", lw=1.0)
        ax.plot([x_pos - 0.12, x_pos + 0.12], [y2, y2], color="#1e293b", lw=1.0)
        ax.text(x_pos + x_off, 0.5 * (y1 + y2), label, ha="right", va="center", fontsize=8.5, color="#0f172a")

    dim_arrow(0.62, pipe_y, tank_y, "$h$", x_off=-0.08)
    dim_arrow(3.55, tank_y, surf_y, "$h_{\\mathrm{air}}$", x_off=0.52)
    ax.plot([tank_x + tank_w, 3.65], [surf_y, surf_y], color="#94a3b8", linestyle="--", lw=0.8)
    ax.plot([tank_x + tank_w, 3.65], [tank_y, tank_y], color="#94a3b8", linestyle="--", lw=0.8)

    # h_total di sisi paling kiri
    ax.plot([0.22, tank_x], [surf_y, surf_y], color="#94a3b8", linestyle="--", lw=0.8)
    dim_arrow(0.25, pipe_y, surf_y, "$h_{\\mathrm{total}}$\n$=h+h_{\\mathrm{air}}$", x_off=-0.06)

    # Anotasi panjang pipa L
    ax.annotate("", xy=(pipe_x_valve, 0.42), xytext=(pipe_x_start, 0.42),
                arrowprops=dict(arrowstyle="<->", color="#334155", lw=1.1))
    ax.text(0.5 * (pipe_x_start + pipe_x_valve), 0.20, "Panjang total pipa distribusi $L$ (vertikal + horizontal)",
            ha="center", va="center", fontsize=8.2, color="#334155")

    fig.tight_layout()
    out_path = OUT_DIR / "fig_skema_sistem.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _simulasi_euler_pengosongan(
    params: ParameterSistem,
    katup: SpesifikasiKatup,
    persen_bukaan: float,
    dt_detik: float,
) -> float:
    """Solver Euler orde-1 untuk dibandingkan galatnya terhadap RK4 & analitis."""
    phi = persen_bukaan / 100.0
    k_katup = katup.koefisien_hambatan(phi)
    penyebut_rugi = 1.0 + params.suku_rugi_pipa + k_katup
    k_sys = params.luas_kran_m2 * math.sqrt((2.0 * GRAVITASI) / penyebut_rugi)
    a_tandon = params.volume_m3 / params.tinggi_air_tandon_m
    koef = k_sys / a_tandon
    h_dasar = params.ketinggian_m

    t_detik = 0.0
    h_lvl = params.tinggi_air_tandon_m
    while h_lvl > 0.0:
        dh = -koef * math.sqrt(h_dasar + h_lvl)
        h_next = h_lvl + dh * dt_detik
        if h_next <= 0.0:
            t_detik += (h_lvl / (-dh))
            break
        h_lvl = h_next
        t_detik += dt_detik
    return t_detik / 60.0


def buat_grafik_verifikasi_galat() -> Path:
    """Grafik verifikasi numerik (Euler vs RK4 vs analitis) & batas validasi f(Re) (Kriteria D)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.2))

    # Panel (a): Konvergensi galat relatif waktu pengosongan (Euler vs RK4)
    p_din = ParameterSistem(2.54, 6.0, 0.02, 1.27, 3.0, 500.0, tinggi_air_tandon_m=1.0)
    katup_qo = KATUP_PRESET["quick_opening"]
    t_analitis = hitung_aliran_pada_bukaan(p_din, katup_qo, 100.0).waktu_habis_dinamis_menit
    assert t_analitis is not None

    dt_list = [60.0, 30.0, 10.0, 5.0, 2.0, 1.0, 0.5]
    err_euler = []
    err_rk4 = []
    for dt in dt_list:
        t_eu = _simulasi_euler_pengosongan(p_din, katup_qo, 100.0, dt)
        t_rk = simulasi_pengosongan_rk4(p_din, katup_qo, 100.0, dt_detik=dt)
        err_euler.append(max(1e-13, abs(t_eu - t_analitis) / t_analitis * 100.0))
        err_rk4.append(max(1e-13, abs(t_rk - t_analitis) / t_analitis * 100.0))

    ax1.loglog(dt_list, err_euler, "o-", color="#c62828", linewidth=1.6, markersize=5, label="Euler Orde-1 ($O(\\Delta t)$)")
    ax1.loglog(dt_list, err_rk4, "s-", color="#1565c0", linewidth=1.6, markersize=5, label="RK4 (Pers. 13, presisi mesin)")
    ax1.set_title("(a) Galat Numerik Waktu Pengosongan vs Analitis")
    ax1.set_xlabel("Langkah Waktu $\\Delta t$ (detik)")
    ax1.set_ylabel("Galat Relatif terhadap Pers. (14) (%)")
    ax1.set_ylim(1e-14, 1e1)
    ax1.grid(True, which="both", linestyle="-", linewidth=0.4, alpha=0.35)
    ax1.legend(loc="upper left", frameon=True)

    # Panel (b): Galat asumsi f=0.02 konstan terhadap model f(Re) Haaland/Laminar
    p_std = ParameterSistem(2.54, 6.0, 0.02, 1.27, 3.0, 500.0)
    p34 = ParameterSistem(2.54, 6.0, 0.02, 1.91, 3.0, 500.0)
    p_vals = np.linspace(2.0, 100.0, 50)
    kurva_galat = [
        ("Engkol 3/4\"", p34, "quick_opening", "#c62828"),
        ("Putar Ulir 3/4\"", p34, "linear", "#1565c0"),
        ("Engkol 1/2\"", p_std, "quick_opening", "#ef6c00"),
        ("Putar Ulir 1/2\"", p_std, "linear", "#2e7d32"),
    ]
    for label, par, jenis, warna in kurva_galat:
        errs = []
        for pv in p_vals:
            q_const = hitung_aliran_pada_bukaan(par, KATUP_PRESET[jenis], float(pv)).debit_lmin
            q_haal, _, _ = hitung_debit_haaland(par, KATUP_PRESET[jenis], float(pv))
            errs.append((q_const - q_haal) / q_haal * 100.0)
        ax2.plot(p_vals, errs, color=warna, linewidth=1.6, label=label)

    ax2.axhline(0.0, color="#475569", linestyle="--", linewidth=0.9)
    ax2.set_title("(b) Deviasi Model $f=0{,}02$ terhadap $f(Re_p)$ Haaland/Laminar")
    ax2.set_xlabel("Persentase Bukaan Kran $p$ (%)")
    ax2.set_ylabel("Selisih Relatif Debit $(Q_{\\mathrm{konst}}-Q_{\\mathrm{Haaland}})/Q_{\\mathrm{Haaland}}$ (%)")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(-0.8, 1.4)
    ax2.grid(True, linestyle="-", linewidth=0.4, alpha=0.35)
    ax2.legend(loc="lower right", frameon=True, fontsize=8.2)

    fig.tight_layout()
    out_path = OUT_DIR / "fig_verifikasi_galat.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def buat_diagram_rantai_pengukuran() -> Path:
    """Diagram blok rantai pengukuran instrumentasi & batas ukur soft sensor (Kriteria F)."""
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    def box(x: float, y: float, w: float, h: float, title: str, body: str) -> None:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.06",
                                      facecolor="#ffffff", edgecolor="#000000", linewidth=1.4, zorder=3)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.24, title, ha="center", va="top", fontsize=8.3, fontweight="bold", color="#000000", zorder=4)
        ax.text(x + w / 2, y + h / 2 - 0.16, body, ha="center", va="center", fontsize=7.6, color="#000000", zorder=4)

    # Baris atas: Jalur Soft Sensor (Level & Posisi Katup -> Akuisisi -> Model Python -> Output)
    box(0.2, 3.0, 2.2, 1.7, "Besaran Fisis", "1. Tinggi air $h_{\\mathrm{level}}$\n   (0--2 m)\n2. Bukaan $p$ / sudut $\\theta$\n   (0--100%)")
    box(2.9, 3.0, 2.4, 1.7, "Elemen Sensor", "Level: Ultrasonik /\nTekanan Diferensial\n($\\Delta h \\approx \\pm 5$ mm)\nPosisi: Encoder/Pot.\n($\\Delta p \\approx \\pm 1{,}5$%)")
    box(5.8, 3.0, 2.4, 1.7, "Pengkondisi & ADC", "Filter LPF + Penguat\nADC 12-bit (0--3,3 V)\nResolusi:\n$\\sim 0{,}024$% FS\nSampling: 10 Hz")
    box(8.7, 3.0, 3.0, 1.7, "Komputasi & Aktuasi", "Model Python Pers. (10)\nKeluaran: $\\hat{Q}(p,h)$\nBatas kerja valid:\n$Re_p > 4000$, $p \\geq 10$%\nFeedback: PID / On-Off")

    # Panah antar blok atas
    for x1, x2 in [(2.48, 2.82), (5.38, 5.72), (8.28, 8.62)]:
        ax.annotate("", xy=(x2, 3.85), xytext=(x1, 3.85),
                    arrowprops=dict(arrowstyle="->", color="#000000", lw=1.6), zorder=5)

    # Baris bawah: Jalur Kalibrasi & Validasi Eksperimental
    box(2.9, 0.45, 2.8, 1.55, "Sensor Pembanding (Ref.)", "Flowmeter Efek Hall / Ultrasonik\nRentang ukur: 1--60 L/menit\nDead-band bawah: $Q < 1$ L/mnt")
    box(6.5, 0.45, 5.2, 1.55, "Kalibrasi Parameter & Batas Ketidakpastian", "Regresi $K_{\\min}$ dan $C(\\phi)$ nyata dari pasangan $(p, h, Q_{\\mathrm{ref}})$\nPerambatan galat: $\\frac{\\Delta Q}{Q} \\approx \\frac{1}{2}\\frac{\\Delta h_{\\mathrm{total}}}{h_{\\mathrm{total}}} + \\left|\\frac{\\partial \\ln Q}{\\partial \\phi}\\right|\\Delta \\phi$")

    ax.annotate("", xy=(6.42, 1.22), xytext=(5.78, 1.22),
                arrowprops=dict(arrowstyle="->", color="#000000", lw=1.5), zorder=5)
    ax.annotate("", xy=(10.2, 2.92), xytext=(10.2, 2.08),
                arrowprops=dict(arrowstyle="->", color="#000000", lw=1.5, linestyle="--"), zorder=5)
    ax.text(10.32, 2.50, "Pembaruan\n$K_{\\min}, C(\\phi)$", ha="left", va="center", fontsize=7.4, color="#000000")

    fig.tight_layout()
    out_path = OUT_DIR / "fig_rantai_pengukuran.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _warna_token_vscode(ttype: Token, value: str) -> tuple[int, int, int]:
    """Memetakan token Pygments ke palet warna VS Code Dark Modern."""
    if ttype in Token.Keyword.Constant or value in {"def", "class", "and", "or", "not", "is", "lambda"}:
        return (86, 156, 214)        # Biru (#569cd6)
    if ttype in Token.Keyword:
        return (197, 134, 192)       # Ungu/magenta control flow (#c586c0)
    if ttype in Token.Name.Function or ttype in Token.Name.Decorator:
        return (220, 220, 170)       # Kuning pucat fungsi/decorator (#dcdcaa)
    if ttype in Token.Name.Builtin:
        if value in {"int", "float", "str", "bool", "list", "dict", "tuple", "set", "None"}:
            return (78, 201, 176)    # Teal tipe data (#4ec9b0)
        return (220, 220, 170)       # Kuning fungsi bawaan (#dcdcaa)
    if ttype in Token.Literal.String:
        return (206, 145, 120)       # Oranye-peach string (#ce9178)
    if ttype in Token.Literal.Number:
        return (181, 206, 168)       # Hijau muda angka (#b5cea8)
    if ttype in Token.Operator or ttype in Token.Punctuation:
        return (212, 212, 212)       # Abu terang (#d4d4d4)
    if ttype in Token.Name:
        if value.isupper() and len(value) > 1:
            return (79, 193, 255)    # Biru konstanta (#4fc1ff)
        if value and value[0].isupper():
            return (78, 201, 176)    # Teal nama kelas/tipe (#4ec9b0)
        return (156, 220, 254)       # Biru muda variabel/atribut (#9cdcfe)
    return (212, 212, 212)


def _render_vscode_dark(
    numbered_lines: list[tuple[int, str]],
    out_path: Path,
    img_w: int = 1280,
) -> Path:
    """Merender baris kode bernomor bergaya editor VS Code Dark tanpa header judul."""
    font_code = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 22)
    font_num = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 20)

    bg_color = (31, 31, 31)          # #1f1f1f
    num_color = (110, 118, 129)      # #6e7681
    guide_color = (64, 64, 64)       # #404040
    bracket_palette = [
        (255, 215, 0),
        (218, 112, 214),
        (23, 159, 255),
    ]

    line_height = 32
    pad_top = 14
    pad_bottom = 14
    num_x = 18
    code_x = 88
    img_h = pad_top + len(numbered_lines) * line_height + pad_bottom

    img = Image.new("RGB", (img_w, img_h), bg_color)
    draw = ImageDraw.Draw(img)

    char_bbox = draw.textbbox((0, 0), " ", font=font_code)
    space_w = max(1, char_bbox[2] - char_bbox[0])

    lexer = PythonLexer()
    bracket_depth = 0
    for idx, (line_no, line) in enumerate(numbered_lines):
        y = pad_top + idx * line_height
        draw.text((num_x, y + 2), f"{line_no:>3}", font=font_num, fill=num_color)

        # Garis pemandu indentasi tiap 4 spasi (seperti VS Code)
        indent_spaces = len(line) - len(line.lstrip(" "))
        for col in range(4, indent_spaces, 4):
            gx = code_x + col * space_w
            draw.line([gx, y, gx, y + line_height - 1], fill=guide_color, width=1)

        x = code_x
        for ttype, value in lex(line, lexer):
            clean_val = value.rstrip("\n")
            if not clean_val:
                continue

            if ttype in Token.Punctuation and all(ch in "()[]{}" for ch in clean_val):
                for ch in clean_val:
                    if ch in "([{":
                        color = bracket_palette[bracket_depth % len(bracket_palette)]
                        bracket_depth += 1
                    else:
                        bracket_depth = max(0, bracket_depth - 1)
                        color = bracket_palette[bracket_depth % len(bracket_palette)]
                    draw.text((x, y), ch, font=font_code, fill=color)
                    x = draw.textbbox((x, y), ch, font=font_code)[2]
                continue

            color = _warna_token_vscode(ttype, clean_val)
            draw.text((x, y), clean_val, font=font_code, fill=color)
            x = draw.textbbox((x, y), clean_val, font=font_code)[2]

    img.save(out_path, dpi=(300, 300))
    return out_path


def buat_foto_kode_python() -> Path:
    """
    Gambar 3: Render foto kode Python inti yang bersih tanpa komentar slash (//)
    maupun komentar teks di dalam blok kode agar dijelaskan deskriptif di paper.
    """
    kode_bersih = """import math

GRAVITASI = 9.81
VISKOSITAS_AIR = 1.004e-6
KONVERSI_LMIN = 60000.0

def hitung_debit_kran(d_pipa_cm, panjang_m, gesekan_f, d_kran_cm,
                      tinggi_m, volume_liter, persen_bukaan, jenis_katup):
    phi = max(0.0, min(100.0, persen_bukaan)) / 100.0
    if phi <= 0.0:
        return 0.0, 0.0, 0.0, math.inf

    d_m = d_pipa_cm / 100.0
    dk_m = d_kran_cm / 100.0
    luas_kran = (math.pi / 4.0) * (dk_m ** 2)
    rasio_d = d_kran_cm / d_pipa_cm

    if jenis_katup == "linear":
        c_phi = phi
        k_min = 2.5
    else:
        c_phi = math.sqrt(phi)
        k_min = 0.2

    k_katup = k_min / (c_phi ** 2)
    rugi_pipa = gesekan_f * (panjang_m / d_m) * (rasio_d ** 4)

    v_kran = math.sqrt((2.0 * GRAVITASI * tinggi_m) / (1.0 + rugi_pipa + k_katup))
    v_pipa = (rasio_d ** 2) * v_kran

    debit_m3s = luas_kran * v_kran
    debit_lmin = debit_m3s * KONVERSI_LMIN
    reynolds = (v_pipa * d_m) / VISKOSITAS_AIR
    waktu_habis_menit = volume_liter / debit_lmin

    return debit_lmin, v_kran, reynolds, waktu_habis_menit"""

    # Verifikasi tidak ada double slash di potongan kode
    assert "//" not in kode_bersih

    numbered = [(idx + 1, line) for idx, line in enumerate(kode_bersih.splitlines())]
    return _render_vscode_dark(
        numbered,
        OUT_DIR / "fig3_kode_python.png",
        img_w=1180,
    )


def buat_potongan_kode_simulasi() -> list[Path]:
    """
    Memotong & merender blok baris dari simulasi_kran.py menjadi gambar PNG
    bergaya VS Code Dark tanpa header judul sesuai rentang baris pada paper LaTeX.
    """
    src_path = Path(__file__).parent / "simulasi_kran.py"
    semua_baris = src_path.read_text(encoding="utf-8").splitlines()

    outputs: list[Path] = []
    for start, end in POTONGAN_KODE_SIMULASI:
        potongan = [(no, semua_baris[no - 1]) for no in range(start, end + 1)]
        out_path = OUT_DIR / f"fig_kode_{start}_{end}.png"
        _render_vscode_dark(
            potongan,
            out_path,
            img_w=1280,
        )
        outputs.append(out_path)
    return outputs


def _tulis_dat(path: Path, header_lines: list[str], columns: list[str], rows: list[list[str]]) -> Path:
    lines = [f"# {ln}" for ln in header_lines]
    lines.append("# " + "\t".join(columns))
    for r in rows:
        lines.append("\t".join(r))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def ekspor_semua_dat() -> list[Path]:
    """Mengekspor 6 file .dat untuk seluruh grafik di plot_debit.gp."""
    outputs: list[Path] = []

    # 1. data_katup.dat & 4. data_reynolds.dat (h = 3.0 m, 4 konfigurasi keran)
    konfig = [
        (1.91, "quick_opening"),
        (1.91, "linear"),
        (1.27, "quick_opening"),
        (1.27, "linear"),
    ]
    sapuan_4 = [
        sapuan_parameter(ParameterSistem(2.54, 6.0, 0.02, dk, 3.0, 500.0), KATUP_PRESET[jenis], 201)
        for dk, jenis in konfig
    ]
    rows_katup: list[list[str]] = []
    rows_re: list[list[str]] = []
    for i in range(len(sapuan_4[0])):
        p_val = sapuan_4[0][i].persen_bukaan
        rows_katup.append([f"{p_val:.2f}"] + [f"{s[i].debit_lmin:.6f}" for s in sapuan_4])
        rows_re.append([f"{p_val:.2f}"] + [f"{s[i].reynolds_pipa / 1000.0:.6f}" for s in sapuan_4])

    outputs.append(_tulis_dat(
        DATA_DIR / "data_katup.dat",
        ["Data kurva Q(p) variasi jenis katup & diameter kran (h=3.0 m, d=2.54 cm, L=6.0 m, f=0.02)"],
        ["p_persen", "Q_engkol_34", "Q_ulir_34", "Q_engkol_12", "Q_ulir_12"],
        rows_katup,
    ))
    outputs.append(_tulis_dat(
        DATA_DIR / "data_reynolds.dat",
        ["Data bilangan Reynolds pipa utama Re_p (x10^3) pada h=3.0 m"],
        ["p_persen", "Re_k_engkol_34", "Re_k_ulir_34", "Re_k_engkol_12", "Re_k_ulir_12"],
        rows_re,
    ))

    # 2. data_tinggi.dat (d_k = 1.27 cm, h = 5.0 m vs 3.0 m)
    konfig_h = [
        (5.0, "quick_opening"),
        (3.0, "quick_opening"),
        (5.0, "linear"),
        (3.0, "linear"),
    ]
    sapuan_h = [
        sapuan_parameter(ParameterSistem(2.54, 6.0, 0.02, 1.27, hv, 500.0), KATUP_PRESET[jenis], 201)
        for hv, jenis in konfig_h
    ]
    rows_tinggi = [
        [f"{sapuan_h[0][i].persen_bukaan:.2f}"] + [f"{s[i].debit_lmin:.6f}" for s in sapuan_h]
        for i in range(len(sapuan_h[0]))
    ]
    outputs.append(_tulis_dat(
        DATA_DIR / "data_tinggi.dat",
        ["Data pengaruh ketinggian tandon h=5.0 m vs 3.0 m (d_k=1.27 cm)"],
        ["p_persen", "Q_engkol_5m", "Q_engkol_3m", "Q_ulir_5m", "Q_ulir_3m"],
        rows_tinggi,
    ))

    # 3. data_sens.dat (sensitivitas Q_100% terhadap h = 1..10 m)
    h_grid = np.linspace(1.0, 10.0, 100)
    rows_sens: list[list[str]] = []
    for hv in h_grid:
        vals = [
            f"{hitung_aliran_pada_bukaan(ParameterSistem(2.54, 6.0, 0.02, dk, float(hv), 500.0), KATUP_PRESET[jenis], 100.0).debit_lmin:.6f}"
            for dk, jenis in konfig
        ]
        rows_sens.append([f"{hv:.6f}"] + vals)
    outputs.append(_tulis_dat(
        DATA_DIR / "data_sens.dat",
        ["Data sensitivitas debit maksimum Q(100%) terhadap ketinggian tandon h (1-10 m)"],
        ["h_m", "Q100_engkol_34", "Q100_ulir_34", "Q100_engkol_12", "Q100_ulir_12"],
        rows_sens,
    ))

    # 5. data_waktu.dat (V=500 L, h=3.0 m, h_air=1.0 m, p=20..100%)
    p_din = ParameterSistem(2.54, 6.0, 0.02, 1.27, 3.0, 500.0, tinggi_air_tandon_m=1.0)
    p_grid = np.linspace(20.0, 100.0, 81)
    rows_waktu: list[list[str]] = []
    for pv in p_grid:
        hl = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["linear"], float(pv))
        he = hitung_aliran_pada_bukaan(p_din, KATUP_PRESET["quick_opening"], float(pv))
        assert hl.waktu_habis_dinamis_menit is not None
        assert he.waktu_habis_dinamis_menit is not None
        rows_waktu.append([
            f"{pv:.2f}",
            f"{hl.waktu_habis_dinamis_menit:.6f}",
            f"{hl.waktu_habis_tunak_menit:.6f}",
            f"{he.waktu_habis_dinamis_menit:.6f}",
            f"{he.waktu_habis_tunak_menit:.6f}",
        ])
    outputs.append(_tulis_dat(
        DATA_DIR / "data_waktu.dat",
        ["Data waktu pengosongan tandon V=500 L (h=3.0 m, h_air=1.0 m, d_k=1.27 cm)"],
        ["p_persen", "t_dinamis_ulir", "t_tunak_ulir", "t_dinamis_engkol", "t_tunak_engkol"],
        rows_waktu,
    ))

    # 6. data_rasio.dat (suku rugi pipa vs rasio diameter d_k/d)
    rasio_grid = np.linspace(0.25, 1.0, 100)
    rows_rasio: list[list[str]] = []
    for r in rasio_grid:
        vals = [f"{0.02 * (L_val / 0.0254) * (float(r) ** 4):.6f}" for L_val in (12.0, 6.0, 3.0)]
        rows_rasio.append([f"{r:.6f}"] + vals)
    outputs.append(_tulis_dat(
        DATA_DIR / "data_rasio.dat",
        ["Data suku rugi gesekan pipa f*(L/d_m)*(d_k/d)^4 vs rasio d_k/d (d=2.54 cm, f=0.02)"],
        ["rasio_d", "rugi_L12", "rugi_L6", "rugi_L3"],
        rows_rasio,
    ))

    return outputs


def buat_foto_terminal_input() -> Path:
    """
    Gambar 4: Render foto terminal nyata yang menampilkan input variabel besaran
    oleh pengguna beserta hasil tabel simulasi dari simulasi_kran.py.
    """
    # Jalankan skrip nyata dengan input contoh pengguna untuk memperoleh output autentik
    nilai_input = [
        "2.54",
        "6.0",
        "0.02",
        "1.27",
        "3.0",
        "500",
        "0.0",
        "3",
        "20",
        "n",
        "n",
    ]
    stdin_data = "\n".join(nilai_input) + "\n"
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).parent / "simulasi_kran.py")],
        input=stdin_data,
        text=True,
        capture_output=True,
        check=True,
    )
    raw_out = proc.stdout

    # Susun tampilan terminal dengan menggabungkan prompt + nilai yang diketik user
    prompt_lines = [
        ("PS C:\\pemodelan_debit_tandon> ", (96, 165, 250), "python simulasi_kran.py", (250, 204, 21)),
        ("==============================================================================", (148, 163, 184), "", (0, 0, 0)),
        ("SIMULASI DEBIT ALIRAN AIR TANDON GRAVITASI (0% - 100% BUKAAN KRAN)", (56, 189, 248), "", (0, 0, 0)),
        ("Tekan [Enter] untuk memakai nilai standar dari draft rancangan.", (148, 163, 184), "", (0, 0, 0)),
        ("==============================================================================", (148, 163, 184), "", (0, 0, 0)),
        ("1. Diameter dalam pipa utama d (cm) [1 inci = 2.54] [default: 2.54]: ", (226, 232, 240), "2.54", (74, 222, 128)),
        ("2. Panjang total pipa distribusi L (m) [default: 6.0]: ", (226, 232, 240), "6.0", (74, 222, 128)),
        ("3. Faktor gesekan pipa Darcy f [default: 0.02]: ", (226, 232, 240), "0.02", (74, 222, 128)),
        ("4. Diameter nominal kran d_k (cm) [1/2\"=1.27, 3/4\"=1.91] [default: 1.27]: ", (226, 232, 240), "1.27", (74, 222, 128)),
        ("5. Ketinggian elevasi tandon terhadap kran h (m) [default: 3.0]: ", (226, 232, 240), "3.0", (74, 222, 128)),
        ("6. Volume air di dalam tandon V (Liter) [default: 500.0]: ", (226, 232, 240), "500", (74, 222, 128)),
        ("7. Tinggi kolom air di dalam tandon h_air (m) [0 = abaikan dh/dt] [default: 0.0]: ", (226, 232, 240), "0.0", (74, 222, 128)),
        ("8. Pilih mekanisme katup kran:", (226, 232, 240), "", (0, 0, 0)),
        ("   [1] Kran Putar Ulir / Globe Valve (Linear, K_min = 2.5)", (203, 213, 225), "", (0, 0, 0)),
        ("   [2] Kran Engkol / Ball Valve (Quick-Opening, K_min = 0.2)", (203, 213, 225), "", (0, 0, 0)),
        ("   [3] Bandingkan Keduanya (Linear vs Quick-Opening) [default]", (203, 213, 225), "", (0, 0, 0)),
        ("   Pilihan Anda [1/2/3]: ", (226, 232, 240), "3", (74, 222, 128)),
        ("9. Interval persentase bukaan pada tabel (%) [default: 10]: ", (226, 232, 240), "20", (74, 222, 128)),
        ("10. Ekspor data 201 titik ke file .dat (untuk Gnuplot)? [y/N]: ", (226, 232, 240), "n", (74, 222, 128)),
        ("11. Simpan grafik kurva Q(p) ke file .png? [y/N]: ", (226, 232, 240), "n", (74, 222, 128)),
    ]

    # Ambil bagian tabel hasil dari output nyata
    idx_hasil = raw_out.find("HASIL SIMULASI:")
    output_tabel = raw_out[idx_hasil:].strip().splitlines()
    # Beri penanda pemisah sebelum tabel
    display_rows: list[tuple[str, tuple[int, int, int], str, tuple[int, int, int]]] = list(prompt_lines)
    display_rows.append(("", (0, 0, 0), "", (0, 0, 0)))
    for ln in output_tabel:
        if ln.startswith("HASIL SIMULASI:"):
            display_rows.append((ln, (56, 189, 248), "", (0, 0, 0)))
        elif ln.startswith("Ringkasan 100%:"):
            display_rows.append((ln, (250, 204, 21), "", (0, 0, 0)))
        elif ln.startswith(" Bukaan"):
            display_rows.append((ln, (165, 180, 252), "", (0, 0, 0)))
        else:
            display_rows.append((ln, (226, 232, 240), "", (0, 0, 0)))

    font_term = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 19)
    font_title = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 18)

    line_h = 26
    pad_x = 24
    pad_top = 60
    pad_bot = 24
    img_w = 1220
    img_h = pad_top + len(display_rows) * line_h + pad_bot

    img = Image.new("RGB", (img_w, img_h), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Bingkai jendela terminal gelap
    draw.rounded_rectangle([2, 2, img_w - 3, img_h - 3], radius=12, fill=(15, 23, 42), outline=(71, 85, 105), width=2)
    draw.rectangle([4, 4, img_w - 5, 44], fill=(30, 41, 59))
    draw.line([4, 44, img_w - 5, 44], fill=(51, 65, 85), width=2)
    draw.ellipse([18, 16, 30, 28], fill=(239, 68, 68))
    draw.ellipse([38, 16, 50, 28], fill=(245, 158, 11))
    draw.ellipse([58, 16, 70, 28], fill=(34, 197, 94))
    draw.text((90, 12), "Windows PowerShell — Input Parameter & Hasil Simulasi Terminal", font=font_title, fill=(226, 232, 240))

    for i, (left_txt, left_col, right_txt, right_col) in enumerate(display_rows):
        y = pad_top + i * line_h
        if left_txt:
            draw.text((pad_x, y), left_txt, font=font_term, fill=left_col)
            if right_txt:
                bbox = draw.textbbox((pad_x, y), left_txt, font=font_term)
                draw.text((bbox[2], y), right_txt, font=font_term, fill=right_col)

    out_path = OUT_DIR / "fig4_terminal_input.png"
    img.save(out_path, dpi=(300, 300))
    return out_path


def main() -> None:
    setup_matplotlib_style()
    p1 = buat_grafik_utama()
    p2 = buat_grafik_besaran_lainnya()
    p3 = buat_foto_kode_python()
    p4 = buat_foto_terminal_input()
    p_skema = buat_diagram_skema_sistem()
    p_galat = buat_grafik_verifikasi_galat()
    p_rantai = buat_diagram_rantai_pengukuran()
    grafik_paper = buat_grafik_terpisah_paper()
    kode_list = buat_potongan_kode_simulasi()
    dat_list = ekspor_semua_dat()
    for p in (p1, p2, p3, p4, p_skema, p_galat, p_rantai, *grafik_paper, *kode_list, *dat_list):
        print(f"Tersimpan: {p}")


if __name__ == "__main__":
    main()
