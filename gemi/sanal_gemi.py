"""
Sanal gemi: Holland sınıfı devriye gemisi (Geertsma vd. 2017), kararlı seyir.
sanal_ucak.py'nin gemi karşılığı. Optimizasyon gemiyle yalnızca sanal_gemi() üzerinden konuşur.

Bir şaft hattı (gemide iki tane var), V gemi hızı, n pervane devri:
    T   = R(V) / (2·(1 − t))                       itki dengesi, R toplam direnç (Şekil 16)
    Va  = V·(1 − w),  J = Va / (n·D)
    KT(J, P/D) = T / (ρ n² D⁴)  ->  P/D             pervane haritası (pervane_haritasi.py)
    Q   = KQ·ρ n² D⁵,  motor tarafı şaft torku M_şaft = Q / (ηR · i)
    Tablo 8 kayıp modeli (denklem 56):  M_kayıp = M_kayıp_nom·(a + b·n_e/n_e_nom + c·M_e/M_e_nom)
    M_e = M_şaft + M_kayıp  ->  M_e doğrusal, tek adımda çözülür
    P_motor = M_e·ω_e,  n_e = i·n,  yakıt = BSFC(n_e, P_motor)·P_motor
Yakıt TEK motor içindir (Şekil 22 ile aynı); gemi toplamı bunun iki katı.
"""
from dataclasses import dataclass

import numpy as np

from gemi.pervane_haritasi import PD_ARALIK, kt_kq
from gemi.veri_oku import bsfc, direnc_kN, guc_limiti_kW, parametreler

KT_MS = 0.5144                       # knot -> m/s
RHO = 1025.0                         # deniz suyu, kg/m³

_p = parametreler()
D = _p["pervane"]["cap_D_m"]                         # 3,2 m
T_KESINTI = _p["gemi"]["itme_kesintisi_t"]           # 0,155
W_IZ = _p["gemi"]["iz_katsayisi_w"]                  # 0,08
ETA_R = _p["pervane"]["bagil_donme_verimi_etaR"]     # 1,0
ORAN = _p["disli_kutusu_ve_saft"]["devir_dusurme_orani"]          # 4,355
KAYIP_NOM_KW = _p["disli_kutusu_ve_saft"]["nominal_kayip_guc_kW"]  # 109
KAYIP_A, KAYIP_B, KAYIP_C = _p["disli_kutusu_ve_saft"]["kayip_parametreleri_a_b_c"]  # 0, 0,75, 0,25
NE_NOM = _p["motor"]["nominal_devir_rpm"]            # 1002,6
PE_NOM_KW = _p["motor"]["nominal_guc_kW"]            # 5400
NE_ARALIK = (400.0, NE_NOM)

_OMEGA_NOM = 2 * np.pi * NE_NOM / 60
ME_NOM = PE_NOM_KW * 1e3 / _OMEGA_NOM                # nominal motor torku, N·m
M_KAYIP_NOM = KAYIP_NOM_KW * 1e3 / _OMEGA_NOM        # nominal kayıp torku, N·m (motor tarafı)

PD_NOMINAL = _p["pervane"]["nominal_hatve_orani_0.7R_Pnom"]   # 1,18: combinator'daki %100 hatve
PD_TARAMA = np.round(np.arange(PD_ARALIK[0], PD_ARALIK[1] + 1e-9, 0.0025), 4)


@dataclass
class Durum:
    yakit_kg_h: float     # tek motor
    P_D: float            # 0,7R hatve oranı
    J: float
    itki_kN: float        # bir pervanenin itkisi
    tork_kNm: float       # bir pervanenin torku
    guc_kW: float         # motor gücü (kayıplar dahil)
    kayip_kW: float       # dişli + şaft kaybı
    motor_rpm: float
    bsfc_g_kWh: float
    eta0: float           # açık su verimi
    neden: str = ""       # geçersizse nedeni


