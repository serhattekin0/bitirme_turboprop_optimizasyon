"""
Gemi pervanesi için BEMT (pala elemanı + momentum teorisi) ve açık su haritası.

Pervane: D = 3,2 m, Z = 5, AE/A0 = 0,60, deniz suyu ρ = 1025 kg/m³ (gemi_parametreleri.json).
Açık su verisi (Wageningen C5-60) kamuya açık olmadığı için harita burada üretilir.

VARSAYIMLAR (raporda listelenir):
- Pala geometrisi standart Wageningen B-serisi (Kuiper 1992 / Bernitsas vd. 1981 tabloları):
  kord dağılımı c·Z/(D·AE/A0), maks. kalınlık t/D = Ar − Br·Z. Göbek oranı 0,2 (B tablosunun ilk istasyonu).
- Tasarım (dönmemiş) palada hatve sabit, P/D = 0,8 (json: tasarim_hatve_orani_0.7R). B5 serisinde
  kökte hatve azaltması yok.
- Hatve değişimi: pala, kök ekseni etrafında katı cisim gibi Δθ kadar döner (değişken hatveli pervane).
  Δθ, 0,7R'deki P/D hedefi tutacak şekilde seçilir; diğer istasyonlarda hatve artık sabit değildir.
- Kesit: düz yüzlü, sırtı daire yayı (segmental) B-serisi kesiti → orta çizgi kamburluğu f = t/2.
  Sıfır taşıma açısı ince profil teorisinden α0 = −2·(f/c)·KAMBUR_ETKINLIGI.
  Taşıma eğimi 2π·EGIM_KATSAYISI. |C_L| ≤ CL_MAKS; üstünde C_L sabit, sürükleme artar (basit stall).
- Sürükleme: C_D0 = k·2·C_f·(1 + 2 t/c + 60 (t/c)⁴), C_f = ITTC-57, Re = 2e6 (model ölçeği; tam ölçek
  düzeltmesi yapılmadı — makale de C5-60 model verisini düzeltmeden kullanıyor).
- EGIM_KATSAYISI, KAMBUR_ETKINLIGI ve k, dönmemiş palada (P/D = 0,8) B5-60 polinomuna uydurulur.
- Prandtl uç ve göbek kaybı. Kaskad, kavitasyon ve 3B kaldırma yüzeyi etkileri yok.
"""
from dataclasses import dataclass

import numpy as np

from gemi.veri_oku import parametreler

RHO = 1025.0
NU = 1.19e-6          # deniz suyu, 15 °C (varsayım)
GOBEK_ORANI = 0.2     # varsayım

# Wageningen B-serisi geometrisi (Z ≠ 3)
_XB = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
_KORD = np.array([1.662, 1.882, 2.050, 2.152, 2.187, 2.144, 1.970, 1.582, 0.0])   # c·Z/(D·AE/A0)
_AR = np.array([0.0526, 0.0464, 0.0402, 0.0340, 0.0278, 0.0216, 0.0154, 0.0092, 0.0030])
_BR = np.array([0.0040, 0.0035, 0.0030, 0.0025, 0.0020, 0.0015, 0.0010, 0.0005, 0.0000])

# Kesit modeli ayarları. İlk üçü, dönmemiş palada (P/D = 0,8: geometri tam olarak B5-60 P/D 0,8)
# Wageningen B5-60 polinomuna uydurularak bulundu (gemi/adim3_harita.py, KALIBRASYON bölümü).
EGIM_KATSAYISI = 0.771    # taşıma eğimi = EGIM_KATSAYISI·2π
KAMBUR_ETKINLIGI = 0.488  # kalın segmental kesitte kamburluğun etkin kısmı (kaldırma yüzeyi etkisi dahil)
SURUKLEME_KATSAYISI = 1.459 # C_D0 çarpanı (basınç sürüklemesi, taşımaya bağlı sürükleme vb.)
REYNOLDS = 2e6            # sürtünme için sabit Re: B-serisi ve makaledeki C-serisi model verisi bu Re'de
CL_MAKS = 1.2
STALL_SURUKLEME = 1.0     # stall sonrası C_D += STALL_SURUKLEME·sin²(fazla açı)

ELEMAN_SAYISI = 40


@dataclass
class Pervane:
    D: float
    Z: int
    AE_A0: float
    PD_tasarim: float

    def __post_init__(self):
        # Kosinüs aralıklı istasyonlar (uçta sıklaşır), eleman orta noktaları
        u = np.linspace(0, np.pi / 2, ELEMAN_SAYISI + 1)
        kenar = GOBEK_ORANI + (1 - GOBEK_ORANI) * np.sin(u)
        self.x = 0.5 * (kenar[:-1] + kenar[1:])           # r/R
        self.dx = np.diff(kenar)
        R = self.D / 2
        self.r = self.x * R
        self.dr = self.dx * R
        self.c = np.interp(self.x, _XB, _KORD) * self.D * self.AE_A0 / self.Z
        self.t = np.interp(self.x, _XB, _AR - _BR * self.Z) * self.D
        self.tc = self.t / self.c
        self.f_c = 0.5 * self.tc                          # segmental kesit: f = t/2
        self.sigma = self.Z * self.c / (2 * np.pi * self.r)
        self.teta_tasarim = np.arctan(self.PD_tasarim / (np.pi * self.x))

    def teta(self, PD_07):
        """0,7R'deki P/D = PD_07 olacak şekilde döndürülmüş palanın açı dağılımı [rad]."""
        dteta = np.arctan(PD_07 / (np.pi * 0.7)) - np.arctan(self.PD_tasarim / (np.pi * 0.7))
        return self.teta_tasarim + dteta

    def hatve_dagilimi(self, PD_07):
        """Döndürülmüş palada yerel P/D(r/R)."""
        return np.pi * self.x * np.tan(self.teta(PD_07))


