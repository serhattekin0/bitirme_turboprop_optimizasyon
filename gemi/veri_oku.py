"""
Gemi veri paketinin okuyucuları (Geertsma vd. 2017, Holland sınıfı devriye gemisi).

Veriler gemi/veri/ altında; ayrıntı ve kaynaklar için gemi/veri/README.md.
Bu modül hesap yapmaz, yalnızca okur ve enterpole eder. Limit/aralık dışı = NaN.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

VERI = Path(__file__).with_name("veri")
KOSULLAR = ("trial", "service", "offdesign")
# Şekil 22'de "service" koşulunun adı "design"
YAKIT_SUTUN_ADI = {"trial": "trial", "service": "design", "offdesign": "offdesign"}
MODLAR = ("manevra", "transit")


@lru_cache(maxsize=None)
def parametreler():
    """gemi_parametreleri.json'u sözlük olarak döndürür."""
    with open(VERI / "gemi_parametreleri.json", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- direnç
@lru_cache(maxsize=None)
def _direnc_tablosu():
    return pd.read_csv(VERI / "direnc_fig16.csv").sort_values("hiz_kts")


def direnc_kN(hiz_kn, kosul="trial"):
    """Toplam gemi direnci [kN], hıza göre doğrusal enterpolasyon. Tablo dışı = NaN."""
    if kosul not in KOSULLAR:
        raise ValueError(f"Bilinmeyen koşul {kosul!r}; seçenekler: {KOSULLAR}")
    t = _direnc_tablosu()
    v = t.hiz_kts.to_numpy()
    r = t[f"{kosul}_kN"].to_numpy()
    return np.interp(hiz_kn, v, r, left=np.nan, right=np.nan)


# ---------------------------------------------------------------- motor güç limiti
@lru_cache(maxsize=None)
def _guc_limiti_tablosu():
    t = pd.read_csv(VERI / "motor_guc_limiti_fig12.csv").sort_values("motor_devri_rpm")
    return t.motor_devri_rpm.to_numpy(float), t.maks_guc_kW.to_numpy(float)


def guc_limiti_kW(motor_devri_rpm):
    """Motorun devre bağlı maksimum gücü [kW].

    Tablo 400–1000 rpm. Nominal nokta (1002,6 rpm, 5400 kW, Tablo 7) uca eklendi;
    bu aralığın dışı NaN.
    """
    n, p = _guc_limiti_tablosu()
    m = parametreler()["motor"]
    n = np.append(n, m["nominal_devir_rpm"])
    p = np.append(p, m["nominal_guc_kW"])
    return np.interp(motor_devri_rpm, n, p, left=np.nan, right=np.nan)


# ---------------------------------------------------------------- BSFC
class BSFCHaritasi:
    """BSFC [g/kWh] tablosu: satırlar güç (kW), sütunlar motor devri (rpm).

    Bilineer enterpolasyon. Tablo dışı ya da güç limitinin üstü = NaN. Limit çizgisine değen
    hücrelerde yalnızca dolu köşeler kullanılır (ağırlıklar yeniden normalize edilir).
    Tablo 1000 rpm'de bitiyor; 1000–1002,6 rpm arası 1000 rpm sütunuyla alınır (fark %0,26).
    """

    def __init__(self):
        t = pd.read_csv(VERI / "bsfc_harita_fig12.csv", index_col=0)
        self.guc = t.index.to_numpy(float)
        self.devir = t.columns.astype(float).to_numpy()
        self.tablo = t.to_numpy(float)  # [güç indeksi, devir indeksi]; boş hücre NaN
        self.n_maks = parametreler()["motor"]["nominal_devir_rpm"]

    def __call__(self, motor_devri_rpm, guc_kW):
        n = np.asarray(motor_devri_rpm, float)
        p = np.asarray(guc_kW, float)
        n, p = np.broadcast_arrays(n, p)
        sonuc = np.full(n.shape, np.nan)
        ne = np.where((n > self.devir[-1]) & (n <= self.n_maks), self.devir[-1], n)
        icerde = ((ne >= self.devir[0]) & (ne <= self.devir[-1])
                  & (p >= self.guc[0]) & (p <= self.guc[-1]))
        if icerde.any():
            x, y = ne[icerde], p[icerde]
            j = np.clip(np.searchsorted(self.devir, x, side="right") - 1, 0, len(self.devir) - 2)
            i = np.clip(np.searchsorted(self.guc, y, side="right") - 1, 0, len(self.guc) - 2)
            tx = (x - self.devir[j]) / (self.devir[j + 1] - self.devir[j])
            ty = (y - self.guc[i]) / (self.guc[i + 1] - self.guc[i])
            T = self.tablo
            kose = np.stack([T[i, j], T[i, j + 1], T[i + 1, j], T[i + 1, j + 1]])
            agirlik = np.stack([(1 - ty) * (1 - tx), (1 - ty) * tx, ty * (1 - tx), ty * tx])
            # Limit çizgisine değen hücrelerde bazı köşeler boş. Nokta limitin altındaysa
            # boş köşeler atlanır, ağırlıklar dolu köşelere yeniden dağıtılır (varsayım).
            dolu = ~np.isnan(kose)
            w = np.where(dolu, agirlik, 0.0).sum(axis=0)
            with np.errstate(invalid="ignore", divide="ignore"):
                sonuc[icerde] = np.where(dolu, agirlik * np.nan_to_num(kose), 0).sum(axis=0) / w
        limit = guc_limiti_kW(n)
        sonuc[~(p <= limit)] = np.nan
        return sonuc if sonuc.ndim else float(sonuc)


@lru_cache(maxsize=None)
def bsfc_haritasi():
    return BSFCHaritasi()


def bsfc(motor_devri_rpm, guc_kW):
    """BSFC [g/kWh]; limit dışı NaN."""
    return bsfc_haritasi()(motor_devri_rpm, guc_kW)


# ---------------------------------------------------------------- combinator
@lru_cache(maxsize=None)
def combinator_tablosu():
    return pd.read_csv(VERI / "combinator_fig8.csv")


def combinator(kol_yuzde, mod="transit"):
    """Kol konumu [%] -> (pervane devri [rpm], P/D 0,7R). Parçalı doğrusal enterpolasyon."""
    if mod not in MODLAR:
        raise ValueError(f"Bilinmeyen mod {mod!r}; seçenekler: {MODLAR}")
    t = combinator_tablosu()
    k = t.kol_yuzde.to_numpy()
    n = np.interp(kol_yuzde, k, t[f"{mod}_pervane_rpm"].to_numpy(), left=np.nan, right=np.nan)
    pd_ = np.interp(kol_yuzde, k, t[f"{mod}_P_D"].to_numpy(), left=np.nan, right=np.nan)
    return n, pd_


# ---------------------------------------------------------------- doğrulama hedefi
@lru_cache(maxsize=None)
def yakit_fig22():
    """Şekil 22: baz kontrolün yakıtı [kg/deniz mili], TEK motor. Sütunlar: <koşul>_<mod>."""
    return pd.read_csv(VERI / "yakit_fig22_kg_per_mil.csv")


def yakit_hedef(hiz_kn, kosul, mod):
    t = yakit_fig22()
    s = t[["hiz_kts", f"{YAKIT_SUTUN_ADI[kosul]}_{mod}"]].dropna()
    return np.interp(hiz_kn, s.iloc[:, 0], s.iloc[:, 1], left=np.nan, right=np.nan)


if __name__ == "__main__":
    print("Direnç 12 kn trial/service:", direnc_kN(12, "trial"), direnc_kN(12, "service"), "kN")
    print("Güç limiti 700/1000/1002,6 rpm:", guc_limiti_kW([700, 1000, 1002.6]), "kW")
    print("BSFC 950 rpm 4590 kW:", bsfc(950, 4590), " (README: ~197)")
    print("BSFC 1002,6 rpm 5400 kW:", bsfc(1002.6, 5400), " (Tablo 7: 198)")
    print("BSFC 500 rpm 2000 kW (limit dışı):", bsfc(500, 2000))
    print("Combinator transit %50:", combinator(50, "transit"), " manevra %50:", combinator(50, "manevra"))
    print("Hedef yakıt 10 kn service transit:", yakit_hedef(10, "service", "transit"))