def motor_torku(M_saft, n_e):
    """Tablo 8 kayıp modeliyle motor torku (N·m). M_e kayba da girdiği için doğrusal denklemi çözer."""
    return (M_saft + M_KAYIP_NOM * (KAYIP_A + KAYIP_B * n_e / NE_NOM)) / (1 - KAYIP_C * M_KAYIP_NOM / ME_NOM)


def _hatve_bul(J, KT_gerekli, pd_maks=PD_ARALIK[1]):
    """KT(J, P/D) = KT_gerekli olan P/D'yi bulur: (P/D, KQ) ya da (nan, nan).

    P/D 0,0025 adımla taranır; ilk işaret değişiminde KT ve KQ komşu iki nokta arasında doğrusal
    enterpole edilir. (P/D = 0,5'teki BEMT -> B5-60 geçişindeki küçük sıçrama da böyle köprülenir.)
    """
    pds = PD_TARAMA[PD_TARAMA <= pd_maks + 1e-9]
    KT, KQ = kt_kq(J, pds)
    fark = KT - KT_gerekli
    gecerli = ~np.isnan(fark[:-1]) & ~np.isnan(fark[1:])
    kesisim = np.flatnonzero(gecerli & (fark[:-1] < 0) & (fark[1:] >= 0))
    if kesisim.size == 0:
        return np.nan, np.nan
    k = kesisim[0]
    u = -fark[k] / (fark[k + 1] - fark[k])
    P_D = pds[k] + u * (pds[k + 1] - pds[k])
    return float(P_D), float(KQ[k] + u * (KQ[k + 1] - KQ[k]))


def gemi_durumu(kosul, hiz_kt, pervane_rpm, pd_maks=PD_ARALIK[1]):
    """Bütün ara büyüklükleriyle kararlı durum. Geçersizse yakit_kg_h = NaN ve neden dolu.

    pd_maks: hatve aramasının üst sınırı (varsayılan haritanın sonu, 1,4). Optimizasyon PD_NOMINAL
    (1,18) kullanır: gerçek pervanenin %100 hatvesi; harita yine 1,4'e kadar tanımlı.
    """
    nan = np.nan
    n = pervane_rpm / 60
    n_e = ORAN * pervane_rpm
    R = direnc_kN(hiz_kt, kosul) * 1e3
    if np.isnan(R):
        return Durum(nan, nan, nan, nan, nan, nan, nan, n_e, nan, nan, "hız direnç tablosu dışında")
    if not NE_ARALIK[0] - 1e-9 <= n_e <= NE_ARALIK[1] + 1e-9:
        return Durum(nan, nan, nan, nan, nan, nan, nan, n_e, nan, nan,
                     f"motor devri {n_e:.0f} rpm, {NE_ARALIK[0]:.0f}–{NE_ARALIK[1]} dışında")
    T = R / (2 * (1 - T_KESINTI))
    Va = hiz_kt * KT_MS * (1 - W_IZ)
    J = Va / (n * D)
    KT_gerekli = T / (RHO * n ** 2 * D ** 4)
    P_D, KQ = _hatve_bul(J, KT_gerekli, pd_maks)
    if np.isnan(P_D):
        return Durum(nan, nan, J, T / 1e3, nan, nan, nan, n_e, nan, nan,
                     f"P/D {PD_ARALIK[0]}–{pd_maks} içinde itkiyi veren hatve yok")
    Q = KQ * RHO * n ** 2 * D ** 5
    M_e = motor_torku(Q / (ETA_R * ORAN), n_e)
    omega_e = 2 * np.pi * n_e / 60
    P_kW = M_e * omega_e / 1e3
    kayip_kW = P_kW - Q / ETA_R * 2 * np.pi * n / 1e3
    eta0 = J * KT_gerekli / (2 * np.pi * KQ)
    durum = Durum(nan, P_D, J, T / 1e3, Q / 1e3, P_kW, kayip_kW, n_e, nan, eta0)
    if not P_kW <= guc_limiti_kW(min(n_e, NE_NOM)):
        durum.neden = f"güç limiti aşıldı ({P_kW:.0f} kW > {guc_limiti_kW(min(n_e, NE_NOM)):.0f} kW)"
        return durum
    b = bsfc(min(n_e, NE_NOM), P_kW)
    if np.isnan(b):
        durum.neden = "BSFC haritası bu noktada tanımsız"
        return durum
    durum.bsfc_g_kWh = b
    durum.yakit_kg_h = b * P_kW / 1e3
    return durum


