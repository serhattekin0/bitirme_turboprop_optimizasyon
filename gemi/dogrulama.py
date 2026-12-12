"""
Adım 4 (gemi): baz doğrulaması. Transit ve manevra combinator noktalarının yakıtını (kg/deniz mili,
tek motor) makalenin Şekil 22'siyle (yakit_fig22_kg_per_mil.csv) karşılaştırır.

Pervane C5-60 değil (B5-60 + düşük hatvede BEMT); birebir tutması beklenmiyor.
Hedef: eğri şekli ve modlar arası fark (makale: 5 kn ~%30, 10 kn ~%10, 15 kn ~%2).

Çıktılar (gemi/sonuclar/):
  dogrulama_fig22.csv      her hız × koşul × mod: model, Şekil 22, yüzde sapma
  dogrulama_fig22.png      model eğrileri ve Şekil 22 noktaları aynı grafikte

Çalıştırma (depo kökünden): python -m gemi.dogrulama
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from gemi.gemi_tarama import (EKSEN, IKINCIL, IZGARA, KOSUL_ADI, KOSULLAR, MUREKKEP, RENKLER,  # noqa: E402
                              SOLUK, ZEMIN, combinator_noktasi)
from gemi.veri_oku import yakit_hedef  # noqa: E402

SONUC = Path(__file__).with_name("sonuclar")
HIZ_EGRI = np.round(np.arange(3, 21.01, 0.25), 2)    # grafikteki model eğrisi
HIZ_TABLO = np.arange(6, 21)                         # sapma tablosu
MODLAR = ("transit", "manevra")
MOD_RENK = {"transit": RENKLER[2], "manevra": RENKLER[1]}
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]


def model_yakit(kosul, hiz, mod):
    """Combinator noktasında yakıt, kg/deniz mili (tek motor); geçersizse NaN."""
    _, _, d = combinator_noktasi(kosul, hiz, mod)
    if d is None or np.isnan(d.yakit_kg_h):
        return np.nan
    return d.yakit_kg_h / hiz


def tablo():
    satirlar = []
    for kosul in KOSULLAR:
        for hiz in HIZ_TABLO:
            s = dict(kosul=kosul, hiz_kn=hiz)
            for mod in MODLAR:
                m = model_yakit(kosul, hiz, mod)
                h = float(yakit_hedef(hiz, kosul, mod))
                s.update({f"{mod}_model": m, f"{mod}_fig22": h, f"{mod}_sapma_yuzde": 100 * (m - h) / h})
            # Modlar arası fark: manevra transitten yüzde kaç fazla yakıyor
            s["mod_farki_model_yuzde"] = 100 * (s["manevra_model"] / s["transit_model"] - 1)
            s["mod_farki_fig22_yuzde"] = 100 * (s["manevra_fig22"] / s["transit_fig22"] - 1)
            satirlar.append(s)
    return pd.DataFrame(satirlar)


def ciz():
    fig, eksenler = plt.subplots(1, 2, figsize=(13, 5.8), facecolor=ZEMIN)
    for ax, kosul in zip(eksenler, KOSULLAR):
        ax.set_facecolor(ZEMIN)
        ax.set_title(f"{KOSUL_ADI[kosul]}: yakıt (kg/deniz mili, tek motor)", loc="left", color=MUREKKEP,
                     fontsize=11, pad=10)
        ax.grid(axis="y", color=IZGARA, linewidth=1)
        ax.set_axisbelow(True)
        for k in ("top", "right", "left"):
            ax.spines[k].set_visible(False)
        ax.spines["bottom"].set_color(EKSEN)
        ax.tick_params(colors=SOLUK, length=0, labelsize=9)
        ax.set_xlabel("Gemi hızı (kn)", color=IKINCIL, fontsize=9)
        for mod in MODLAR:
            renk = MOD_RENK[mod]
            y = np.array([model_yakit(kosul, h, mod) for h in HIZ_EGRI])
            ax.plot(HIZ_EGRI, y, color=renk, lw=2, solid_capstyle="round")
            hiz22 = np.arange(2.5, 21.01, 0.5)
            h22 = np.array([float(yakit_hedef(h, kosul, mod)) for h in hiz22])
            ax.plot(hiz22, h22, "o", ms=7, mfc=ZEMIN, mec=renk, mew=2, zorder=4)
            k = np.flatnonzero(~np.isnan(y))[0]
            ax.annotate(f"{mod.capitalize()} (model)", (HIZ_EGRI[k], y[k]), xytext=(-6, 0),
                        textcoords="offset points", ha="right", va="center", fontsize=9, color=MUREKKEP)
        ax.set_xlim(-1.5, 21.5)
        ax.set_xticks(range(4, 22, 2))
        ax.set_ylim(bottom=0)
    isaretler = [
        Line2D([], [], color=MOD_RENK["transit"], lw=2, label="Transit combinator"),
        Line2D([], [], color=MOD_RENK["manevra"], lw=2, label="Manevra combinator"),
        Line2D([], [], color=IKINCIL, lw=2, label="Model (bu çalışma)"),
        Line2D([], [], ls="", marker="o", ms=7, mfc=ZEMIN, mec=IKINCIL, mew=2, label="Şekil 22 (Geertsma vd. 2017)"),
    ]
    fig.legend(handles=isaretler, loc="upper left", bbox_to_anchor=(0.045, 0.905), ncol=4, frameon=False,
               fontsize=9, labelcolor=IKINCIL)
    fig.text(0.05, 0.965, "Baz doğrulaması: eğri şekli ve mod farkı tutuyor, model yakıtı düşük tahmin ediyor", fontsize=15,
             color=MUREKKEP, weight="bold")
    fig.text(0.05, 0.925, "Sapma: deneme koşulunda %3–16, servis koşulunda %10–20 düşük. Pervane B5-60 (P/D < 0,5'te BEMT), makaledeki C5-60 değil.",
             fontsize=10, color=IKINCIL)
    fig.tight_layout(rect=(0.03, 0, 1, 0.86))
    fig.savefig(SONUC / "dogrulama_fig22.png", dpi=150, facecolor=ZEMIN)
    plt.close(fig)


def main():
    SONUC.mkdir(exist_ok=True)
    t = tablo()
    t.to_csv(SONUC / "dogrulama_fig22.csv", index=False, float_format="%.3f")
    ciz()
    pd.set_option("display.width", 220)
    for kosul in KOSULLAR:
        g = t[t.kosul == kosul]
        print(f"\n--- {KOSUL_ADI[kosul]} ---")
        print(g.drop(columns="kosul").round(2).to_string(index=False))
        for mod in MODLAR:
            s = g[f"{mod}_sapma_yuzde"].dropna()
            print(f"{mod}: ortalama |sapma| %{s.abs().mean():.1f}, en büyük %{s.abs().max():.1f} "
                  f"({g.hiz_kn[s.abs().idxmax()]} kn)")


if __name__ == "__main__":
    main()
