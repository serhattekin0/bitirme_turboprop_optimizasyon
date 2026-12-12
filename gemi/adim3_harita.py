"""
Adım 3: BEMT ile gemi pervanesinin açık su haritası (KT, KQ, η0) ve kontrolü.

Çıktılar (gemi/sonuclar/):
  acik_su_haritasi.csv       P/D (0,7R) × J tablosu: KT, KQ, eta0 (BEMT'nin çözemediği nokta NaN)
  adim3_dogrulama.csv        Her P/D için BEMT ile Wageningen B5-60 polinomunun karşılaştırması
  adim3_acik_su.png          KT, 10KQ, η0 eğrileri (BEMT düz, B5-60 kesikli)
  adim3_hatve_verim.png      Döndürülmüş palanın hatve dağılımı ve maks. η0 – P/D

Çalıştırma (depo kökünden):  python -m gemi.adim3_harita
İsteğe bağlı kalibrasyonu yeniden yapmak için (scipy gerekir):  python -m gemi.adim3_harita --kalibre
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from gemi import pervane_bemt as bemt_mod  # noqa: E402
from gemi.pervane_bemt import bemt, gemi_pervanesi  # noqa: E402
from gemi.pervane_haritasi import KQ_TERIMLER, KT_TERIMLER, _topla  # noqa: E402


def b_kt(J, PD):
    return _topla(KT_TERIMLER, np.asarray(J, float), PD, 0.60, 5)


def b_kq(J, PD):
    return _topla(KQ_TERIMLER, np.asarray(J, float), PD, 0.60, 5)

SONUC = Path(__file__).with_name("sonuclar")
PD_IZGARA = np.round(np.arange(0.0, 1.4001, 0.05), 3)   # istenen 0,3–1,4 + düşük hatve (combinator için)
J_IZGARA = np.round(np.arange(0.0, 1.4001, 0.05), 3)
B_GECERLI = (0.5, 1.4)                                   # B-serisi polinomunun P/D geçerlilik aralığı

RENKLER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
ZEMIN, MUREKKEP, IKINCIL, SOLUK = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
IZGARA, EKSEN = "#e1e0d9", "#c3c2b7"
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]


def eta(J, KT, KQ):
    with np.errstate(divide="ignore", invalid="ignore"):
        e = J * KT / (2 * np.pi * KQ)
    return np.where((KT > 0) & (KQ > 0), e, np.nan)


def harita_uret(p):
    satirlar = []
    for PD in PD_IZGARA:
        for J in J_IZGARA:
            KT, KQ = bemt(p, PD, J)
            satirlar.append(dict(PD_07=PD, J=J, KT=KT, KQ=KQ))
    t = pd.DataFrame(satirlar)
    t["eta0"] = eta(t.J, t.KT, t.KQ)
    return t


def kalibre(p):
    """EGIM, KAMBUR, SURUKLEME katsayılarını P/D = 0,8'de B5-60'a uydurur (dönmemiş pala = B5-60 P/D 0,8)."""
    from scipy.optimize import minimize

    Js = np.arange(0.0, 0.86, 0.05)

    def hata(x):
        # KT, 10KQ ve η0 farkları birlikte (η0, J > 0,2'de); ölçekler 0,1 KT ~ 0,1 10KQ ~ 0,05 η0
        bemt_mod.EGIM_KATSAYISI, bemt_mod.KAMBUR_ETKINLIGI, bemt_mod.SURUKLEME_KATSAYISI = x
        e = []
        for J in Js:
            KT, KQ = bemt(p, 0.8, J)
            e += [(KT - b_kt(J, 0.8)) / 0.1, (KQ - b_kq(J, 0.8)) / 0.01]
            if J > 0.2:
                e.append((eta(J, KT, KQ) - eta(J, b_kt(J, 0.8), b_kq(J, 0.8))) / 0.05)
        return float(np.nanmean(np.square(e)))

    r = minimize(hata, [0.9, 0.8, 1.5], method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-6))
    print(f"Kalibrasyon: EGIM={r.x[0]:.3f}  KAMBUR={r.x[1]:.3f}  SURUKLEME={r.x[2]:.3f}  (hata {r.fun:.4f})")
    print("pervane_bemt.py'deki sabitleri bu değerlerle güncelle.")


def dogrulama(t):
    """Her P/D için: BEMT ve B5-60'ın maks. η0'ı, KT=0 olan J ve KT/10KQ RMS farkı."""
    satirlar = []
    Jf = np.arange(0.0, 1.6, 0.005)
    for PD, g in t.groupby("PD_07"):
        if not B_GECERLI[0] <= PD <= B_GECERLI[1]:
            continue
        g = g.dropna(subset=["KT"])
        b_t, b_q = b_kt(Jf, PD), b_kq(Jf, PD)
        b_eta = eta(Jf, b_t, b_q)
        # BEMT'yi ince J ızgarasında (harita ızgarası + doğrusal ara değer) karşılaştır
        m_t = np.interp(Jf, g.J, g.KT, right=np.nan)
        m_q = np.interp(Jf, g.J, g.KQ, right=np.nan)
        m_eta = eta(Jf, m_t, m_q)
        icerde = (b_t > 0) & ~np.isnan(m_t)
        satirlar.append(dict(
            PD_07=PD,
            eta0_maks_BEMT=np.nanmax(m_eta), J_eta_maks_BEMT=Jf[np.nanargmax(m_eta)],
            eta0_maks_B560=np.nanmax(b_eta), J_eta_maks_B560=Jf[np.nanargmax(b_eta)],
            J_KT0_BEMT=Jf[np.argmax(m_t < 0)] if (m_t < 0).any() else np.nan,
            J_KT0_B560=Jf[np.argmax(b_t < 0)],
            KT_J0_BEMT=m_t[0], KT_J0_B560=b_t[0],
            KT_rms_fark=np.sqrt(np.mean((m_t[icerde] - b_t[icerde]) ** 2)),
            KQ10_rms_fark=np.sqrt(np.mean((10 * m_q[icerde] - 10 * b_q[icerde]) ** 2)),
        ))
    return pd.DataFrame(satirlar)


def sade_eksen(ax, baslik, xetiket):
    ax.set_facecolor(ZEMIN)
    ax.set_title(baslik, loc="left", color=MUREKKEP, fontsize=11, pad=8)
    ax.grid(color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    for k in ("top", "right", "left"):
        ax.spines[k].set_visible(False)
    ax.spines["bottom"].set_color(EKSEN)
    ax.tick_params(colors=SOLUK, length=0, labelsize=9)
    ax.set_xlabel(xetiket, color=IKINCIL, fontsize=9)


def ciz_acik_su(t):
    secili = [0.5, 0.8, 1.0, 1.2, 1.4]
    fig, eksenler = plt.subplots(1, 3, figsize=(15, 5.4), facecolor=ZEMIN)
    basliklar = ["İtme katsayısı KT", "Tork katsayısı 10·KQ", "Açık su verimi η0"]
    Jf = np.linspace(0, 1.4, 281)
    for ax, baslik in zip(eksenler, basliklar):
        sade_eksen(ax, baslik, "İlerleme oranı J = Va/(nD)")
        ax.set_xlim(0, 1.5)
    for renk, PD in zip(RENKLER, secili):
        g = t[np.isclose(t.PD_07, PD)].dropna(subset=["KT"])
        bt, bq = b_kt(Jf, PD), b_kq(Jf, PD)
        poz = g.KT > 0
        poz_b = bt > 0
        eksenler[0].plot(g.J[poz], g.KT[poz], color=renk, lw=2)
        eksenler[0].plot(Jf[poz_b], bt[poz_b], color=renk, lw=1.4, ls="--")
        eksenler[1].plot(g.J[poz], 10 * g.KQ[poz], color=renk, lw=2)
        eksenler[1].plot(Jf[poz_b], 10 * bq[poz_b], color=renk, lw=1.4, ls="--")
        eksenler[2].plot(g.J, g.eta0, color=renk, lw=2, label=f"P/D {PD:.1f}")
        eksenler[2].plot(Jf, eta(Jf, bt, bq), color=renk, lw=1.4, ls="--")
        # Doğrudan etiket: η0 eğrisinin tepesine
        k = g.eta0.idxmax()
        eksenler[2].annotate(f"{PD:.1f}", (g.J[k], g.eta0[k]), xytext=(0, 6), textcoords="offset points",
                             ha="center", fontsize=9, color=MUREKKEP)
        # KT eğrisinin başına
        eksenler[0].annotate(f"{PD:.1f}", (0, g.KT.iloc[0]), xytext=(-4, 0), textcoords="offset points",
                             ha="right", va="center", fontsize=9, color=MUREKKEP)
    eksenler[0].set_xlim(-0.12, 1.5)
    eksenler[0].set_ylim(bottom=0)
    eksenler[1].set_ylim(bottom=0)
    eksenler[2].set_ylim(0, 0.85)
    tutamaklar = eksenler[2].get_lines()[0::2] + [
        plt.Line2D([], [], color=IKINCIL, lw=2, label="BEMT (bu çalışma, CPP: pala döndürülmüş)"),
        plt.Line2D([], [], color=IKINCIL, lw=1.4, ls="--", label="Wageningen B5-60 polinomu (sabit hatve)"),
    ]
    fig.legend(handles=tutamaklar, loc="upper left", bbox_to_anchor=(0.04, 0.905), ncol=7, frameon=False,
               fontsize=9, labelcolor=IKINCIL, handlelength=1.8)
    fig.text(0.045, 0.965, "Gemi pervanesi açık su haritası: BEMT ve Wageningen B5-60", fontsize=15,
             color=MUREKKEP, weight="bold")
    fig.text(0.045, 0.925, "D = 3,2 m, Z = 5, AE/A0 = 0,60. Kesit katsayıları yalnızca P/D 0,8'de (dönmemiş "
             "pala = B5-60) uyduruldu; diğer hatvelerde fark, palanın dönmesinden ve modelden geliyor.",
             fontsize=10, color=IKINCIL)
    fig.tight_layout(rect=(0.02, 0, 1, 0.86))
    fig.savefig(SONUC / "adim3_acik_su.png", dpi=150, facecolor=ZEMIN)
    plt.close(fig)


def ciz_hatve_verim(p, d):
    fig, (sol, sag) = plt.subplots(1, 2, figsize=(13, 5.2), facecolor=ZEMIN)
    sade_eksen(sol, "Yerel hatve P/D(r) — pala kök ekseni etrafında döndürüldüğünde", "r/R")
    for renk, PD in zip(RENKLER, [0.3, 0.8, 1.0, 1.18, 1.4]):
        sol.plot(p.x, p.hatve_dagilimi(PD), color=renk, lw=2)
        sol.annotate(f"P/D₀.₇ = {PD:g}", (p.x[-1], p.hatve_dagilimi(PD)[-1]), xytext=(6, 0),
                     textcoords="offset points", va="center", fontsize=9, color=MUREKKEP)
    sol.axvline(0.7, color=EKSEN, lw=1, ls=":")
    sol.set_xlim(0.2, 1.17)

    sade_eksen(sag, "Maksimum açık su verimi", "P/D (0,7R)")
    sag.plot(d.PD_07, d.eta0_maks_BEMT, color=RENKLER[0], lw=2, marker="o", ms=8, mfc=RENKLER[0], mec=ZEMIN,
             mew=2, label="BEMT (CPP)")
    sag.plot(d.PD_07, d.eta0_maks_B560, color=RENKLER[1], lw=2, ls="--", marker="o", ms=8, mfc=ZEMIN,
             mec=RENKLER[1], mew=2, label="Wageningen B5-60")
    sag.axhspan(0.6, 0.7, color=IZGARA, alpha=0.5, lw=0)
    sag.text(1.17, 0.607, "beklenen aralık 0,6–0,7", fontsize=9, color=IKINCIL)
    son = d.iloc[-1]
    sag.annotate("BEMT", (son.PD_07, son.eta0_maks_BEMT), xytext=(8, -9), textcoords="offset points",
                 va="center", fontsize=9, color=MUREKKEP)
    sag.annotate("B5-60", (son.PD_07, son.eta0_maks_B560), xytext=(8, 7), textcoords="offset points",
                 va="center", fontsize=9, color=MUREKKEP)
    sag.set_xlim(0.45, 1.55)
    sag.legend(frameon=False, fontsize=9, labelcolor=IKINCIL, loc="lower right")
    fig.tight_layout()
    fig.savefig(SONUC / "adim3_hatve_verim.png", dpi=150, facecolor=ZEMIN)
    plt.close(fig)


def main():
    SONUC.mkdir(exist_ok=True)
    p = gemi_pervanesi()
    if "--kalibre" in sys.argv:
        kalibre(p)
        return
    t = harita_uret(p)
    t.to_csv(SONUC / "acik_su_haritasi.csv", index=False, float_format="%.6f")
    d = dogrulama(t)
    d.to_csv(SONUC / "adim3_dogrulama.csv", index=False, float_format="%.4f")
    ciz_acik_su(t)
    ciz_hatve_verim(p, d)

    eksik = t[t.KT.isna()]
    print(f"Harita: {len(t)} nokta, {len(eksik)} çözülemedi (NaN): "
          f"P/D {sorted(eksik.PD_07.unique())[:8]}... J {sorted(eksik.J.unique())[:6]}...")
    pd.set_option("display.width", 200)
    print(d.round(3).to_string(index=False))
    e = t[(t.PD_07 >= 0.3)].groupby("PD_07").eta0.max()
    print("\nmaks. η0 (BEMT):", " ".join(f"{k:.2f}:{v:.3f}" for k, v in e.items()))


if __name__ == "__main__":
    main()
