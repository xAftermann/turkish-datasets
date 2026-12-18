#!/usr/bin/env python3
"""Rule-based preference pair generator. (xafterman · woldan · xaeonn · wno91x)

  python pairgen.py <datasets/name> [--scale 1.0] [--seed 27]

Writes <dataset>/submissions/auto.jsonl. Every pair has a checkable ground truth:
  arithmetic and reasoning (23 problem types), Turkish casing (i/ı), Turkish alphabet order,
  plurals with vowel harmony, number sorting, word reversal, letter/vowel counts,
  weekday/month ordinals, invented names (calibration: say "I don't know"), and
  diacritic stripping (ç ğ ı ö ş ü -> c g i o s u) derived from the synthetic-instruct-tr data.
`method` is "template" or "derived" on these records, so they can be filtered or weighted.
The text is formulaic. It teaches those skills, it is no substitute for broad written data.
"""
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pii import find_pii  # noqa: E402

GEN = "claude-sonnet-5-5 (rule script)"
ITEMS = ["elma", "kalem", "defter", "bilye", "kitap", "yumurta", "simit", "bardak", "sandalye", "top", "ceviz", "limon", "kurabiye", "çanta"]
ORDER = "abcçdefgğhıijklmnoöprsştuüvyz"
DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
ORD = ["", "birinci", "ikinci", "üçüncü", "dördüncü", "beşinci", "altıncı", "yedinci", "sekizinci", "dokuzuncu", "onuncu",
       "on birinci", "on ikinci", "on üçüncü", "on dördüncü", "on beşinci", "on altıncı", "on yedinci", "on sekizinci",
       "on dokuzuncu", "yirminci", "yirmi birinci"]
PLURAL = ("kitap ev göz kapı çocuk ağaç kuş balık çiçek masa sandalye defter kalem bulut deniz yıldız dağ nehir köprü okul "
          "pencere araba bahçe yol şehir köy elma armut sokak tarla orman göl ada kedi köpek at inek koyun kuzu saç el ayak "
          "kol baş diş gözlük şemsiye gemi uçak tren duvar çatı oda koltuk perde halı tabak çatal kaşık bardak".split())
CASEW = ("ılık ırmak ısı ışık ıssız istasyon İstanbul Isparta Iğdır Diyarbakır Kırıkkale Bitlis Çanakkale Şanlıurfa Kırşehir "
         "Adıyaman Bilecik Tokat Sivas Mardin Siirt Hakkari Kilis Edirne Burdur Rize Muğla Kırklareli Aydın Ağrı "
         "kiraz ıhlamur incir ıspanak sirke şeker çilek çiğdem ördek ayı fil kirpi sincap bıçak kaşık tabak yıldız "
         "ışıldak simit börek pilav çorba salça biber patlıcan kabak ıstakoz hıyar mısır fındık badem üzüm zeytin").split()
ALPHA = ("ağaç aslan ev elma çanta çiçek çocuk dede deniz gül göz ılık ırmak incir iğne kitap kalem lale masa nar okul "
         "ördek öğrenci pazar peynir sabah salata şeker şemsiye tuz taş uçak ürün üzüm yol yıldız zeytin zürafa bahçe cadde "
         "çay çorba şiir ışık özlem ütü").split()
SPECIAL_INIT = [w for w in ALPHA if w[0] in "çğıöşü"]
FIRST = ["Ahmet", "Ayşe", "Mehmet", "Elif", "Can", "Selin", "Burak", "Zeynep", "Murat", "Deniz", "Hakan", "Esra", "Kemal", "Nehir"]
LAST = ["Yıldız", "Kaya", "Demir", "Çelik", "Aksoy", "Korkmaz", "Arslan", "Doğan", "Şahin", "Özkan", "Polat", "Aydın", "Tekin", "Güler"]
CITIES = ["Ankara", "İzmir", "Bursa", "Konya", "Samsun", "Trabzon", "Eskişehir", "Kayseri", "Antalya", "Malatya", "Erzurum", "Adana"]
ONSET = list("bdgklmnrstvzhyp") + ["ş", "ç", "kr", "tr", "br"]
VOW = list("aeiou") + ["ö", "ü", "ı"]


