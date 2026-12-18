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


ARITH = [t_sub, t_add, t_mul, t_div, t_pct, t_avg, t_time, t_unit, t_speed, t_geom, t_change, t_frac, t_cmp, t_age, t_save,
         t_weekday, t_seq, t_even, t_dozen, t_century]


def arith_pair(r, fn):
    p, calc, c, wcalc, w, unit, topic = fn(r)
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
         (k_vowels, 250), (k_ordinal, 40), (k_monthnum, 12), (k_fake, 700)]
ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    folder = args[0]
    scale = float(args[args.index("--scale") + 1]) if "--scale" in args else 1.0
    r = random.Random(int(args[args.index("--seed") + 1]) if "--seed" in args else 27)
    seen, out = set(), []
    sub = os.path.join(folder, "submissions")
    for fn in sorted(os.listdir(sub)) if os.path.isdir(sub) else []:
        if fn.endswith(".jsonl") and fn != "auto.jsonl":
            for line in open(os.path.join(sub, fn), encoding="utf-8"):
                if line.strip():
                    seen.add(norm(json.loads(line)["prompt"]))

    def add(prompt, chosen, rejected, reason, cat, topic, method):
        k = norm(prompt)
        if k in seen or norm(chosen) == norm(rejected) or chosen.strip() == rejected.strip():
            return False
        if any(find_pii(x) & {"email", "phone", "tc_id", "iban", "card"} for x in (prompt, chosen, rejected)):
            return False
        seen.add(k)
        out.append({"id": "auto-%05d" % (len(out) + 1), "prompt": prompt, "chosen": chosen, "rejected": rejected, "rejected_reason": reason,
                    "category": cat, "topic": topic, "contributor": "neptune", "origin": "ai-generated", "generator": GEN, "method": method})
        return True

    for fn in ARITH:
        want, tries = max(1, int(300 * scale)), 0
        got = 0
        while got < want and tries < want * 6:
            tries += 1
            p, c, w, reason, cat, topic = arith_pair(r, fn)
            got += add(p, c, w, reason, cat, topic, "template")
    for fn, base in TASKS:
        want, tries, got = max(1, int(base * scale)), 0, 0
        while got < want and tries < want * 8:
            tries += 1
            x = fn(r)
            if x:
                got += add(*x, "template")
    src = os.path.join(os.path.dirname(os.path.abspath(folder)), "synthetic-instruct-tr", "data.jsonl")
    if os.path.exists(src):
        rows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
        rows = [x for x in rows if sum(ch in "çğıöşüÇĞİÖŞÜ" for ch in x["response"]) >= 2 and 30 <= len(x["response"]) <= 800]
        r.shuffle(rows)
        for x in rows[: max(1, int(len(rows) * scale))]:
            prompt = x["instruction"] + (("\n\n" + x["input"]) if x.get("input") else "")
            add(prompt, x["response"], x["response"].translate(ASCII), "bad_turkish", x["category"], x.get("topic", "other"), "derived")
    path = os.path.join(folder, "submissions", "auto.jsonl")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{len(out)} pairs -> {path}")


if __name__ == "__main__":
    main()
