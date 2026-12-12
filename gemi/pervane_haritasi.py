"""
Gemi pervanesi: Wageningen B-serisi açık su polinomları, Z = 5, AE/A0 = 0,60 (B5-60).

Kaynak: M.W.C. Oosterveld, P. van Oossanen (1975), "Further computer-analyzed data of the
Wageningen B-screw series", International Shipbuilding Progress 22(251), 251-262.
Ayrıca Bernitsas, Ray, Kinley (1981), Univ. Michigan rapor 237. Re = 2e6 (0,75R'de kord).
Polinomun geçerlilik aralığı: 0,5 ≤ P/D ≤ 1,4 (bunun dışı NaN döner).

Her terim (C, s, t, u, v):  C · J^s · (P/D)^t · (AE/A0)^u · Z^v

VARSAYIM: Gemideki pervane Wageningen C5-60 (değişken hatveli); verisi kamuya açık değil.
P/D ≥ 0,5'te yerine aynı Z ve AE/A0'lı sabit hatveli B5-60 kullanılıyor; her P/D ayrı bir B5-60
pervanesi gibi alınıyor (palanın kök ekseni etrafında dönmesinin etkisi yok).

P/D < 0,5: B-serisi polinomu orada geçersiz. Bu bölge için gemi/pervane_bemt.py (pala kök ekseni
etrafında döndürülmüş, kesitleri B5-60'a kalibre BEMT) ile bir tablo üretilir ve çift doğrusal
enterpole edilir. Tablo bir kez hesaplanıp gemi/sonuclar/bemt_dusuk_hatve.csv'ye yazılır.
P/D = 0,5'te iki model birleşiyor; buradaki sıçrama gecis_sicramasi() ile raporlanır.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

Z = 5
AE_A0 = 0.60
PD_GECIS = 0.5                 # bunun altı BEMT, üstü (dahil) B5-60
PD_ARALIK = (0.0, 1.4)         # kt_kq'nun tanımlı olduğu toplam P/D aralığı
BEMT_TABLO = Path(__file__).with_name("sonuclar") / "bemt_dusuk_hatve.csv"
BEMT_PD = np.round(np.arange(0.0, PD_GECIS + 1e-9, 0.025), 4)
BEMT_J = np.round(np.arange(0.0, 1.0 + 1e-9, 0.025), 4)

KT_TERIMLER = (
    (0.00880496, 0, 0, 0, 0), (-0.204554, 1, 0, 0, 0), (0.166351, 0, 1, 0, 0),
    (0.158114, 0, 2, 0, 0), (-0.147581, 2, 0, 1, 0), (-0.481497, 1, 1, 1, 0),
    (0.415437, 0, 2, 1, 0), (0.0144043, 0, 0, 0, 1), (-0.0530054, 2, 0, 0, 1),
    (0.0143481, 0, 1, 0, 1), (0.0606826, 1, 1, 0, 1), (-0.0125894, 0, 0, 1, 1),
    (0.0109689, 1, 0, 1, 1), (-0.133698, 0, 3, 0, 0), (0.00638407, 0, 6, 0, 0),
    (-0.00132718, 2, 6, 0, 0), (0.168496, 3, 0, 1, 0), (-0.0507214, 0, 0, 2, 0),
    (0.0854559, 2, 0, 2, 0), (-0.0504475, 3, 0, 2, 0), (0.010465, 1, 6, 2, 0),
    (-0.00648272, 2, 6, 2, 0), (-0.00841728, 0, 3, 0, 1), (0.0168424, 1, 3, 0, 1),
    (-0.00102296, 3, 3, 0, 1), (-0.0317791, 0, 3, 1, 1), (0.018604, 1, 0, 2, 1),
    (-0.00410798, 0, 2, 2, 1), (-0.000606848, 0, 0, 0, 2), (-0.0049819, 1, 0, 0, 2),
    (0.0025983, 2, 0, 0, 2), (-0.000560528, 3, 0, 0, 2), (-0.00163652, 1, 2, 0, 2),
    (-0.000328787, 1, 6, 0, 2), (0.000116502, 2, 6, 0, 2), (0.000690904, 0, 0, 1, 2),
    (0.00421749, 0, 3, 1, 2), (0.0000565229, 3, 6, 1, 2), (-0.00146564, 0, 3, 2, 2),
)

KQ_TERIMLER = (
    (0.00379368, 0, 0, 0, 0), (0.00886523, 2, 0, 0, 0), (-0.032241, 1, 1, 0, 0),
    (0.00344778, 0, 2, 0, 0), (-0.0408811, 0, 1, 1, 0), (-0.108009, 1, 1, 1, 0),
    (-0.0885381, 2, 1, 1, 0), (0.188561, 0, 2, 1, 0), (-0.00370871, 1, 0, 0, 1),
    (0.00513696, 0, 1, 0, 1), (0.0209449, 1, 1, 0, 1), (0.00474319, 2, 1, 0, 1),
    (-0.00723408, 2, 0, 1, 1), (0.00438388, 1, 1, 1, 1), (-0.0269403, 0, 2, 1, 1),
    (0.0558082, 3, 0, 1, 0), (0.0161886, 0, 3, 1, 0), (0.00318086, 1, 3, 1, 0),
    (0.015896, 0, 0, 2, 0), (0.0471729, 1, 0, 2, 0), (0.0196283, 3, 0, 2, 0),
    (-0.0502782, 0, 1, 2, 0), (-0.030055, 3, 1, 2, 0), (0.0417122, 2, 2, 2, 0),
    (-0.0397722, 0, 3, 2, 0), (-0.00350024, 0, 6, 2, 0), (-0.0106854, 3, 0, 0, 1),
    (0.00110903, 3, 3, 0, 1), (-0.000313912, 0, 6, 0, 1), (0.0035985, 3, 0, 1, 1),
    (-0.00142121, 0, 6, 1, 1), (-0.00383637, 1, 0, 2, 1), (0.0126803, 0, 2, 2, 1),
    (-0.00318278, 2, 3, 2, 1), (0.00334268, 0, 6, 2, 1), (-0.00183491, 1, 1, 0, 2),
    (0.000112451, 3, 2, 0, 2), (-0.0000297228, 3, 6, 0, 2), (0.000269551, 1, 0, 1, 2),
    (0.00083265, 2, 0, 1, 2), (0.00155334, 0, 2, 1, 2), (0.000302683, 0, 6, 1, 2),
    (-0.0001843, 0, 0, 2, 2), (-0.000425399, 0, 3, 2, 2), (0.0000869243, 3, 3, 2, 2),
    (-0.0004659, 0, 6, 2, 2), (0.0000554194, 1, 6, 2, 2),
)


def _topla(terimler, J, P_D, AE_A0, Z):
    return sum(C * J ** s * P_D ** t * AE_A0 ** u * Z ** v for C, s, t, u, v in terimler)


def _b_serisi(J, P_D, ae_a0=AE_A0, z=Z):
    return _topla(KT_TERIMLER, J, P_D, ae_a0, z), _topla(KQ_TERIMLER, J, P_D, ae_a0, z)


@lru_cache(maxsize=None)
def _bemt_tablosu():
    """P/D 0–0,5 × J 0–1,0 BEMT tablosu: (KT[pd, j], KQ[pd, j]). Yoksa hesaplar ve kaydeder (~5 s)."""
    if not BEMT_TABLO.exists():
        from gemi.pervane_bemt import bemt, gemi_pervanesi
        p = gemi_pervanesi()
        satirlar = [dict(PD_07=pd_, J=j, KT=k[0], KQ=k[1])
                    for pd_ in BEMT_PD for j in BEMT_J for k in [bemt(p, pd_, j)]]
        BEMT_TABLO.parent.mkdir(exist_ok=True)
        pd.DataFrame(satirlar).to_csv(BEMT_TABLO, index=False, float_format="%.6f")
    t = pd.read_csv(BEMT_TABLO).sort_values(["PD_07", "J"])
    sekil = (len(BEMT_PD), len(BEMT_J))
    if len(t) != sekil[0] * sekil[1]:
        raise ValueError(f"{BEMT_TABLO.name} beklenen ızgarada değil; dosyayı silip yeniden üret")
    return t.KT.to_numpy().reshape(sekil), t.KQ.to_numpy().reshape(sekil)


def _bemt(J, P_D):
    """BEMT tablosundan çift doğrusal enterpolasyon. Izgara dışı ya da NaN köşe = NaN."""
    KTt, KQt = _bemt_tablosu()
    icerde = (P_D >= BEMT_PD[0]) & (P_D <= BEMT_PD[-1]) & (J >= BEMT_J[0]) & (J <= BEMT_J[-1])
    Jc = np.clip(J, BEMT_J[0], BEMT_J[-1])
    Pc = np.clip(P_D, BEMT_PD[0], BEMT_PD[-1])
    i = np.clip(np.searchsorted(BEMT_PD, Pc, side="right") - 1, 0, len(BEMT_PD) - 2)
    j = np.clip(np.searchsorted(BEMT_J, Jc, side="right") - 1, 0, len(BEMT_J) - 2)
    tp = (Pc - BEMT_PD[i]) / (BEMT_PD[i + 1] - BEMT_PD[i])
    tj = (Jc - BEMT_J[j]) / (BEMT_J[j + 1] - BEMT_J[j])

    def ara(T):
        return ((1 - tp) * ((1 - tj) * T[i, j] + tj * T[i, j + 1])
                + tp * ((1 - tj) * T[i + 1, j] + tj * T[i + 1, j + 1]))

    return np.where(icerde, ara(KTt), np.nan), np.where(icerde, ara(KQt), np.nan)


def kt_kq(J, P_D):
    """(KT, KQ) döndürür. J ve P_D sayı ya da dizi olabilir (birlikte yayınlanır).

    P/D < 0,5: BEMT tablosu (J ≤ 1,0). 0,5 ≤ P/D ≤ 1,4: B5-60 polinomu.
    P/D 0–1,4 dışı, J < 0 ya da BEMT'nin çözemediği nokta = NaN.
    KT < 0 bölgesi (J, sıfır itki noktasını geçtiğinde) olduğu gibi döner; onu kullanan karar verir.
    """
    J, P_D = np.broadcast_arrays(np.asarray(J, float), np.asarray(P_D, float))
    KT_b, KQ_b = _b_serisi(J, P_D)
    KT, KQ = KT_b, KQ_b
    dusuk = P_D < PD_GECIS
    if dusuk.any():
        KT_m, KQ_m = _bemt(J, P_D)
        KT = np.where(dusuk, KT_m, KT_b)
        KQ = np.where(dusuk, KQ_m, KQ_b)
    gecersiz = (P_D < PD_ARALIK[0]) | (P_D > PD_ARALIK[1]) | (J < 0)
    KT = np.where(gecersiz, np.nan, KT)
    KQ = np.where(gecersiz, np.nan, KQ)
    if KT.ndim == 0:
        return float(KT), float(KQ)
    return KT, KQ


def gecis_sicramasi(J=np.round(np.arange(0.0, 0.551, 0.05), 3)):
    """P/D = 0,5'te BEMT (alttan) ile B5-60 (üstten) arasındaki fark, J'ye göre."""
    KT_m, KQ_m = _bemt(J, np.full_like(J, PD_GECIS))
    KT_b, KQ_b = _b_serisi(J, PD_GECIS)
    return pd.DataFrame(dict(J=J, KT_BEMT=KT_m, KT_B560=KT_b, dKT=KT_m - KT_b,
                             KQ_BEMT=KQ_m, KQ_B560=KQ_b, dKQ=KQ_m - KQ_b,
                             dKQ_yuzde=100 * (KQ_m - KQ_b) / KQ_b))


def verim(J, P_D):
    """Açık su verimi η0 = J·KT / (2π·KQ). KT ≤ 0 ise NaN."""
    KT, KQ = kt_kq(J, P_D)
    with np.errstate(divide="ignore", invalid="ignore"):
        eta = np.asarray(J, float) * KT / (2 * np.pi * KQ)
    eta = np.where(np.asarray(KT) > 0, eta, np.nan)
    return float(eta) if eta.ndim == 0 else eta


def maks_verim(P_D):
    """Verilen P/D'de (η0 maks., o J). J'yi 0,001 adımla tarar."""
    Js = np.arange(0.001, 1.8, 0.001)
    eta = verim(Js, P_D)
    k = np.nanargmax(eta)
    return float(eta[k]), float(Js[k])


if __name__ == "__main__":
    # KONTROL 1: kaynak tabloyu doğru kopyaladık mı? Bilinen değer B4-55, P/D 1,0, J 0,7 -> KT 0,18073
    kt_b455 = _topla(KT_TERIMLER, 0.7, 1.0, 0.55, 4)
    print(f"B4-55, P/D 1,0, J 0,7: KT = {kt_b455:.5f}  (beklenen 0,18073)")
    assert abs(kt_b455 - 0.18073) < 1e-5

    # KONTROL 2: P/D = 1,0'da maksimum η0 0,6-0,7 arasında olmalı
    print(f"\n{'P/D':>5}{'KT(J=0)':>9}{'10KQ(J=0)':>11}{'η0 maks':>9}{'J (η0 maks)':>13}{'J (KT=0)':>10}")
    for P_D in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4):
        KT0, KQ0 = kt_kq(0.0, P_D)
        eta_m, J_m = maks_verim(P_D)
        Js = np.arange(0, 1.8, 0.001)
        J_kt0 = Js[np.argmax(kt_kq(Js, P_D)[0] < 0)]
        print(f"{P_D:>5.1f}{KT0:>9.3f}{10 * KQ0:>11.3f}{eta_m:>9.3f}{J_m:>13.3f}{J_kt0:>10.3f}")
    eta_1, _ = maks_verim(1.0)
    assert 0.6 <= eta_1 <= 0.7, eta_1
    print(f"\nP/D 1,0'da maks. η0 = {eta_1:.3f} -> 0,6-0,7 aralığında: TAMAM")

    # Geçersiz durumlar
    assert np.isnan(kt_kq(0.5, -0.1)[0]) and np.isnan(kt_kq(0.5, 1.5)[0]) and np.isnan(kt_kq(-0.1, 1.0)[0])
    print("P/D 0-1,4 dışı ve J < 0 için NaN döndü.")

    # KONTROL 3: P/D = 0,5'teki BEMT -> B5-60 geçişi
    g = gecis_sicramasi()
    print("\nP/D 0,5'te geçiş (BEMT alttan, B5-60 üstten):")
    print(g.round(4).to_string(index=False))
    poz = g.KT_B560 > 0
    print(f"KT farkı {g.dKT[poz].min():+.4f} ... {g.dKT[poz].max():+.4f}, "
          f"KQ farkı %{g.dKQ_yuzde[poz].min():+.1f} ... %{g.dKQ_yuzde[poz].max():+.1f} (KT > 0 bölgesinde)")
    g.to_csv(BEMT_TABLO.with_name("gecis_PD0p5.csv"), index=False, float_format="%.5f")
