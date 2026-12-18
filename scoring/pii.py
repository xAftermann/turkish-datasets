"""Personal-data detection shared by validate.py and score.py."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?90|0)?\s?\(?5\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
TC_CAND = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
IBAN = re.compile(r"(?i)\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b")
CARD_CAND = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
HANDLE = re.compile(r"(?<![\w.])@[A-Za-z0-9_.]{3,}")
ADDRESS = re.compile(r"(?i)\b(?:mah\.?|mahallesi|sok\.?|sokak|cad\.?|caddesi|apt\.?|apartman[ıi])\b"
                     r"[^.\n]{0,60}\bno\s*[:.]?\s*\d+")

HARD = ("email", "phone", "tc_id", "iban", "card")   # reject
SOFT = ("handle", "address")                          # review


def valid_tc(s):
    if len(s) != 11 or not s.isdigit() or s[0] == "0":
        return False
    d = [int(c) for c in s]
    if ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10 != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        n = int(ch)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        alt = not alt
    return total % 10 == 0


def find_pii(text):
    """Return a set of PII type names found in text."""
    found = set()
    if EMAIL.search(text):
        found.add("email")
    if PHONE.search(text):
        found.add("phone")
    if any(valid_tc(m.group()) for m in TC_CAND.finditer(text)):
        found.add("tc_id")
    if IBAN.search(text):
        found.add("iban")
    for m in CARD_CAND.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn(digits):
            found.add("card")
            break
    if HANDLE.search(text):
        found.add("handle")
    if ADDRESS.search(text):
        found.add("address")
    return found