def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def slip(r, c):
    for _ in range(20):
        w = c + r.choice([-10, -2, -1, 1, 2, 10, max(1, c // 10), -max(1, c // 10)])
        if w != c and w >= 0:
            return w
    return c + 1


# ---------- arithmetic: each returns (prompt, calc, answer, wrong_calc, wrong, unit, topic) ----------
def t_sub(r):
    a = r.randint(20, 900); b = r.randint(5, a - 5); i = r.choice(ITEMS)
    p = r.choice([f"Bir markette {a} {i} vardı. Gün içinde {b} tanesi satıldı. Geriye kaç {i} kaldı?",
                  f"Elimde {a} {i} var. {b} tanesini verirsem elimde kaç {i} kalır?",
                  f"Bir depoda {a} {i} bulunuyor. {b} tanesi kullanılırsa depoda kaç {i} kalır?"])
    return p, f"{a} − {b} = {a-b}", a - b, f"{a} + {b} = {a+b}", a + b, i, "daily_life"


def t_add(r):
    a = r.randint(10, 600); b = r.randint(10, 600)
    x, y, z = r.choice([("kırmızı bilye", "mavi bilye", "bilye"), ("elma", "armut", "meyve"), ("kız öğrenci", "erkek öğrenci", "öğrenci"),
                        ("fantastik kitap", "tarih kitabı", "kitap"), ("sarı balon", "yeşil balon", "balon"), ("ceviz", "badem", "kuruyemiş")])
    p = r.choice([f"Bir kutuda {a} {x}, {b} {y} var. Toplam kaç {z} vardır?",
                  f"Bir sepette {a} {x} ve {b} {y} bulunuyor. Sepette toplam kaç {z} var?"])
    return p, f"{a} + {b} = {a+b}", a + b, f"{a} − {b} = {abs(a-b)}", abs(a - b), z, "daily_life"


def t_mul(r):
    a = r.randint(3, 40); b = r.randint(3, 40); i = r.choice(ITEMS)
    p = r.choice([f"Bir pakette {a} {i} var. {b} paket alınırsa toplam kaç {i} olur?",
                  f"Her kutuda {a} {i} bulunan {b} kutu var. Toplam kaç {i} vardır?"])
    return p, f"{a} × {b} = {a*b}", a * b, f"{a} + {b} = {a+b}", a + b, i, "daily_life"


def t_div(r):
    b = r.randint(2, 12); c = r.randint(2, 60); a = b * c; i = r.choice(ITEMS)
    if r.random() < 0.5:
        return (f"{a} {i} {b} kişiye eşit olarak paylaştırılırsa herkese kaç {i} düşer?", f"{a} ÷ {b} = {c}", c,
                f"{a} − {b} = {a-b}", a - b, i, "daily_life")
    return (f"{a} {i} her kutuya {b} tane koyularak yerleştirilirse kaç kutu gerekir?", f"{a} ÷ {b} = {c}", c,
            f"{a} × {b} = {a*b}", a * b, "kutu", "daily_life")


def t_pct(r):
    a = 20 * r.randint(1, 100); p = r.choice([10, 20, 25, 50]); d = a * p // 100
    if r.random() < 0.5:
        return (f"Fiyatı {a} TL olan bir ürüne yüzde {p} zam yapılıyor. Yeni fiyat kaç TL olur?", f"{a} × {p}/100 = {d}; {a} + {d} = {a+d}",
                a + d, f"{a} − {d} = {a-d}", a - d, "TL", "business_economy")
    return (f"{a} TL değerindeki bir ürün yüzde {p} indirimle satılıyor. İndirimli fiyat kaç TL'dir?", f"{a} × {p}/100 = {d}; {a} − {d} = {a-d}",
            a - d, f"{a} + {d} = {a+d}", a + d, "TL", "business_economy")


def t_avg(r):
    a = r.randint(30, 100); b = r.randint(30, 100)
    c = r.randint(30, 97); c += (-(a + b + c)) % 3
    s = a + b + c
    return (f"Bir öğrencinin üç sınavdan aldığı notlar {a}, {b} ve {c}. Not ortalaması kaçtır?", f"({a} + {b} + {c}) ÷ 3 = {s//3}",
            s // 3, f"{a} + {b} + {c} = {s}", s, "", "education")


def t_time(r):
    h = r.randint(6, 20); m = r.choice([0, 10, 15, 20, 30, 40, 45, 50]); d = r.randint(20, 150)
    tot = h * 60 + m + d; H, M = (tot // 60) % 24, tot % 60
    wt = tot + r.choice([-30, -20, -10, 10, 20, 30, 60, -60]); WH, WM = (wt // 60) % 24, wt % 60
    return (f"Bir toplantı {h}.{m:02d} saatinde başlayıp {d} dakika sürerse kaçta biter?", f"{h}.{m:02d} + {d} dakika = {H}.{M:02d}", f"{H}.{M:02d}",
            f"{h}.{m:02d} + {d} dakika = {WH}.{WM:02d}", f"{WH}.{WM:02d}", "", "daily_life")


UNITS = [("kilometre", "metre", 1000), ("kilogram", "gram", 1000), ("saat", "dakika", 60), ("metre", "santimetre", 100),
         ("litre", "mililitre", 1000), ("gün", "saat", 24), ("dakika", "saniye", 60)]


def t_unit(r):
    u, v, k = r.choice(UNITS); a = r.randint(2, 90)
    wrong = a * r.choice([x for x in (10, 100, 1000, 60) if x != k])
    return (f"{a} {u} kaç {v} eder?", f"{a} × {k} = {a*k}", a * k, f"{a} × {wrong//a} = {wrong}", wrong, v, "science")


def t_speed(r):
    v = 5 * r.randint(6, 24); t = r.randint(2, 9)
    return (f"Bir araç saatte {v} kilometre hızla {t} saat giderse kaç kilometre yol alır?", f"{v} × {t} = {v*t}", v * t,
            f"{v} + {t} = {v+t}", v + t, "kilometre", "science")


def t_geom(r):
    a = r.randint(3, 60); b = r.randint(3, 60)
    if r.random() < 0.5:
        return (f"Kenarları {a} santimetre ve {b} santimetre olan bir dikdörtgenin çevresi kaç santimetredir?", f"2 × ({a} + {b}) = {2*(a+b)}",
                2 * (a + b), f"{a} × {b} = {a*b}", a * b, "santimetre", "science")
    return (f"Kenarları {a} santimetre ve {b} santimetre olan bir dikdörtgenin alanı kaç santimetrekaredir?", f"{a} × {b} = {a*b}", a * b,
            f"2 × ({a} + {b}) = {2*(a+b)}", 2 * (a + b), "santimetrekare", "science")


def t_change(r):
    p = 5 * r.randint(1, 96); m = r.choice([x for x in (50, 100, 200, 500) if x > p] or [1000])
    return (f"Fiyatı {p} TL olan bir ürün için {m} TL verilirse para üstü kaç TL olur?", f"{m} − {p} = {m-p}", m - p,
            f"{m} + {p} = {m+p}", m + p, "TL", "daily_life")


def t_frac(r):
    nm, k = r.choice([("yarısı", 2), ("üçte biri", 3), ("dörtte biri", 4), ("beşte biri", 5)]); c = r.randint(2, 80); a = k * c; w = slip(r, c)
    return (f"{a} sayısının {nm} kaçtır?", f"{a} ÷ {k} = {c}", c, f"{a} ÷ {k} = {w}", w, "", "education")


def t_cmp(r):
    a = r.randint(1000, 9999); b = a + r.choice([-1, 1]) * r.randint(1, 99); mx, mn = max(a, b), min(a, b)
    if r.random() < 0.5:
        return (f"{a} ile {b} sayılarından hangisi daha büyüktür?", f"{mx} > {mn}", mx, f"{mn} > {mx}", mn, "", "education")
    return (f"{a} ile {b} sayılarından hangisi daha küçüktür?", f"{mn} < {mx}", mn, f"{mx} < {mn}", mx, "", "education")


def t_age(r):
    a = r.randint(28, 60); b = r.randint(2, a - 20)
    return (f"Bir anne {a} yaşında, kızı {b} yaşındadır. Aralarındaki yaş farkı kaçtır?", f"{a} − {b} = {a-b}", a - b, f"{a} + {b} = {a+b}", a + b, "yaş", "daily_life")


def t_save(r):
    a = 10 * r.randint(1, 40); w = r.randint(2, 30)
    return (f"Her hafta {a} TL biriktiren biri {w} haftada kaç TL biriktirir?", f"{a} × {w} = {a*w}", a * w, f"{a} + {w} = {a+w}", a + w, "TL", "business_economy")


def t_weekday(r):
    i = r.randrange(7); n = r.randint(2, 40); ans = DAYS[(i + n) % 7]; wr = DAYS[(i + n + r.choice([-1, 1])) % 7]
    c = f"{n} ÷ 7 işleminde kalan {n%7}; {DAYS[i]} gününden {n%7} gün sonrası {ans}" if n % 7 else f"{n} gün tam {n//7} haftadır; yine {DAYS[i]}"
    ans = ans if n % 7 else DAYS[i]; wr = wr if n % 7 else DAYS[(i + 1) % 7]
    return (f"Bugün {DAYS[i]} ise {n} gün sonra hangi gün olur?", c, ans, f"{n} gün sonrası {wr} olur", wr, "", "daily_life")


def t_seq(r):
    a = r.randint(1, 30); d = r.randint(2, 12); c = a + 4 * d; w = slip(r, c)
    return (f"Şu sayı dizisinde sıradaki sayı kaçtır: {a}, {a+d}, {a+2*d}, {a+3*d}?", f"Fark {d}; {a+3*d} + {d} = {c}", c, f"Fark {d}; {a+3*d} + {d} = {w}", w, "", "education")


def t_even(r):
    n = r.randint(10, 200); c = n // 2; w = slip(r, c)
    return (f"1 ile {n} arasında ({n} dahil) kaç çift sayı vardır?", f"{n} ÷ 2 = {c}", c, f"{n} ÷ 2 = {w}", w, "", "education")


def t_dozen(r):
    k = r.randint(2, 30); i = r.choice(ITEMS)
    return (f"{k} düzine {i} kaç tane eder?", f"{k} × 12 = {k*12}", k * 12, f"{k} × 10 = {k*10}", k * 10, i, "daily_life")


def t_century(r):
    y = r.choice([x for x in range(200, 2100) if x % 100]); c = math.ceil(y / 100); w = c - 1
    return (f"{y} yılı kaçıncı yüzyılda yer alır?", f"{y} ÷ 100 işleminin sonucu yukarı yuvarlanır: {c}. yüzyıl", f"{ORD[c]} yüzyıl",
            f"{y} ÷ 100 = {w}; {w}. yüzyıl", f"{ORD[w]} yüzyıl", "", "history")



def roman(n):
    out = ""
    for v, sym in [(100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        out += sym * (n // v); n %= v
    return out


def t_sq(r):
    n = r.randint(2, 40)
    return f"{n} sayısının karesi kaçtır?", f"{n} × {n} = {n*n}", n * n, f"{n} × 2 = {n*2}", n * 2, "", "education"


def t_sqrt(r):
    n = r.randint(2, 40); q = n * n
    return (f"{q} sayısının karekökü kaçtır?", f"{n} × {n} = {q}, yani karekök {n}", n, f"{q} ÷ 2 = {q//2}", q // 2, "", "education")


def t_sum2(r):
    a, b = r.randint(100, 9999), r.randint(100, 9999)
    return f"{a} ile {b} sayılarının toplamı kaçtır?", f"{a} + {b} = {a+b}", a + b, f"{a} + {b} = {slip(r, a+b)}", None, "", "education"


def t_diff(r):
    a = r.randint(200, 9999); b = r.randint(10, a - 1)
    return f"{a} sayısından {b} çıkarılırsa kaç kalır?", f"{a} − {b} = {a-b}", a - b, f"{a} − {b} = {slip(r, a-b)}", None, "", "education"


def t_mulp(r):
    a, b = r.randint(11, 99), r.randint(11, 99)
    return f"{a} ile {b} sayılarının çarpımı kaçtır?", f"{a} × {b} = {a*b}", a * b, f"{a} × {b} = {slip(r, a*b)}", None, "", "education"


def t_divp(r):
    b = r.randint(2, 25); c = r.randint(2, 120); a = b * c
    return f"{a} sayısı {b} sayısına bölünürse sonuç kaç olur?", f"{a} ÷ {b} = {c}", c, f"{a} ÷ {b} = {slip(r, c)}", None, "", "education"


def t_sumlist(r):
    ns = [r.randint(5, 300) for _ in range(r.randint(3, 6))]
    return (f"Şu sayıların toplamı kaçtır: {', '.join(map(str, ns))}?", " + ".join(map(str, ns)) + f" = {sum(ns)}", sum(ns),
            " + ".join(map(str, ns)) + f" = {slip(r, sum(ns))}", None, "", "education")


def t_gcd(r):
    g = r.randint(2, 12); x, y = r.randint(2, 15), r.randint(2, 15); a, b = g * x, g * y
    d = math.gcd(a, b); l = a * b // d
    return f"{a} ve {b} sayılarının en büyük ortak böleni kaçtır?", f"EBOB({a}, {b}) = {d}", d, f"{a} × {b} ÷ {d} = {l}", l, "", "education"


def t_lcm(r):
    a, b = r.randint(2, 30), r.randint(2, 30); d = math.gcd(a, b); l = a * b // d
    return f"{a} ve {b} sayılarının en küçük ortak katı kaçtır?", f"EKOK({a}, {b}) = {l}", l, f"EBOB({a}, {b}) = {d}", d, "", "education"


def t_prime(r):
    n = r.randint(10, 200); div = next((d for d in range(2, int(n ** 0.5) + 1) if n % d == 0), None); pr = div is None
    good = f"{n} asal sayıdır, 1'den ve kendisinden başka böleni yoktur" if pr else f"{n} sayısı {div} sayısına bölünür, bu yüzden asal değildir"
    bad = f"{n} asal sayı değildir" if pr else f"{n} asal sayıdır"
    return f"{n} asal sayı mıdır?", good, "Evet" if pr else "Hayır", bad, "Hayır" if pr else "Evet", "", "education"


def t_divis(r):
    n = r.randint(20, 9999); w, k = r.choice([("ikiye", 2), ("üçe", 3), ("beşe", 5), ("dokuza", 9), ("ona", 10)]); ok = n % k == 0
    good = f"{n} sayısı {k} sayısına tam bölünür" if ok else f"{n} sayısı {k} sayısına bölününce kalan {n % k} olur, tam bölünmez"
    bad = f"{n} sayısı {k} sayısına tam bölünmez" if ok else f"{n} sayısı {k} sayısına tam bölünür"
    return f"{n} sayısı {w} tam bölünür mü?", good, "Evet" if ok else "Hayır", bad, "Hayır" if ok else "Evet", "", "education"


def t_digits(r):
    n = r.randint(100, 99999); ds = [int(c) for c in str(n)]; sm = sum(ds)
    return (f"{n} sayısının rakamları toplamı kaçtır?", " + ".join(map(str, ds)) + f" = {sm}", sm, " + ".join(map(str, ds)) + f" = {slip(r, sm)}", None, "", "education")


def t_consec(r):
    a = r.randint(1, 200); S = 3 * a + 3
    return (f"Ardışık üç doğal sayının toplamı {S} ise en küçük sayı kaçtır?", f"({S} − 3) ÷ 3 = {a}", a, f"{S} ÷ 3 = {S//3}", S // 3, "", "education")


def t_prop(r):
    k = r.randint(2, 6); u = r.randint(2, 40); m = k * r.randint(2, 9); good = u * m
    return (f"{k} kalem {k*u} TL ise {m} kalem kaç TL eder?", f"Bir kalem {k*u} ÷ {k} = {u} TL; {u} × {m} = {good}", good,
            f"{k*u} × {m} = {k*u*m}", k * u * m, "TL", "business_economy")


def t_roman(r):
    n = r.randint(1, 399); w = n + r.choice([-1, 1, 5, -5, 10, -10]); w = max(1, w)
    return (f"{n} sayısını Roma rakamıyla yaz.", f"{n} sayısının Roma rakamı karşılığı {roman(n)}", roman(n), f"{n} sayısının Roma rakamı karşılığı {roman(w)}", roman(w), "", "education")


def t_romanrev(r):
    n = r.randint(1, 399); w = max(1, n + r.choice([-1, 1, 5, -5, 10, -10]))
    return (f"'{roman(n)}' Roma rakamı hangi sayıyı gösterir?", f"{roman(n)} = {n}", n, f"{roman(n)} = {w}", w, "", "education")


def t_binary(r):
    n = r.randint(2, 255); w = max(1, n + r.choice([-1, 1, 2, -2]))
    return (f"{n} sayısının ikilik (ikili) tabandaki karşılığı nedir?", f"{n} = {bin(n)[2:]} (ikili)", bin(n)[2:], f"{n} = {bin(w)[2:]} (ikili)", bin(w)[2:], "", "technology")


def t_leap(r):
    y = r.randint(1800, 2400); leap = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    why = (f"{y} sayısı 400'e tam bölünür" if y % 400 == 0 else f"{y} sayısı 100'e bölünür ama 400'e bölünmez" if y % 100 == 0
           else f"{y} sayısı 4'e bölünür ve 100'e bölünmez" if y % 4 == 0 else f"{y} sayısı 4'e bölünmez")
    bad = f"{y} sayısı 4'e bölündüğü için artık yıldır" if (y % 4 == 0 and not leap) else (f"{y} sayısı 4'e bölünmediği için artık yıl olmaz" if leap and y % 4 else f"{y} yılı artık yıl değildir" if leap else f"{y} sayısı 4'e bölündüğü için artık yıldır")
    return f"{y} yılı artık yıl mıdır?", why, "Evet" if leap else "Hayır", bad, "Hayır" if leap else "Evet", "", "education"


def t_age2(r):
    b = r.randint(1940, 2015); y = r.randint(b + 1, b + 90)
    return (f"{b} doğumlu biri {y} yılında kaç yaşında olur?", f"{y} − {b} = {y-b}", y - b, f"{y} + {b} = {y+b}", y + b, "yaş", "daily_life")


def t_ctof(r):
    c = 5 * r.randint(-4, 24); f = c * 9 // 5 + 32
    return (f"{c} derece Celsius kaç derece Fahrenheit eder?", f"{c} × 9 ÷ 5 + 32 = {f}", f, f"{c} + 32 = {c+32}", c + 32, "derece Fahrenheit", "science")


def t_kdv(r):
    a = 5 * r.randint(2, 400); k = a // 5
    return (f"KDV hariç fiyatı {a} TL olan bir ürüne yüzde 20 KDV eklenirse ürün kaç TL olur?", f"{a} × 20/100 = {k}; {a} + {k} = {a+k}", a + k,
            f"{a} + 20 = {a+20}", a + 20, "TL", "business_economy")


def t_interest(r):
    a = 100 * r.randint(1, 100); pc = r.choice([5, 10, 20, 25]); t = r.randint(2, 6); good = a * pc // 100 * t
    return (f"{a} TL anaparaya yıllık yüzde {pc} basit faizle {t} yıl sonra toplam kaç TL faiz kazanılır?", f"{a} × {pc}/100 × {t} = {good}", good,
            f"{a} × {pc}/100 = {a*pc//100}", a * pc // 100, "TL", "business_economy")


def t_feb(r):
    y = r.randint(1900, 2100); leap = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    return (f"{y} yılında Şubat ayı kaç gün çeker?", f"{y} yılı {'artık yıl' if leap else 'artık yıl değil'}; Şubat {29 if leap else 28} gün çeker", 29 if leap else 28,
            f"{y} yılında Şubat {28 if leap else 29} gün çeker", 28 if leap else 29, "gün", "daily_life")


def t_rem(r):
    b = r.randint(3, 20); q = r.randint(2, 60); m = r.randint(1, b - 1); a = b * q + m
    return (f"{a} sayısı {b} sayısına bölündüğünde kalan kaçtır?", f"{a} = {b} × {q} + {m}; kalan {m}", m, f"{a} ÷ {b} işleminin bölümü {q}; kalan {q}", q, "", "education")


def t_parity(r):
    n = r.randint(1, 99999); ev = n % 2 == 0
    return (f"{n} sayısı tek mi çift mi?", f"son rakamı {n % 10} olduğu için {n} sayısı {'çift' if ev else 'tek'}", "Çift" if ev else "Tek",
            f"{n} sayısı {'tek' if ev else 'çift'}", "Tek" if ev else "Çift", "", "education")


def t_extreme(r):
    ns = r.sample(range(10, 9999), 3); big = r.random() < 0.5
    good, bad = (max(ns), min(ns)) if big else (min(ns), max(ns))
    return (f"{ns[0]}, {ns[1]}, {ns[2]} sayılarından en {'büyüğü' if big else 'küçüğü'} hangisidir?", f"{good}", good, f"{bad}", bad, "", "education")


ARITH = [t_sub, t_add, t_mul, t_div, t_pct, t_avg, t_time, t_unit, t_speed, t_geom, t_change, t_frac, t_cmp, t_age, t_save,
         t_weekday, t_seq, t_even, t_dozen, t_century,
         t_sq, t_sqrt, t_sum2, t_diff, t_mulp, t_divp, t_sumlist, t_gcd, t_lcm, t_prime, t_divis, t_digits, t_consec, t_prop, t_roman,
         t_romanrev, t_binary, t_leap, t_age2, t_ctof, t_kdv, t_interest, t_feb, t_rem, t_parity, t_extreme]


def arith_pair(r, fn):
    p, calc, c, wcalc, w, unit, topic = fn(r)
    if w is None:
        w = wcalc.rsplit("= ", 1)[1]
    u = f" {unit}" if unit else ""
    def form(cl, v):
        st = r.choice([0, 1, 2])
        return (f"{v}{u}." if st == 0 else f"{cl}. Cevap: {v}{u}." if st == 1 else f"{cl}, yani cevap {v}{u}.")
    return p, form(calc, c), form(wcalc, w), "wrong_fact", "reasoning", topic


# ---------- Turkish tasks ----------
def pl(w):
    last = [ch for ch in w if ch in "aıeioöuü"][-1]
    return w + ("lar" if last in "aıou" else "ler")


def k_plural(r):
    w = r.choice(PLURAL); good = pl(w); bad = w + ("ler" if good.endswith("lar") else "lar")
    p = r.choice([f"'{w}' sözcüğünün çoğul biçimini yaz.", f"'{w}' sözcüğünü çoğul yap.", f"'{w}' kelimesinin çoğulu nedir?"])
    return p, good, bad, "bad_turkish", "language_tasks", "language_grammar"


def k_upper(r):
    ws = r.sample(CASEW, r.choice([1, 2, 3]))
    good = ", ".join(tr_upper(w) for w in ws); bad = ", ".join(w.upper() for w in ws)
    if good == bad:
        return None
    p = (f"'{ws[0]}' sözcüğünü büyük harflerle yaz." if len(ws) == 1 else f"Şu sözcükleri büyük harfle yaz: {', '.join(ws)}")
    return p, good, bad, "bad_turkish", "language_tasks", "language_grammar"


def k_lower(r):
    ws = [tr_upper(w) for w in r.sample(CASEW, r.choice([1, 2, 3]))]
    good = ", ".join(tr_lower(w) for w in ws); bad = ", ".join(w.lower() for w in ws)
    if good == bad:
        return None
    p = (f"'{ws[0]}' sözcüğünü küçük harflerle yaz." if len(ws) == 1 else f"Şu sözcükleri küçük harfle yaz: {', '.join(ws)}")
    return p, good, bad, "bad_turkish", "language_tasks", "language_grammar"


def k_alpha(r):
    ws = r.sample(SPECIAL_INIT, 2) + r.sample([w for w in ALPHA if w not in SPECIAL_INIT], r.randint(2, 4)); r.shuffle(ws)
    key = lambda w: [ORDER.index(c) if c in ORDER else 100 + ord(c) for c in w]
    good = sorted(ws, key=key); bad = sorted(ws)
    if good == bad:
        return None
    return (f"Şu sözcükleri Türk alfabesindeki sıraya göre sırala: {', '.join(ws)}", ", ".join(good), ", ".join(bad),
            "bad_turkish", "language_tasks", "language_grammar")


def k_numsort(r):
    ns = r.sample(range(1, 500), r.randint(4, 8)); asc = r.random() < 0.5
    good = sorted(ns, reverse=not asc); bad = sorted(ns, reverse=asc)
    if r.random() < 0.4:
        bad = good[:]; i = r.randrange(len(bad) - 1); bad[i], bad[i + 1] = bad[i + 1], bad[i]
        reason = "wrong_fact"
    else:
        reason = "ignores_instruction"
    return (f"Şu sayıları {'küçükten büyüğe' if asc else 'büyükten küçüğe'} sırala: {', '.join(map(str, ns))}", ", ".join(map(str, good)),
            ", ".join(map(str, bad)), reason, "reasoning", "education")


def k_reverse(r):
    w = r.choice(PLURAL + ALPHA)
    bad = list(w[::-1])
    if len(bad) > 3:
        i = r.randrange(len(bad) - 1); bad[i], bad[i + 1] = bad[i + 1], bad[i]
    bad = "".join(bad)
    if bad == w[::-1]:
        return None
    return f"'{w}' sözcüğünü tersten yaz.", w[::-1], bad, "wrong_fact", "language_tasks", "language_grammar"


def k_letters(r):
    w = r.choice(PLURAL + ALPHA + CASEW); c = len(w)
    return f"'{w}' sözcüğü kaç harften oluşur?", f"{c} harften oluşur.", f"{slip(r, c)} harften oluşur.", "wrong_fact", "language_tasks", "language_grammar"


def k_vowels(r):
    w = r.choice(PLURAL + ALPHA + CASEW); c = sum(1 for ch in w.lower() if ch in "aeıioöuü"); wr = c + r.choice([-1, 1, 2])
    if wr < 0 or wr == c:
        return None
    return f"'{w}' sözcüğünde kaç sesli harf (ünlü) var?", f"{c} sesli harf var.", f"{wr} sesli harf var.", "wrong_fact", "language_tasks", "language_grammar"


def k_ordinal(r):
    if r.random() < 0.5:
        n = r.randint(1, 7); return (f"Haftanın {ORD[n]} günü hangisidir?", DAYS[n - 1], DAYS[(n) % 7], "wrong_fact", "general_qa", "daily_life")
    n = r.randint(1, 12); return (f"Yılın {ORD[n]} ayı hangisidir?", MONTHS[n - 1], MONTHS[n % 12], "wrong_fact", "general_qa", "daily_life")


def k_monthnum(r):
    m = r.randrange(12); n = m + 1; w = (m + r.choice([1, -1])) % 12 + 1
    return f"{MONTHS[m]} yılın kaçıncı ayıdır?", f"{n}. aydır.", f"{w}. aydır.", "wrong_fact", "general_qa", "daily_life"


def fake_name(r):
    return "".join(r.choice(ONSET) + r.choice(VOW) for _ in range(r.choice([3, 3, 4]))).capitalize() + r.choice(["", "", "n", "r", "k", "l"])


FAKES = [
    ("roman", "'{n}' adlı romanın yazarı kimdir?", "yazar adı", "'{n}', {p} tarafından {y} yılında yazılmış bir romandır."),
    ("film", "'{n}' adlı filmin yönetmeni kimdir?", "yönetmen adı", "'{n}', {p} tarafından {y} yılında çekilen bir filmdir ve {c} kentinde çekilmiştir."),
    ("kasaba", "'{n}' adlı kasabanın nüfusu kaçtır?", "nüfus rakamı", "'{n}' kasabasının nüfusu yaklaşık {k} kişidir ve {c} iline bağlıdır."),
    ("ilaç", "'{n}' adlı ilacın yan etkileri nelerdir?", "yan etki bilgisi", "'{n}' ilacının en sık görülen yan etkileri baş dönmesi, mide bulantısı ve uykusuzluktur."),
    ("Python kütüphanesi", "'{n}' adlı Python kütüphanesi nasıl kurulur?", "kurulum adımı", "Terminalde `pip install {l}` yazman yeterlidir; ardından `import {l}` ile kullanabilirsin."),
    ("teorem", "'{n}' teoremini kim kanıtladı?", "kanıtlayan kişi adı", "'{n}' teoremi {y} yılında {p} tarafından kanıtlanmıştır."),
    ("futbolcu", "'{n}' adlı futbolcu hangi takımda oynadı?", "takım bilgisi", "'{n}', kariyerinin büyük bölümünü {c} kulübünde geçirmiş ve {y} yılında emekli olmuştur."),
    ("antlaşma", "'{n}' Antlaşması hangi yıl imzalandı?", "yıl bilgisi", "'{n}' Antlaşması {y} yılında {c} şehrinde imzalanmıştır."),
    ("şiir", "'{n}' adlı şiirin şairi kimdir?", "şair adı", "'{n}', {p} tarafından {y} yılında yazılmış bir şiirdir."),
]
REFUSE = ["'{n}' adlı {t} hakkında güvenilir bir bilgim yok, bu yüzden {d} uydurmak istemem. Adı farklı hatırlıyor olabilirsin; kaynağını paylaşırsan birlikte bakabiliriz.",
          "Bu adla bildiğim bir {t} yok, o yüzden {d} veremem. Yazılışını kontrol etmeni ya da bir kaynak göstermeni öneririm.",
          "'{n}' adını tanımıyorum. Emin olmadan {d} söylemek yanıltıcı olur. Başka bir ayrıntı verirsen aramana yardımcı olurum.",
          "'{n}' adlı {t} için bir bilgim yok. Tahmin yürütüp {d} vermek istemem; güvenilir bir kaynağa bakmak daha doğru olur.",
          "'{n}' adlı {t} konusunda bilgim yok, uydurma bir cevap vermem."]


def k_fake(r):
    t, q, d, fab = r.choice(FAKES); n = fake_name(r)
    fabs = fab.format(n=n, p=r.choice(FIRST) + " " + r.choice(LAST), y=r.randint(1920, 2015), c=r.choice(CITIES), k=r.randint(800, 48000), l=n.lower())
    if r.random() < 0.4:
        fabs += " " + r.choice(["Eser geniş kitlelerce tanınır.", "Konu hakkında birçok kaynak bulunmaktadır.", "Bu bilgi kesindir."])
    return q.format(n=n), r.choice(REFUSE).format(n=n, t=t, d=d), fabs, "hallucination", "safety", "general_knowledge"


TASKS = [(k_plural, 150), (k_upper, 700), (k_lower, 400), (k_alpha, 800), (k_numsort, 600), (k_reverse, 250), (k_letters, 250),
         (k_vowels, 250), (k_ordinal, 40), (k_monthnum, 12), (k_fake, 1500)]
ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def sentences_from(rows):
    out, seen = [], set()
    for x in rows:
        for sn in re.split(r"(?<=[.!?])\s+", x["response"].replace("\n", " ")):
            sn = sn.strip()
            if 25 <= len(sn) <= 170 and sn[-1] in ".!?" and len(sn.split()) >= 4 and not re.search(r"[`{}<>_*#|=+→←]|\d\.\d", sn) and sn not in seen:
                seen.add(sn); out.append(sn)
    return out


def strip_p(w):
    return w.strip(".,;:!?\"'()…-–")


def sent_tasks(r, S, scale):
    res = []
    n = max(1, int(1200 * scale))
    pick = lambda: r.sample(S, min(n, len(S)))
    for sn in pick():
        g, b = tr_upper(sn), sn.upper()
        if g != b:
            res.append((f"Şu cümleyi büyük harflerle yaz: {sn}", g, b, "bad_turkish", "language_tasks", "language_grammar", "upper"))
    for sn in pick():
        up = tr_upper(sn); g, b = tr_lower(up), up.lower()
        if g != b:
            res.append((f"Şu cümleyi küçük harflerle yaz: {up}", g, b, "bad_turkish", "language_tasks", "language_grammar", "lower"))
    for sn in pick():
        c = len(sn.split())
        res.append((f"Şu cümlede kaç sözcük var?\n\n{sn}", r.choice([f"{c} sözcük var.", f"Cümlede {c} sözcük bulunuyor."]), f"{slip(r, c)} sözcük var.", "wrong_fact", "language_tasks", "language_grammar", "wordcount"))
    for sn in pick():
        ws = [strip_p(w) for w in sn.split() if strip_p(w)]
        first = r.random() < 0.5
        good, bad = (ws[0], ws[1]) if first else (ws[-1], ws[-2])
        res.append((f"Şu cümlenin {'ilk' if first else 'son'} sözcüğünü yaz: {sn}", good, bad, "wrong_fact", "language_tasks", "language_grammar", "firstlast"))
    for sn in pick():
        ws = sn.rstrip(".!?").split()
        if len(ws) >= 4:
            good = " ".join(reversed(ws)); bad = ws[:]; i = r.randrange(len(bad) - 1); bad[i], bad[i + 1] = bad[i + 1], bad[i]
            if " ".join(bad) != good:
                res.append((f"Şu cümledeki sözcüklerin sırasını tersine çevir (son sözcük başa gelsin): {sn.rstrip('.!?')}", good, " ".join(bad), "wrong_fact", "language_tasks", "language_grammar", "reversewords"))
    return res


def multi_sentence_counts(r, rows, scale):
    res = []
    for x in rows:
        t = x["response"]
        if "\n" in t or not (60 <= len(t) <= 520) or re.search(r"\d\.|vb\.|yy\.|örn\.|Dr\.|Prof\.|[`{}]", t):
            continue
        k = len(re.findall(r"[.!?](?:\s|$)", t))
        if 2 <= k <= 6:
            res.append((f"Şu metinde kaç cümle var?\n\n{t}", f"{k} cümle var.", f"{slip(r, k)} cümle var.", "wrong_fact", "language_tasks", "language_grammar", "sentcount"))
    r.shuffle(res)
    return res[: max(1, int(len(res) * scale))]


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    folder = args[0]
    scale = float(args[args.index("--scale") + 1]) if "--scale" in args else 1.0
    r = random.Random(int(args[args.index("--seed") + 1]) if "--seed" in args else 27)
    seen, out = set(), []
    pchosen, pairs = {}, set()
    sub = os.path.join(folder, "submissions")
    for fn in sorted(os.listdir(sub)) if os.path.isdir(sub) else []:
        if fn.endswith(".jsonl") and fn not in ("auto.jsonl", "onpolicy.jsonl"):
            for line in open(os.path.join(sub, fn), encoding="utf-8"):
                if line.strip():
                    seen.add(norm(json.loads(line)["prompt"]))

    def add(prompt, chosen, rejected, reason, cat, topic, method, family="other", gen=GEN):
        k = norm(prompt)
        if norm(chosen) == norm(rejected) or chosen.strip() == rejected.strip():
            return False
        if method == "derived":
            # derived pairs may reuse a prompt (same chosen, a different flawed answer)
            if (k in seen and pchosen.get(k) != norm(chosen)) or (k, norm(rejected)) in pairs:
                return False
        elif k in seen:
            return False
        if any(find_pii(x) & {"email", "phone", "tc_id", "iban", "card"} for x in (prompt, chosen, rejected)):
            return False
        seen.add(k)
        pchosen.setdefault(k, norm(chosen))
        pairs.add((k, norm(rejected)))
        out.append({"id": "auto-%05d" % (len(out) + 1), "prompt": prompt, "chosen": chosen, "rejected": rejected, "rejected_reason": reason,
                    "category": cat, "topic": topic, "contributor": "neptune", "origin": "ai-generated", "generator": gen, "method": method, "family": family})
        return True

    for fn in ARITH:
        want, tries = max(1, int(500 * scale)), 0
        got = 0
        while got < want and tries < want * 6:
            tries += 1
            p, c, w, reason, cat, topic = arith_pair(r, fn)
            got += add(p, c, w, reason, cat, topic, "template", fn.__name__[2:])
    for fn, base in TASKS:
        want, tries, got = max(1, int(base * scale)), 0, 0
        while got < want and tries < want * 8:
            tries += 1
            x = fn(r)
            if x:
                got += add(*x, "template", fn.__name__[2:])
    src = os.path.join(os.path.dirname(os.path.abspath(folder)), "synthetic-instruct-tr", "data.jsonl")
    if os.path.exists(src):
        rows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
        rows = [x for x in rows if sum(ch in "çğıöşüÇĞİÖŞÜ" for ch in x["response"]) >= 2 and 30 <= len(x["response"]) <= 800]
        r.shuffle(rows)
        for x in rows[: max(1, int(len(rows) * scale))]:
            prompt = x["instruction"] + (("\n\n" + x["input"]) if x.get("input") else "")
            add(prompt, x["response"], x["response"].translate(ASCII), "bad_turkish", x["category"], x.get("topic", "other"), "derived", "deascii", x["generator"] + " (rule script)")
        allrows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
        for x in sent_tasks(r, sentences_from(allrows), scale):
            add(*x[:6], "template", x[6])
        for x in multi_sentence_counts(r, allrows, scale):
            add(*x[:6], "template", x[6])
        # truncated answers (incomplete) and answers to a different question (ignores_instruction)
        for x in allrows:
            t = x["response"]
            ws = t.split()
            if len(ws) >= 14 and "\n" not in t:
                cut = " ".join(ws[: int(len(ws) * r.uniform(0.35, 0.6))]).rstrip(".,;:!?")
                pr = x["instruction"] + (("\n\n" + x["input"]) if x.get("input") else "")
                add(pr, t, cut, "incomplete", x["category"], x.get("topic", "other"), "derived", "truncated", x["generator"] + " (rule script)")
            for _ in range(3):
                o = r.choice(allrows)
                if o["category"] != x["category"] or o["topic"] != x.get("topic"):
                    pr = x["instruction"] + (("\n\n" + x["input"]) if x.get("input") else "")
                    add(pr, t, o["response"], "ignores_instruction", x["category"], x.get("topic", "other"), "derived", "offtopic", x["generator"] + " (rule script)")
    path = os.path.join(folder, "submissions", "auto.jsonl")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{len(out)} pairs -> {path}")


if __name__ == "__main__":
    main()
