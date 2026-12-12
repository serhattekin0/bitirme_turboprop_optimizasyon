"""
Gemi pervanesi: Wageningen B-serisi açık su polinomları, Z = 5, AE/A0 = 0,60 (B5-60).

Kaynak: M.W.C. Oosterveld, P. van Oossanen (1975), "Further computer-analyzed data of the
Wageningen B-screw series", International Shipbuilding Progress 22(251), 251-262.
Ayrıca Bernitsas, Ray, Kinley (1981), Univ. Michigan rapor 237. Re = 2e6 (0,75R'de kord).
Polinomun geçerlilik aralığı: 0,5 ≤ P/D ≤ 1,4 (bunun dışı NaN döner).

Her terim (C, s, t, u, v):  C · J^s · (P/D)^t · (AE/A0)^u · Z^v

VARSAYIM: Gemideki pervane Wageningen C5-60 (değişken hatveli); verisi kamuya açık değil.
Burada yerine aynı Z ve AE/A0'lı sabit hatveli B5-60 kullanılıyor; her P/D ayrı bir B5-60
pervanesi gibi alınıyor (palanın kök ekseni etrafında dönmesinin etkisi yok).
"""
import numpy as np

Z = 5
AE_A0 = 0.60
PD_ARALIK = (0.5, 1.4)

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


def kt_kq(J, P_D, ae_a0=AE_A0, z=Z):
    """(KT, KQ) döndürür. J ve P_D sayı ya da dizi olabilir.

    P/D, PD_ARALIK dışındaysa ya da J < 0 ise NaN döner (polinom orada geçersiz).
    KT < 0 bölgesi (J, sıfır itki noktasını geçtiğinde) olduğu gibi döner; onu kullanan karar verir.
    """
    J = np.asarray(J, float)
    P_D = np.asarray(P_D, float)
    KT = _topla(KT_TERIMLER, J, P_D, ae_a0, z)
    KQ = _topla(KQ_TERIMLER, J, P_D, ae_a0, z)
    gecersiz = (P_D < PD_ARALIK[0]) | (P_D > PD_ARALIK[1]) | (J < 0)
    KT = np.where(gecersiz, np.nan, KT)
    KQ = np.where(gecersiz, np.nan, KQ)
    if KT.ndim == 0:
        return float(KT), float(KQ)
    return KT, KQ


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
    assert np.isnan(kt_kq(0.5, 0.4)[0]) and np.isnan(kt_kq(0.5, 1.5)[0]) and np.isnan(kt_kq(-0.1, 1.0)[0])
    print("P/D 0,5-1,4 dışı ve J < 0 için NaN döndü.")
