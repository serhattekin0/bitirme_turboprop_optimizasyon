# Gemi senaryosu: hatve/devir optimizasyonunun devriye gemisinde kazancı

Bu rapor, uçakta (Cessna 208B) denediğimiz devir optimizasyonunun gemide ne kazandırdığını özetliyor.
Gemi: Hollanda donanmasının Holland sınıfı devriye gemisi. İki şaft hattı var, her birinde dişli kutusu,
MAN 12V28/33D dizel motor ve değişken hatveli pervane (CPP) bulunuyor. Veriler Geertsma vd. (2017)
makalesinden sayısallaştırıldı; ayrıntılar `gemi/veri/README.md` dosyasında.

Kod ve çıktılar `gemi/` altında:

| Dosya | Ne yapıyor |
|---|---|
| `veri_oku.py` | JSON, direnç, BSFC haritası, motor güç limiti, combinator ve Şekil 22 okuyucuları |
| `pervane_haritasi.py` | `kt_kq(J, P/D)`: P/D ≥ 0,5'te Wageningen B5-60 polinomları, altında BEMT tablosu |
| `pervane_bemt.py` | Düşük hatve bölgesi için BEMT (pala kök ekseni etrafında döndürülüyor) |
| `sanal_gemi.py` | `sanal_gemi(kosul, hiz_kt, pervane_rpm)` -> (yakıt kg/h, P/D) ya da None |
| `gemi_tarama.py` | Devir taraması, baz noktalar, kazanç tablosu ve grafikleri |
| `dogrulama.py` | Combinator noktalarının Şekil 22 ile karşılaştırılması |

## 1. Model

Kararlı seyirde tek bir şaft hattı modelleniyor:

- **İtki dengesi:** T = R(V) / (2·(1 − t)). R toplam direnç (Şekil 16), t = 0,155.
- **Pervane girişi:** Va = V·(1 − w), w = 0,08; J = Va/(nD), D = 3,2 m, ρ = 1025 kg/m³.
- **Hatve:** Haritada KT(J, P/D) = T/(ρn²D⁴) eşitliğini sağlayan P/D aranır. Q = KQ·ρn²D⁵, ηR = 1.
- **Motor torku:** Dişli ve şaft kaybı Tablo 8 kayıp modeliyle hesaplanıyor (denklem 56):
  M_kayıp = M_kayıp_nom·(0,75·n_e/n_e,nom + 0,25·M_e/M_e,nom), P_kayıp,nom = 109 kW.
  M_e = Q/(ηR·i) + M_kayıp, i = 4,355. M_e kaybın içinde de geçtiği için denklem doğrusal ve tek adımda çözülüyor.
- **Yakıt:** P_motor = M_e·ω_e, n_e = 4,355·n, yakıt = BSFC(n_e, P_motor)·P_motor.
  Yakıt **tek motor** içindir (Şekil 22 ile aynı); gemi toplamı bunun iki katıdır.

