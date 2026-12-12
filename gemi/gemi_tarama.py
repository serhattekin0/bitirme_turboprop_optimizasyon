"""
Adım 3 (gemi): her hız ve koşulda pervane devrini 92–230 rpm arasında tarayıp en az yakıtı bulur;
baz noktalarla (transit ve manevra combinator'ı, sabit 230 rpm) karşılaştırır.

Çıktılar (gemi/sonuclar/):
  gemi_tarama.csv          her hız × koşul: optimum ve üç baz nokta, yüzde kazançlar.
                           Asıl optimum P/D ≤ 1,18 (PD_NOMINAL, combinator'daki %100 hatve) ile aranır.
                           _PD14 ile biten sütunlar duyarlılık: aynı arama P/D ≤ 1,4 (haritanın sonu) ile.
  gemi_yakit_devir.png     adim3_grafik.py tarzı: yakıt – pervane devri eğrileri, optimum ve bazlar
  gemi_kazanc.png          yüzde kazanç – hız, uçaktaki ~%0,2 ile birlikte

Çalıştırma (depo kökünden): python -m gemi.gemi_tarama
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from gemi.pervane_haritasi import kt_kq  # noqa: E402
from gemi.pervane_haritasi import PD_ARALIK  # noqa: E402
from gemi.sanal_gemi import (D, KT_MS, PD_NOMINAL, RHO, T_KESINTI, W_IZ,  # noqa: E402
                             gemi_durumu, sanal_gemi)
from gemi.veri_oku import combinator_tablosu, direnc_kN  # noqa: E402

HIZLAR = np.arange(6, 21)                       # kn
KOSULLAR = ("trial", "service")
KOSUL_ADI = {"trial": "Deneme (trial)", "service": "Servis (service)"}
RPM_TARAMA = np.round(np.arange(92, 230.001, 0.5), 2)  # pervane rpm (motor 400,7–1001,7 rpm)
SABIT_RPM = 230
KOL_TARAMA = np.round(np.arange(0, 100.0001, 0.02), 3)
MODLAR = ("transit", "manevra")
UCAK_KAZANC = 0.2   # %, uçakta sabit 1900 RPM'e göre ortalama (ilerleme_raporu.md)

SONUC = Path(__file__).with_name("sonuclar")
RENKLER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
ZEMIN, MUREKKEP, IKINCIL, SOLUK = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
IZGARA, EKSEN = "#e1e0d9", "#c3c2b7"
plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]


def tara(kosul, hiz, pd_maks=PD_NOMINAL):
    """RPM_TARAMA boyunca yakıt (kg/h) dizisi; geçersiz noktalar NaN. Hatve pd_maks ile sınırlı."""
    yakit = np.full(RPM_TARAMA.size, np.nan)
    for k, rpm in enumerate(RPM_TARAMA):
        s = sanal_gemi(kosul, hiz, rpm, pd_maks)
        if s is not None:
            yakit[k] = s[0]
    return yakit


def combinator_noktasi(kosul, hiz, mod):
    """Combinator eğrisi üzerinde itki dengesini sağlayan kol konumu ve o noktadaki durum.

    Kol 0–100 % taranır; her kolda devir ve P/D combinator'dan, itki haritadan gelir. Pervanenin
    verdiği KT, gereken KT'yi ilk geçtiği yerde kol doğrusal enterpole edilir. Sonra o koldaki
    devirle gemi_durumu() çağrılır; bulduğu P/D, combinator'ın P/D'siyle aynı olmalı (kontrol).
    Döner: (kol %, combinator P/D, Durum) ya da (nan, nan, None).
    """
    t = combinator_tablosu()
    kol = KOL_TARAMA
    rpm = np.interp(kol, t.kol_yuzde, t[f"{mod}_pervane_rpm"])
    P_D = np.interp(kol, t.kol_yuzde, t[f"{mod}_P_D"])
    n = rpm / 60
    T = direnc_kN(hiz, kosul) * 1e3 / (2 * (1 - T_KESINTI))
    J = hiz * KT_MS * (1 - W_IZ) / (n * D)
    KT, _ = kt_kq(J, P_D)
    fark = KT - T / (RHO * n ** 2 * D ** 4)
    kes = np.flatnonzero(~np.isnan(fark[:-1]) & ~np.isnan(fark[1:]) & (fark[:-1] < 0) & (fark[1:] >= 0))
    if kes.size == 0:
        return np.nan, np.nan, None
    k = kes[0]
    u = -fark[k] / (fark[k + 1] - fark[k])
    kol_d = kol[k] + u * (kol[k + 1] - kol[k])
    rpm_d = np.interp(kol_d, t.kol_yuzde, t[f"{mod}_pervane_rpm"])
    pd_d = np.interp(kol_d, t.kol_yuzde, t[f"{mod}_P_D"])
    return float(kol_d), float(pd_d), gemi_durumu(kosul, hiz, rpm_d)


def hesapla():
    satirlar, egriler = [], {}
    for kosul in KOSULLAR:
        for hiz in HIZLAR:
            s = dict(kosul=kosul, hiz_kn=hiz)
            # Asıl optimum P/D ≤ 1,18; duyarlılık (sonek _PD14) P/D ≤ 1,4
            for sonek, pd_maks in (("", PD_NOMINAL), ("_PD14", PD_ARALIK[1])):
                yakit = tara(kosul, hiz, pd_maks)
                egriler[(kosul, hiz, sonek)] = yakit
                if np.isnan(yakit).all():
                    s[f"not{sonek}"] = "92–230 rpm'de geçerli nokta yok"
                    continue
                k = np.nanargmin(yakit)
                opt = gemi_durumu(kosul, hiz, RPM_TARAMA[k], pd_maks)
                s.update({f"opt{sonek}_rpm": RPM_TARAMA[k], f"opt{sonek}_PD": opt.P_D,
                          f"opt{sonek}_guc_kW": opt.guc_kW, f"opt{sonek}_bsfc": opt.bsfc_g_kWh,
                          f"opt{sonek}_eta0": opt.eta0, f"opt{sonek}_kg_h": opt.yakit_kg_h,
                          f"opt{sonek}_kg_mil": opt.yakit_kg_h / hiz,
                          # Optimum bir arama sınırına dayanıyor mu?
                          f"opt{sonek}_sinir": ("rpm alt" if k == 0 else "rpm üst" if k == RPM_TARAMA.size - 1
                                               else f"P/D {pd_maks}" if opt.P_D > pd_maks - 0.01 else "")})
            for mod in MODLAR:
                kol, pd_c, d = combinator_noktasi(kosul, hiz, mod)
                gecerli = d is not None and not np.isnan(d.yakit_kg_h)
                s.update({f"{mod}_kol": kol, f"{mod}_rpm": d.motor_rpm / 4.355 if d else np.nan,
                          f"{mod}_PD": pd_c,
                          f"{mod}_PD_kontrol": d.P_D if d else np.nan,
                          f"{mod}_guc_kW": d.guc_kW if d else np.nan,
                          f"{mod}_kg_h": d.yakit_kg_h if gecerli else np.nan,
                          f"{mod}_kg_mil": d.yakit_kg_h / hiz if gecerli else np.nan})
            d = gemi_durumu(kosul, hiz, SABIT_RPM, PD_NOMINAL)
            s.update(sabit230_PD=d.P_D, sabit230_guc_kW=d.guc_kW,
                     sabit230_kg_mil=d.yakit_kg_h / hiz if not np.isnan(d.yakit_kg_h) else np.nan)
            for sonek in ("", "_PD14"):
                for baz in ("transit", "manevra", "sabit230"):
                    s[f"kazanc_{baz}_yuzde{sonek}"] = (100 * (s[f"{baz}_kg_mil"] - s.get(f"opt{sonek}_kg_mil", np.nan))
                                                       / s[f"{baz}_kg_mil"])
            satirlar.append(s)
    return pd.DataFrame(satirlar), egriler


# ---------------------------------------------------------------- grafikler
def sade_eksen(ax, baslik, xetiket):
    ax.set_facecolor(ZEMIN)
    ax.set_title(baslik, loc="left", color=MUREKKEP, fontsize=11, pad=10)
    ax.grid(axis="y", color=IZGARA, linewidth=1)
    ax.set_axisbelow(True)
    for kenar in ("top", "right", "left"):
        ax.spines[kenar].set_visible(False)
    ax.spines["bottom"].set_color(EKSEN)
    ax.tick_params(colors=SOLUK, length=0, labelsize=9)
    ax.set_xlabel(xetiket, color=IKINCIL, fontsize=9)


def ciz_yakit_devir(t, egriler):
    secili = {"trial": (8, 12, 16, 20), "service": (8, 12, 16, 18)}
    fig, eksenler = plt.subplots(1, 2, figsize=(13, 6), facecolor=ZEMIN, sharey=False)
    for ax, kosul in zip(eksenler, KOSULLAR):
        sade_eksen(ax, f"{KOSUL_ADI[kosul]}: yakıt (kg/deniz mili, tek motor)", "Pervane devri (rpm)")
        ax.set_xlim(88, 234)
        for renk, hiz in zip(RENKLER, secili[kosul]):
            y = egriler[(kosul, hiz, "")] / hiz
            r = t[(t.kosul == kosul) & (t.hiz_kn == hiz)].iloc[0]
            ax.plot(RPM_TARAMA, y, color=renk, lw=2, solid_capstyle="round")
            ax.plot(r.opt_rpm, r.opt_kg_mil, "o", ms=10, mfc=renk, mec=ZEMIN, mew=2, zorder=5)
            ax.plot(r.transit_rpm, r.transit_kg_mil, "s", ms=8, mfc=ZEMIN, mec=renk, mew=2, zorder=4)
            ax.plot(r.manevra_rpm, r.manevra_kg_mil, "^", ms=9, mfc=ZEMIN, mec=renk, mew=2, zorder=4)
            son = np.flatnonzero(~np.isnan(y))[-1]
            ax.annotate(f"{hiz} kn", (RPM_TARAMA[son], y[son]), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=9, color=MUREKKEP)
            ax.annotate(f"{r.opt_rpm:.0f} rpm · {r.kazanc_transit_yuzde:+.1f}%", (r.opt_rpm, r.opt_kg_mil),
                        xytext=(0, -12), textcoords="offset points", ha="center", va="top", fontsize=8.5,
                        color=MUREKKEP, bbox=dict(boxstyle="round,pad=0.15", fc=ZEMIN, ec="none"), zorder=6)
        ax.set_ylim(bottom=0)
    isaretler = [
        Line2D([], [], ls="", marker="o", ms=10, mfc=IKINCIL, mec=ZEMIN, mew=2, label="En az yakıt (tarama)"),
        Line2D([], [], ls="", marker="s", ms=8, mfc=ZEMIN, mec=IKINCIL, mew=2, label="Transit combinator"),
        Line2D([], [], ls="", marker="^", ms=9, mfc=ZEMIN, mec=IKINCIL, mew=2, label="Manevra combinator"),
    ]
    fig.legend(handles=isaretler, loc="upper left", bbox_to_anchor=(0.045, 0.905), ncol=3, frameon=False,
               fontsize=9, labelcolor=IKINCIL)
    fig.text(0.05, 0.965, "Gemide en az yakıt, combinator'dan düşük devirde", fontsize=15, color=MUREKKEP,
             weight="bold")
    fig.text(0.05, 0.925, "Her hızda devir taranıyor, hatve itki dengesinden bulunuyor (P/D ≤ 1,18). Etiket: optimum devir ve "
             "transit combinator'a göre kazanç.", fontsize=10, color=IKINCIL)
    fig.tight_layout(rect=(0.03, 0, 1, 0.86))
    fig.savefig(SONUC / "gemi_yakit_devir.png", dpi=150, facecolor=ZEMIN)
    plt.close(fig)


def ciz_kazanc(t):
    fig, eksenler = plt.subplots(1, 2, figsize=(13, 5.6), facecolor=ZEMIN, sharey=True)
    seriler = [("sabit230", "Sabit 230 rpm (yalnız hatve)"), ("manevra", "Manevra combinator"),
               ("transit", "Transit combinator")]
    for ax, kosul in zip(eksenler, KOSULLAR):
        sade_eksen(ax, f"{KOSUL_ADI[kosul]}: optimumun yakıt kazancı (%)", "Gemi hızı (kn)")
        g = t[t.kosul == kosul]
        for renk, (baz, ad) in zip(RENKLER, seriler):
            y = g[f"kazanc_{baz}_yuzde"]
            ax.plot(g.hiz_kn, y, color=renk, lw=2, marker="o", ms=5, mfc=renk, mec=renk, label=ad)
            k = y.first_valid_index()
            ax.annotate(ad.split(" (")[0], (g.hiz_kn[k], y[k]), xytext=(6, 6), textcoords="offset points",
                        va="bottom", fontsize=9, color=MUREKKEP,
                        bbox=dict(boxstyle="round,pad=0.15", fc=ZEMIN, ec="none"))
        # Duyarlılık: P/D ≤ 1,4 ile aranan optimumun transit'e göre kazancı
        ax.plot(g.hiz_kn, g["kazanc_transit_yuzde_PD14"], color=RENKLER[2], lw=1.4, ls="--",
                label="Transit'e göre, P/D ≤ 1,4 ile (duyarlılık)")
        ax.axhline(UCAK_KAZANC, color=IKINCIL, lw=1.2, ls="--")
        ax.annotate(f"uçak: ~%{UCAK_KAZANC:.1f}".replace(".", ","), (20.3, UCAK_KAZANC), xytext=(0, 5),
                    textcoords="offset points", fontsize=9, color=IKINCIL)
        ax.set_xlim(5.5, 21.5)
        ax.set_xticks(range(6, 21, 2))
        ax.axhline(0, color=EKSEN, lw=1)
    fig.legend(handles=eksenler[0].get_lines()[:4], loc="upper left", bbox_to_anchor=(0.045, 0.905), ncol=4,
               frameon=False, fontsize=9, labelcolor=IKINCIL)
    fig.text(0.05, 0.965, "Transit combinator'a göre kazanç %0–4; büyük kazanç yalnızca sabit devire göre", fontsize=15,
             color=MUREKKEP, weight="bold")
    fig.text(0.05, 0.925, "Kazanç = (baz − optimum) / baz. Kesikli çizgi: uçakta sabit 1900 RPM'e göre ortalama "
             "kazanç.", fontsize=10, color=IKINCIL)
    fig.tight_layout(rect=(0.03, 0, 1, 0.86))
    fig.savefig(SONUC / "gemi_kazanc.png", dpi=150, facecolor=ZEMIN)
    plt.close(fig)


def main():
    SONUC.mkdir(exist_ok=True)
    t, egriler = hesapla()
    t.to_csv(SONUC / "gemi_tarama.csv", index=False, float_format="%.4f")
    ciz_yakit_devir(t, egriler)
    ciz_kazanc(t)

    # Kontrol: combinator noktasında gemi_durumu'nun bulduğu P/D, combinator'ın P/D'si olmalı
    for mod in MODLAR:
        sapma = (t[f"{mod}_PD_kontrol"] - t[f"{mod}_PD"]).abs().max()
        print(f"{mod}: combinator P/D ile itki dengesinden bulunan P/D arasındaki en büyük fark {sapma:.4f}")

    pd.set_option("display.width", 220)
    for kosul in KOSULLAR:
        g = t[t.kosul == kosul]
        print(f"\n--- {KOSUL_ADI[kosul]} (kg/deniz mili, tek motor) ---")
        print(g[["hiz_kn", "opt_rpm", "opt_PD", "opt_kg_mil", "opt_sinir", "transit_rpm", "transit_PD",
                 "transit_kg_mil", "manevra_kg_mil", "sabit230_kg_mil", "kazanc_transit_yuzde",
                 "kazanc_manevra_yuzde", "kazanc_sabit230_yuzde", "opt_PD14_rpm", "opt_PD14_PD",
                 "kazanc_transit_yuzde_PD14"]].round(2).to_string(index=False))
    print(f"\nGrafikler ve CSV: {SONUC}")


if __name__ == "__main__":
    main()