def _kesit(alfa, tc, f_c, Re):
    """Kesit katsayıları C_L, C_D."""
    alfa0 = -2.0 * f_c * KAMBUR_ETKINLIGI
    a = 2 * np.pi * EGIM_KATSAYISI
    CL_lin = a * (alfa - alfa0)
    Cf = 0.075 / (np.log10(np.maximum(Re, 1e5)) - 2) ** 2
    CD0 = SURUKLEME_KATSAYISI * 2 * Cf * (1 + 2 * tc + 60 * tc ** 4)
    asim = np.abs(CL_lin) > CL_MAKS
    CL = np.clip(CL_lin, -CL_MAKS, CL_MAKS)
    fazla = np.where(asim, (np.abs(CL_lin) - CL_MAKS) / a, 0.0)
    CD = CD0 + STALL_SURUKLEME * np.sin(np.minimum(fazla, np.pi / 2)) ** 2
    return CL, CD


def _artik(phi, p, teta, Va, Om):
    """φ için BEMT artık fonksiyonu (pervane hali). phi şekli: (..., eleman)."""
    if REYNOLDS is None:
        Re = np.hypot(Va, Om * p.r) * p.c / NU     # yerel tam ölçek Re
    else:
        Re = REYNOLDS
    CL, CD = _kesit(teta - phi, p.tc, p.f_c, Re)
    s, c = np.sin(phi), np.cos(phi)
    Cn = CL * c - CD * s
    Ct = CL * s + CD * c
    R = p.D / 2
    Rh = GOBEK_ORANI * R
    fu = p.Z / 2 * (R - p.r) / (p.r * np.abs(s))
    fh = p.Z / 2 * (p.r - Rh) / (p.r * np.abs(s))
    F = (2 / np.pi) ** 2 * np.arccos(np.exp(-fu)) * np.arccos(np.exp(-fh))
    F = np.maximum(F, 1e-4)
    k = p.sigma * Cn / (4 * F * s * s)
    kp = p.sigma * Ct / (4 * F * s * c)
    artik = s * (1 - k) - (Va / (Om * p.r)) * c * (1 + kp)
    return artik, Cn, Ct, kp


def bemt(p, PD_07, J, n=1.0):
    """Tek nokta: (KT, KQ). n [dev/s] yalnızca Reynolds sayısını etkiler."""
    teta = p.teta(PD_07)
    Om = 2 * np.pi * n
    Va = J * n * p.D
    # 1) Kaba tarama: her eleman için ilk işaret değişimi
    # Önce pozitif φ aralığı (normal itki hali); kök yoksa negatif aralık (ters yüklü eleman,
    # ör. çok düşük hatvede uç kesitler). φ = 0 dışarıda: orada artık fonksiyonu tekil.
    pozitif = np.linspace(1e-4, np.pi / 2 - 1e-4, 400)
    phis = np.concatenate([pozitif, -pozitif])[:, None] * np.ones_like(p.r)
    f, *_ = _artik(phis, p, teta, Va, Om)
    degisim = np.sign(f[:-1]) != np.sign(f[1:])
    degisim[pozitif.size - 1] = False          # iki aralığın birleşim yeri gerçek kök değil
    if not degisim.any(axis=0).all():
        return np.nan, np.nan
    i = degisim.argmax(axis=0)
    sutun = np.arange(p.r.size)
    a, b = phis[i, sutun], phis[i + 1, sutun]
    fa = f[i, sutun]
    # 2) İkiye bölme (vektörel)
    for _ in range(50):
        m = 0.5 * (a + b)
        fm, *_ = _artik(m, p, teta, Va, Om)
        ayni = np.sign(fm) == np.sign(fa)
        a = np.where(ayni, m, a)
        fa = np.where(ayni, fm, fa)
        b = np.where(ayni, b, m)
    phi = 0.5 * (a + b)
    _, Cn, Ct, kp = _artik(phi, p, teta, Va, Om)
    W = Om * p.r / ((1 + kp) * np.cos(phi))
    q = 0.5 * RHO * W ** 2 * p.c * p.Z
    T = np.sum(q * Cn * p.dr)
    Q = np.sum(q * Ct * p.r * p.dr)
    KT = T / (RHO * n ** 2 * p.D ** 4)
    KQ = Q / (RHO * n ** 2 * p.D ** 5)
    return KT, KQ


def gemi_pervanesi():
    pv = parametreler()["pervane"]
    return Pervane(D=pv["cap_D_m"], Z=pv["pala_sayisi_Z"], AE_A0=pv["acilim_orani_AE_A0"],
                   PD_tasarim=pv["tasarim_hatve_orani_0.7R"])