**Kısıtlar:**
- Motor devri 400–1002,6 rpm (pervane 92–230 rpm).
- Motor güç limiti (Şekil 12).
- BSFC haritası içinde kalınması.
- Optimizasyonda **P/D ≤ 1,18**. Bu, nominal hatve oranı (json: `nominal_hatve_orani_0.7R_Pnom`) ve
  combinator'daki %100 hatve. Pervane haritası 1,4'e kadar tanımlı; P/D ≤ 1,4 ile yapılan arama yalnızca
  duyarlılık olarak verildi (CSV'de `_PD14` sütunları).

**Optimizasyon:** Her hız (6–20 kn) ve koşul (deneme/servis) için pervane devri 92–230 rpm arasında
0,5 rpm adımla taranıyor. Her devirde hatve itki dengesinden bulunuyor, en az yakıtlı devir seçiliyor.
Bu, uçaktaki devir taramasının (adim3_grafik.py) gemi karşılığı.

**Baz noktalar:**
- (a) Transit combinator ve (b) manevra combinator: kol konumu 0–100 % taranıyor. İtki dengesini
  sağlayan kolun devri ve P/D'si kullanılıyor. Bu P/D'nin itki dengesinden bulunanla aynı olduğu
  kontrol edildi (fark 0,0000).
- (c) Varsayımsal sabit 230 rpm: hız yalnızca hatveyle ayarlanıyor (şaft jeneratörlü gemilerin çalışma şekli).

## 2. Varsayımlar

1. **Pervane:** Gemideki Wageningen C5-60'ın verisi kamuya açık değil. P/D ≥ 0,5'te aynı Z = 5 ve
   AE/A0 = 0,60 değerli sabit hatveli **B5-60** kullanıldı (Oosterveld & van Oossanen 1975, Re = 2·10⁶).
   Her P/D ayrı bir B5-60 pervanesi gibi alınıyor; değişken hatveli palanın dönmesinin etkisi bu bölgede yok.
   Kontrol: P/D 1,0'da maksimum η0 = 0,693.
2. **P/D < 0,5:** B5-60 polinomu bu bölgede geçersiz; yerine kendi BEMT kodumuz kullanıldı.
   - Pala geometrisi standart B-serisi: kord ve kalınlık dağılımı, göbek oranı 0,2.
   - Pala kök ekseni etrafında döndürülüyor.
   - Kesit katsayıları, dönmemiş palada (P/D 0,8 = B5-60 P/D 0,8) B5-60'a uyduruldu:
     taşıma eğimi 0,771·2π, kamburluk etkinliği 0,488, sürükleme çarpanı 1,46.
   - P/D = 0,5'teki geçişte sıçrama (BEMT − B5-60, itkinin pozitif olduğu bölgede): ΔKT = +0,002…+0,006,
     ΔKQ = %−0,6…+7,7 (`sonuclar/gecis_PD0p5.csv`). Yakıt–devir eğrilerinde küçük bir kırık olarak görünüyor.
3. **Ölçek etkisi yok:** Pervane verisi model ölçeğinde (Re = 2·10⁶). Makale de C5-60 model verisini
   düzeltmeden kullanıyor.
4. **ηR = 1, w ve t sabit:** Hız ve yükten bağımsız alındı (makale Tablo 9–10).
5. **BSFC haritası:**
   - Güç limitine değen hücrelerde yalnızca dolu köşeler kullanıldı.
   - 1000–1002,6 rpm arası 1000 rpm sütunuyla alındı.
   - Tam nominal nokta (1002,6 rpm, 5400 kW) tanımsız (NaN).
   - Mutlak seviye 2008 kılavuzuna ve 45 °C ortama dayanıyor; MAN 2021 belgesinden ~%7 yüksek.
     Bağıl kazancı neredeyse etkilemez.
6. **Kararlı durum:** Dalgalar, dinamik yük ve kontrol gecikmesi yok. Servis koşulunda yalnızca
   Şekil 16'daki ortalama direnç kullanıldı.

## 3. Sınırlamalar

- **Kavitasyon modellenmedi.** Optimum, 9 kn üstünde düşük devir ve yüksek hatvede (P/D 1,1–1,18) çıkıyor;
  bu, pala yükünü artırır. Makaledeki hücum açısı kontrolü (denklem 69–70, Vrijdag yöntemi) ya da
  Burrill diyagramıyla bir kavitasyon sınırı eklenmedi. Optimum noktaların bir kısmı gerçekte
  kavitasyon ya da gürültü sınırı nedeniyle kullanılamayabilir; bu da kazancı azaltır.
- **Sınıra dayanan optimumlar:** Deneme koşulunda 6–9 kn'de optimum alt devir sınırında (92 rpm), 10–19
  kn'de P/D 1,18 sınırında. Yani bu hızlarda kısıtlar gevşetilseydi kazanç biraz daha büyük olurdu
  (P/D ≤ 1,4 duyarlılığı: transit'e göre en fazla %4,4).
- **Pervane C5-60 değil;** P/D < 0,5'te BEMT tahmini kullanılıyor. Bu bölge yalnızca düşük hızda
  manevra combinator'ında ve sabit 230 rpm bazında kullanılıyor.
- **Düşük yük:** 6 kn civarında motor gücü 130–210 kW (%2–4 yük). Makaleye göre motor modeli %10
  yükün altında yakıtı biraz fazla tahmin ediyor.
- **Tarama 0,5 rpm adımlı:** Optimum yakıt bu çözünürlükte bulunuyor; daha ince adım sonucu %0,01
  mertebesinde değiştirir.

## 4. Doğrulama (Şekil 22)

Transit ve manevra combinator noktalarının yakıtı (kg/deniz mili, tek motor) Şekil 22 ile karşılaştırıldı
(`sonuclar/dogrulama_fig22.png`, `sonuclar/dogrulama_fig22.csv`). Sapma = (model − Şekil 22) / Şekil 22.
Mod farkı = manevranın transitten yüzde kaç fazla yaktığı.

- **Deneme koşulu:** Model, transitte ortalama %5,9 (−2,8 … −12,3), manevrada %7,6 (−2,1 … −16,0) düşük.
- **Servis koşulu:** Model, transitte ortalama %15,3 (−11,3 … −19,2), manevrada %14,0 (−10,0 … −20,4) düşük.
- **Eğri şekli ve mod farkı tutuyor.** Deneme koşulunda manevra, transitten 6 kn'de %44 (Şekil 22: %50),
  10 kn'de %15 (%22) fazla yakıyor. 14 kn üstünde iki mod da birbirine yaklaşıyor.
- **Servis koşulundaki ek ~%10 düşüklüğün nedeni bilinmiyor.** Olası nedenler (doğrulanmadı):
  - Makale servis koşulunu dalgada dinamik olarak simüle ediyor; dalgalanan yük, ortalama yakıtı artırır.
  - Pervane kirlenmesi açık su modelimizde yok.
  - Gerçek pervane C5-60, bizimki B5-60.

| Hız (kn) | Deneme transit | Deneme manevra | Servis transit | Servis manevra | Mod farkı deneme (model / Ş.22) | Mod farkı servis (model / Ş.22) |
|---|---|---|---|---|---|---|
| 6 | -12,3 | -15,7 | -16,8 | -20,4 | 44 / 50 | 22 / 28 |
| 7 | -8,1 | -15,7 | -19,2 | -19,8 | 38 / 50 | 17 / 18 |
| 8 | -7,3 | -16,0 | -15,8 | -17,2 | 31 / 45 | 11 / 13 |
| 9 | -4,7 | -13,3 | -12,9 | -14,2 | 22 / 34 | 8 / 10 |
| 10 | -4,2 | -9,7 | -15,8 | -13,8 | 15 / 22 | 6 / 4 |
| 11 | -2,8 | -5,9 | -18,3 | -14,2 | 12 / 15 | 5 / 0 |
| 12 | -3,3 | -5,4 | -18,5 | -14,4 | 9 / 11 | 4 / -1 |
| 13 | -4,3 | -6,0 | -17,4 | -14,2 | 7 / 9 | 3 / -1 |
| 14 | -8,9 | -5,8 | -14,8 | -12,6 | 5 / 2 | 2 / 0 |
| 15 | -8,9 | -5,1 | -14,3 | -12,0 | 4 / 0 | 2 / -1 |
| 16 | -7,3 | -4,0 | -12,6 | -10,8 | 4 / 0 | 1 / -1 |
| 17 | -4,9 | -3,3 | -11,8 | -10,0 | 3 / 1 | 1 / -1 |
| 18 | -4,0 | -2,4 | -11,3 | -11,0 | 2 / 1 | 0 / 0 |
| 19 | -4,1 | -2,1 | — | -11,2 | 2 / 0 | 0 / — |
| 20 | -3,6 | -3,4 | — | — | 0 / 0 | — / — |

Modelin sistematik olarak düşük tahmin etmesi, bağıl kazancı büyük ölçüde etkilemez: optimum da bazlar da
aynı modelle hesaplanıyor.

## 5. Kazanç tablosu

Kazanç = (baz − optimum) / baz, kg/deniz mili üzerinden (`sonuclar/gemi_tarama.csv`, `sonuclar/gemi_kazanc.png`).
Optimum P/D ≤ 1,18 ile arandı. Son sütun duyarlılık: aynı arama P/D ≤ 1,4 ile.

| | Transit'e göre | Manevra'ya göre | Sabit 230 rpm'e göre |
|---|---|---|---|
| Deneme, 6–20 kn (ortalama / en fazla) | %1,3 / %4,1 (9 kn) | %11,7 / %30,9 | %34,4 / %72,7 |
| Servis, 6–19 kn (ortalama / en fazla) | %0,3 / %1,3 (7 kn) | %5,6 / %18,3 | %25,0 / %61,6 |
| **Uçak (Cessna 208B)**, sabit 1900 RPM'e göre | ortalama ~%0,2, en fazla ~%2 | | |

Uçaktaki baz, sabit hızlı pervane regülatörünün sabit devri. Bu yüzden uçak için en adil karşılaştırma
gemide transit combinator'dır; ikisi de "üreticinin zaten iyi ayarlanmış rejimi". Sabit 230 rpm bazı ise
uçakta karşılığı olmayan, kötü bir rejim.

Servis koşulunda 20 kn'de motor güç limiti aşılıyor; geçerli nokta yok. (Şekil 22'de de servis
koşulunda transit 18,5 kn'de bitiyor.)

Hıza göre ayrıntı:

**Deneme (trial)**

| Hız (kn) | Opt. rpm | Opt. P/D | Sınır | Opt. kg/mil | Transit'e göre % | Manevra'ya göre % | Sabit 230 rpm'e göre % | Transit'e göre %, P/D ≤ 1,4 |
|---|---|---|---|---|---|---|---|---|
| 6 | 92,0 | 0,70 | rpm alt | 8,69 | 0,21 | 30,9 | 72,7 | 0,21 |
| 7 | 92,0 | 0,84 | rpm alt | 8,61 | 0,18 | 27,6 | 70,1 | 0,18 |
| 8 | 92,0 | 0,98 | rpm alt | 8,90 | 1,56 | 25,0 | 66,1 | 1,56 |
| 9 | 92,0 | 1,13 | rpm alt | 9,70 | 4,14 | 21,3 | 60,7 | 4,14 |
| 10 | 99,5 | 1,18 | P/D 1,18 | 11,06 | 3,43 | 15,7 | 53,5 | 4,43 |
| 11 | 110,0 | 1,18 | P/D 1,18 | 12,63 | 2,35 | 12,4 | 46,2 | 3,27 |
| 12 | 120,5 | 1,17 | P/D 1,18 | 14,31 | 1,70 | 9,9 | 37,8 | 2,37 |
| 13 | 131,0 | 1,18 | P/D 1,18 | 16,27 | 1,27 | 7,8 | 31,2 | 1,91 |
| 14 | 142,0 | 1,18 | P/D 1,18 | 18,59 | 0,95 | 6,0 | 24,9 | 1,42 |
| 15 | 152,5 | 1,18 | P/D 1,18 | 21,18 | 0,94 | 5,1 | 19,3 | 1,41 |
| 16 | 164,0 | 1,18 | P/D 1,18 | 24,17 | 0,82 | 4,2 | 14,0 | 1,17 |
| 17 | 175,5 | 1,18 | P/D 1,18 | 27,44 | 0,72 | 3,5 | 9,6 | 0,94 |
| 18 | 186,5 | 1,18 | P/D 1,18 | 30,83 | 0,71 | 3,0 | 6,1 | 0,83 |
| 19 | 198,0 | 1,18 | P/D 1,18 | 34,76 | 0,81 | 2,4 | 3,4 | 0,87 |
| 20 | 212,5 | 1,16 |  | 39,47 | 0,28 | 0,6 | 0,9 | 0,28 |

**Servis (service)**

| Hız (kn) | Opt. rpm | Opt. P/D | Sınır | Opt. kg/mil | Transit'e göre % | Manevra'ya göre % | Sabit 230 rpm'e göre % | Transit'e göre %, P/D ≤ 1,4 |
|---|---|---|---|---|---|---|---|---|
| 6 | 92,0 | 0,94 | rpm alt | 14,04 | 0,25 | 18,3 | 61,6 | 0,25 |
| 7 | 92,0 | 1,07 | rpm alt | 13,90 | 1,31 | 15,7 | 57,5 | 1,31 |
| 8 | 97,0 | 1,16 |  | 15,08 | 1,00 | 11,1 | 50,7 | 1,00 |
| 9 | 108,0 | 1,14 |  | 16,63 | 0,61 | 8,0 | 43,7 | 0,61 |
| 10 | 119,0 | 1,14 |  | 18,44 | 0,41 | 6,3 | 36,9 | 0,41 |
| 11 | 129,5 | 1,14 |  | 20,50 | 0,27 | 4,9 | 28,3 | 0,27 |
| 12 | 138,5 | 1,16 |  | 22,67 | 0,21 | 3,8 | 22,7 | 0,21 |
| 13 | 148,5 | 1,16 |  | 25,15 | 0,19 | 2,9 | 17,7 | 0,19 |
| 14 | 159,5 | 1,16 |  | 28,23 | 0,17 | 2,4 | 12,8 | 0,17 |
| 15 | 172,0 | 1,15 |  | 31,42 | 0,13 | 1,9 | 8,8 | 0,13 |
| 16 | 184,5 | 1,14 |  | 35,16 | 0,10 | 1,5 | 5,4 | 0,10 |
| 17 | 197,5 | 1,13 |  | 39,14 | 0,11 | 1,3 | 3,0 | 0,11 |
| 18 | 216,0 | 1,08 |  | 43,74 | 0,01 | 0,4 | 0,7 | 0,01 |
| 19 | 223,0 | 1,11 |  | 48,35 | 0,03 | 0,0 | 0,1 | 0,03 |
| 20 | — | — |  | — | — | — | — | — |

## 6. Neden gemide kazanç farklı

Aynı fikir (devri düşürüp hatveyi büyütmek) iki platformda çok farklı sonuç veriyor. Örnek noktalar
(tek motor, `gemi_durumu` çıktısı):

| Nokta | Devir (rpm) | P/D | η0 | Motor gücü (kW) | Yük | BSFC (g/kWh) | Kayıp (kW) |
|---|---|---|---|---|---|---|---|
| Deneme 12 kn, optimum | 120,5 | 1,17 | 0,695 | 712 | %13 | 241,2 | 26 |
| Deneme 12 kn, transit | 131,6 | 1,05 | 0,688 | 724 | %13 | 241,4 | 30 |
| Deneme 12 kn, manevra | 159,2 | 0,82 | 0,641 | 787 | %15 | 242,0 | 43 |
| Deneme 12 kn, sabit 230 rpm | 230 | 0,52 | 0,453 | 1139 | %21 | 242,4 | 87 |
| Deneme 6 kn, optimum | 92 | 0,70 | 0,594 | 128 | %2 | 407,3 | 14 |
| Deneme 6 kn, sabit 230 rpm | 230 | 0,16 | 0,113 | 687 | %13 | 277,8 | 85 |

1. **Çalışma profili geniş.** Gemi 6 ile 20 kn arasında seyrediyor; direnç hız arttıkça hızla büyüdüğü için
   gereken güç 6 kn'de nominalin %2'si, 20 kn'de %75'i. Uçak ise seyirde dar bir güç ve hız aralığında,
   tasarım noktasına yakın çalışıyor. Tasarım noktasından ne kadar uzaklaşılırsa yanlış devrin cezası
   o kadar büyüyor.
2. **Kazancın asıl kaynağı pervane verimi ve dişli kaybı, motor değil.** Sabit 230 rpm'de düşük hızda
   pervane çok küçük hatveyle çalışıyor: η0 6 kn'de 0,11, 12 kn'de 0,45. Optimumda η0 0,59–0,70.
   Dişli/şaft kaybı da devirle büyüyor (14 kW'a karşı 85 kW). BSFC ise burada ters yönde: 230 rpm'de
   motor daha yüklü olduğu için BSFC daha iyi (278'e karşı 407 g/kWh). Ama bu, gücün 5 katına
   çıkmasını telafi etmiyor.
3. **Düşük yük, motor haritası.** Düşük hızda motor %2–15 yükte; bu bölgede BSFC 240–410 g/kWh ve hem
   devirle hem yükle hızla değişiyor. Tasarım noktasında (~%85 yük) harita 197–200 g/kWh civarında düz.
   Uçakta ise POH tablosunda devir 1600'den 1900 RPM'e değişince yakıt yalnızca ~%2 değişiyor
   (ör. 2000 ft / 10 °C / 161 kt: 372–381 PPH).
4. **Transit combinator zaten iyi.** Transit modu, devri düşük tutup hatveyi erken büyütüyor. Optimuma
   göre fark çoğu hızda yalnızca 5–15 rpm ve ~0,1 P/D; kazanç bu yüzden küçük (%0–4). En büyük fark
   deneme koşulunda 9–11 kn'de: transit burada devri 92 rpm'in üstüne çıkarıp P/D'yi ~1,0'da tutuyor,
   optimum ise devri 92–110 rpm'de tutup hatveyi 1,13–1,18'e çıkarıyor.
5. **Servis koşulunda kazanç daha da küçük.** Ek direnç pervaneyi zaten daha yüklü, yüksek hatveli
   bölgeye itiyor. Transit combinator'ın sabit P/D'si (1,089) burada optimuma (1,08–1,16) çok yakın.

**Özet:** Uçakta ~%0,2 olan kazanç, gemide aynı türden adil baza (transit combinator) göre ortalama
%0,3 (servis) ile %1,3 (deneme) arasında, en fazla %4. Gemide büyük kazanç (%10–70) yalnızca kötü
ayarlanmış rejimlere (manevra combinator'ı, sabit devir) göre çıkıyor. Kavitasyon modellenmediği için
bu rakamlar üst sınır olarak okunmalı.

## 7. Çıktılar

`gemi/sonuclar/` altında:
- `adim1_pervane_haritasi.png`: B5-60 açık su diyagramı.
- `bemt_dusuk_hatve.csv`, `gecis_PD0p5.csv`: P/D < 0,5 BEMT tablosu ve 0,5'teki geçiş.
- `gemi_tarama.csv`, `gemi_yakit_devir.png`, `gemi_kazanc.png`: optimizasyon ve kazanç.
- `dogrulama_fig22.csv`, `dogrulama_fig22.png`: baz doğrulaması.
- `acik_su_haritasi.csv`, `adim3_*.png`: önceki tam BEMT haritası ve B5-60 karşılaştırması
  (yalnızca bilgi için; optimizasyonda P/D < 0,5 bölgesi dışında kullanılmıyor).

Yeniden üretmek için (depo kökünden):

```bash
python -m gemi.pervane_haritasi
python -m gemi.sanal_gemi
python -m gemi.gemi_tarama
python -m gemi.dogrulama
```