def sanal_gemi(kosul, hiz_kt, pervane_rpm, pd_maks=PD_ARALIK[1]):
    """Bu koşul, hız ve pervane devrinde (yakıt kg/h — tek motor, P/D) döndürür; geçersizse None.

    kosul: "trial" ya da "service" (ya da "offdesign"). Geçersiz: itkiyi veren P/D yok, güç limiti
    aşılıyor, motor devri 400–1002,6 rpm dışında ya da BSFC haritası tanımsız.
    pd_maks: hatve aramasının üst sınırı (bkz. gemi_durumu).
    """
    d = gemi_durumu(kosul, hiz_kt, pervane_rpm, pd_maks)
    if np.isnan(d.yakit_kg_h):
        return None
    return float(d.yakit_kg_h), float(d.P_D)


if __name__ == "__main__":
    # KONTROL 1: kayıp modeli nominal noktada 109 kW vermeli
    M_e = ME_NOM
    M_saft = M_e - M_KAYIP_NOM * (KAYIP_A + KAYIP_B + KAYIP_C)
    assert abs(motor_torku(M_saft, NE_NOM) - ME_NOM) < 1e-6
    print(f"Kayıp modeli: nominalde kayıp {KAYIP_NOM_KW} kW, motor torku {ME_NOM / 1e3:.1f} kN·m -> TAMAM")

    # KONTROL 2: birkaç nokta
    print(f"\n{'Koşul':<8}{'Hız':>5}{'rpm':>6}{'P/D':>7}{'J':>7}{'η0':>7}{'P kW':>8}{'kayıp':>7}"
          f"{'BSFC':>7}{'kg/h':>8}{'kg/mil':>8}")
    for kosul, hiz, rpm in [("trial", 6, 92), ("trial", 12, 150), ("trial", 12, 230),
                            ("service", 12, 150), ("service", 18, 210), ("trial", 20, 220)]:
        d = gemi_durumu(kosul, hiz, rpm)
        if np.isnan(d.yakit_kg_h):
            print(f"{kosul:<8}{hiz:>5}{rpm:>6}   GEÇERSİZ: {d.neden}")
            continue
        print(f"{kosul:<8}{hiz:>5}{rpm:>6}{d.P_D:>7.3f}{d.J:>7.3f}{d.eta0:>7.3f}{d.guc_kW:>8.0f}"
              f"{d.kayip_kW:>7.1f}{d.bsfc_g_kWh:>7.1f}{d.yakit_kg_h:>8.1f}{d.yakit_kg_h / hiz:>8.2f}")
        assert sanal_gemi(kosul, hiz, rpm) == (d.yakit_kg_h, d.P_D)

    # Geçersiz durumlar
    assert sanal_gemi("trial", 20, 92) is None      # 92 rpm'de bu hıza P/D 1,4 bile yetmiyor
    assert sanal_gemi("trial", 12, 80) is None      # motor devri 400 rpm'in altında
    assert sanal_gemi("trial", 30, 200) is None     # hız direnç tablosu dışında
    assert sanal_gemi("trial", 11, 97) is not None and sanal_gemi("trial", 11, 97, PD_NOMINAL) is None  # P/D 1,40 gerekiyor
    print("Geçersiz durumlar None döndü (P/D ≤ 1,18 sınırı dahil).")
