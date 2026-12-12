"""
Adım 1 grafiği: B5-60 açık su diyagramı (KT, 10·KQ, η0 – J), birkaç P/D için.
Çalıştırma (depo kökünden): python -m gemi.pervane_haritasi_grafik
Grafik gemi/sonuclar/adim1_pervane_haritasi.png olarak kaydedilir.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from gemi.pervane_haritasi import kt_kq, maks_verim, verim

PD_LISTESI = [0.5, 0.8, 1.0, 1.2, 1.4]
RENKLER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
ZEMIN, MUREKKEP, IKINCIL, SOLUK = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
IZGARA, EKSEN = "#e1e0d9", "#c3c2b7"
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]


def sade_eksen(ax, baslik):
    ax.set_facecolor(ZEMIN)
    ax.set_title(baslik, loc="left", color=MUREKKEP, fontsize=11, pad=10)
    ax.grid(color=IZGARA, linewidth=1)
    ax.set_axisbelow(True)
    for kenar in ("top", "right", "left"):
        ax.spines[kenar].set_visible(False)
    ax.spines["bottom"].set_color(EKSEN)
    ax.tick_params(colors=SOLUK, length=0, labelsize=9)
    ax.set_xlim(0, 1.6)
    ax.set_xlabel("İlerleme oranı J = Va / (n·D)", color=IKINCIL, fontsize=9)


fig, (ax_kt, ax_kq, ax_eta) = plt.subplots(1, 3, figsize=(15, 5.6), facecolor=ZEMIN)
sade_eksen(ax_kt, "İtme katsayısı KT")
sade_eksen(ax_kq, "Tork katsayısı 10·KQ")
sade_eksen(ax_eta, "Açık su verimi η0")

J = np.linspace(0, 1.6, 801)
for renk, P_D in zip(RENKLER, PD_LISTESI):
    KT, KQ = kt_kq(J, P_D)
    itki_var = KT > 0          # sıfır itki noktasından sonrası çizilmez
    ax_kt.plot(J[itki_var], KT[itki_var], color=renk, lw=2, solid_capstyle="round", label=f"P/D {P_D:.1f}")
    ax_kq.plot(J[itki_var], 10 * KQ[itki_var], color=renk, lw=2, solid_capstyle="round")
    ax_eta.plot(J, verim(J, P_D), color=renk, lw=2, solid_capstyle="round")

    # Doğrudan etiketler: KT ve 10KQ'da eğrinin başında, η0'da tepe noktasında
    ax_kt.annotate(f"{P_D:.1f}", (0, KT[0]), xytext=(-5, 0), textcoords="offset points",
                   ha="right", va="center", fontsize=9, color=MUREKKEP)
    ax_kq.annotate(f"{P_D:.1f}", (0, 10 * KQ[0]), xytext=(-5, 0), textcoords="offset points",
                   ha="right", va="center", fontsize=9, color=MUREKKEP)
    eta_m, J_m = maks_verim(P_D)
    ax_eta.plot(J_m, eta_m, "o", ms=9, mfc=renk, mec=ZEMIN, mew=2, zorder=5)
    ax_eta.annotate(f"{eta_m:.3f}", (J_m, eta_m), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=9, color=MUREKKEP,
                    bbox=dict(boxstyle="round,pad=0.15", fc=ZEMIN, ec="none"))

for ax in (ax_kt, ax_kq):
    ax.set_xlim(-0.12, 1.6)
    ax.set_ylim(bottom=0)
ax_eta.set_ylim(0, 0.85)
ax_eta.axhspan(0.6, 0.7, color=IZGARA, alpha=0.6, lw=0, zorder=0)
ax_eta.text(0.03, 0.648, "kontrol aralığı\n0,6–0,7", fontsize=9, color=IKINCIL, va="center")

fig.legend(handles=ax_kt.get_lines(), loc="upper left", bbox_to_anchor=(0.045, 0.905), ncol=5,
           frameon=False, fontsize=9, labelcolor=IKINCIL, handlelength=1.6, columnspacing=1.4)
eta_1, J_1 = maks_verim(1.0)
fig.text(0.05, 0.965, f"Gemi pervanesi B5-60: P/D 1,0'da maksimum η0 = {eta_1:.3f}", fontsize=15,
         color=MUREKKEP, weight="bold")
fig.text(0.05, 0.925, "Wageningen B-serisi polinomları (Oosterveld & van Oossanen 1975), Z = 5, AE/A0 = 0,60, "
         "Re = 2·10⁶. Noktalar: her hatvede en yüksek verim.", fontsize=10, color=IKINCIL)
fig.tight_layout(rect=(0.03, 0, 1, 0.86))

cikti = Path(__file__).with_name("sonuclar") / "adim1_pervane_haritasi.png"
cikti.parent.mkdir(exist_ok=True)
try:
    fig.savefig(cikti, dpi=150, facecolor=ZEMIN)
    print(f"Grafik kaydedildi: {cikti}")
except OSError:
    print(f"{cikti.name} kaydedilemedi: dosya başka bir programda açık olabilir. Kapatıp tekrar çalıştır.")
plt.show()
