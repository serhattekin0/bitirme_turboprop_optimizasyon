# Gemi senaryosu veri paketi: Holland sınıfı devriye gemisi

Kaynak: Geertsma, Negenborn, Visser, Loonstijn, Hopman (2017), "Pitch control for ships with diesel mechanical and hybrid propulsion", *Applied Energy* 206, 1609–1631, doi:10.1016/j.apenergy.2017.09.103 (CC BY lisanslı, açık erişim).
Motor teyidi için: MAN V28/33D STC tanıtım belgesi (2021).

## Dosyalar

| Dosya | İçerik | Kaynak |
|---|---|---|
| `gemi_parametreleri.json` | Gemi, pervane, motor, dişli kutusu, kontrol tabloları, deniz koşulları | Tablo 2–10 |
| `direnc_fig16.csv` | Toplam gemi direnci [kN] – hız [kn], 3 koşul | Şekil 16 |
| `bsfc_harita_fig12.csv` | Özgül yakıt tüketimi [g/kWh], satırlar güç (50–5400 kW, 50 kW adım), sütunlar motor devri (400–1000 rpm, 10 rpm adım). Limit dışı hücreler boş. | Şekil 12 |
| `motor_guc_limiti_fig12.csv` | Motorun devre bağlı maksimum gücü | Şekil 12 |
| `bsfc_kontur_noktalari_fig12.csv` | Ham kontur pikselleri (devir, güç, seviye); tabloyu yeniden üretmek istersen | Şekil 12 |
| `combinator_fig8.csv` | Manevra ve transit modları: kol % → devir %, bağıl hatve %, pervane rpm, P/D | Şekil 8 |
| `yakit_fig22_kg_per_mil.csv` | Baz kontrolün yakıt tüketimi [kg/deniz mili], 3 koşul × 2 mod: **doğrulama hedefi** | Şekil 22 |
| `kontrol/` | Çıkarılan verilerin orijinal şekillerin üstüne çizilmiş hâli | — |

## Nasıl çıkarıldı, ne kadar doğru

Şekiller PDF'te gömülü resim. Eksenler sayfadaki tik etiketlerinin konumlarından kalibre edildi. Eğriler renk (ton) maskesiyle sütun sütun izlendi.

- **Direnç ve yakıt eğrileri:** Çözünürlük yaklaşık 1,2 kN/piksel (direnç) ve 0,1 kg/mil/piksel (yakıt). Hata çizgi kalınlığı mertebesinde, <%1–2. `kontrol/sayisallastirma_kontrol.png` dosyasında üst üste görülebilir.
- **Combinator:** Parçalı doğrusal olduğu için her parçaya doğru uydurulup kırılma noktaları kesişimden bulundu. Tablo 2 ile çapraz kontrol aşağıda.
- **BSFC haritası:** Kontur seviyeleri, PDF'teki etiket konumlarıyla eşlendi. 205–600 g/kWh konturları devre göre polinomla yumuşatıldı. Haritayı oluşturmak için BSFC yerine **yakıt debisi** (BSFC × güç) enterpole edildi; böylece düşük yükte fiziksel (Willans doğrusu) davranış korunuyor. Nominal nokta (5400 kW, 1002,6 rpm, 198 g/kWh, Tablo 7) çapa olarak eklendi. Konturların kapsamadığı 59 hücre (çoğu güç limitine yakın, 880–950 rpm) en yakın kontur değeriyle dolduruldu. Yeniden çizilen konturlar orijinalin üstüne oturuyor (`kontrol/bsfc_kontur_kontrol.png`). **Zayıf bölge:** 197–198 arası düz bölge (850–1000 rpm, 3500–5000 kW). Orada ±0,5 g/kWh (%0,25) gürültü var.

## Önemli bulgular ve varsayımlar

1. **Bağıl hatve tanımı doğrulandı:** `hatve_% = (P/D − P0)/(Pnom − P0) × 100`, P0 = 0,068, Pnom = 1,18. Bu tanımla manevra combinator'ından hesaplanan sanal şaft devri (denklem 74), Tablo 2 ile örtüşüyor:

   | Kol % | Tablo 2 [rpm] | Combinator'dan [rpm] |
   |---|---|---|
   | 25 | 84 | 83,9 |
   | 50 | 128 | 129,0 |
   | 95 | 186 | 189,8 |
   | 100 | 230 | 230,0 |

2. **Şekil 22 tek motor içindir, iki motorun toplamı değil.** Kontrol: Şekil 16 direnciyle efektif güç hesaplanıp en iyi BSFC (197) varsayıldığında, değerler toplam olsaydı 15 knot üstünde toplam verim > 1 çıkıyor (imkânsız). Tek motor yorumunda verim 0,4–0,6, yani makul. Model tek şaft hattını simüle edip itkiyi 2 ile çarpıyor (denklem 71). Bu yüzden yakıt/mil × 2 = gemi toplamı.
3. **Direnç toplam gemi direncidir.** Kararlı seyirde `2 · T · (1 − t) = R(V)`.
4. **Pervane açık su verisi yok.** Makale Wageningen C5-60 kullanmış, bu seri kamuya açık değil. Makaleye göre gemideki gerçek pervanenin diyagramı da C5-60'tan biraz farklı. Z = 5 ve AE/A0 = 0,60 değerleri "C5-60" adlandırmasından çıkarıldı. **Açık su haritası kendi BEMT kodumuzla üretilecek.**
5. **BSFC mutlak seviyesi:** Harita motorun 2008 proje kılavuzuna dayanıyor ve ortam sıcaklığı 318 K (45 °C). MAN'in 2021 belgesinde %85 MCR'de SFOC 183,5 g/kWh; haritada aynı noktada (950 rpm, 4590 kW) değer ~197. Bağıl kazancı neredeyse etkilemez. Mutlak tüketim gerekirse harita 0,931 ile ölçeklenebilir.
6. **Düşük yük:** Makaleye göre motor modeli %10 yükün altında yakıtı biraz fazla tahmin ediyor. 5 knot civarında motor gücü yalnızca ~100–200 kW (%2–4 yük). Düşük hız sonuçlarını bu notla yorumla.

## Kararlı durum modeli (makaledeki denklemler)

Bir şaft hattı için, V gemi hızı [m/s], n pervane devri [dev/s]:

```
va  = V (1 − w)                         (62)
β   = atan( va / (0.7 π n D) )           (63)  hidrodinamik hatve açısı
vh² = va² + (0.7 π n D)²                 (64)
T   = CT(β, P/D) · ½ ρ vh² · (π/4) D²     (65)
Q   = CQ(β, P/D) · ½ ρ vh² · (π/4) D³     (66)
Mp  = Q / ηR                              (67)
2 · T · (1 − t) = R(V)                    (71, kararlı)
P_motor = 2π n Mp / η_dişli+şaft          (Tablo 8 kayıp modeli veya sabit ~0,98)
n_motor = n · 4,355
yakıt [kg/h] = BSFC(n_motor, P_motor) · P_motor / 1000
yakıt [kg/mil] = yakıt [kg/h] / V [kn]   (tek motor)
```

Klasik KT/KQ–J biçimini de kullanabilirsin (J = va/(nD)). Makale dört-bölge desteklediği için β biçimini seçmiş. İleri seyir için ikisi eşdeğer. ρ = 1025 kg/m³ al.

**Kısıtlar:** `P_motor ≤ güç_limiti(n_motor)`, 400 ≤ n_motor ≤ 1002,6 rpm, P/D aralığı makul (≈ 0,068–1,3). İsteğe bağlı kavitasyon kontrolü: hücum açısı, denklem 69–70 (Vrijdag yöntemi).

## Önerilen iş akışı

1. **Pervane haritası:** D = 3,2 m, Z = 5, AE/A0 = 0,60 için BEMT ile, P/D 0,3–1,4 aralığında CT, CQ (veya KT, KQ) tablosu üret.
2. **Baz doğrulaması:** Her hız için combinator eğrisi üzerinde, `2T(1−t) = R` sağlanana kadar kol konumunu ara. Sonra yakıtı hesapla ve `yakit_fig22_kg_per_mil.csv` ile karşılaştır (trial ve service, manevra ve transit). Pervane C5-60 olmadığı için birebir tutması beklenmez. Hedef, eğri şekillerinin ve mod farklarının (5 knotta ~%30, 15 knotta ~%2) yakalanması.
3. **Optimum:** Her hız ve koşul için (n, P/D) uzayında `2T(1−t) = R` kısıtı altında yakıtı minimize et. Bu, algoritmanın gemi versiyonu.
4. **Kazanç:** Optimumun yüzde kazancını üç baza karşı raporla:
   - (a) **Transit combinator:** Geminin kendi tasarruflu modu. En dürüst ve en zor kıyas.
   - (b) **Manevra combinator'ı.**
   - (c) **Varsayımsal sabit devir modu:** Pervane %100 devirde, hız sadece hatveyle ayarlanıyor. Şaft jeneratörlü gemilerin çalışma şekli.

   Hocanın sorusunun cevabı bu tablo olacak.
