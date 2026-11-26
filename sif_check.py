"""Check a UAE WPS salary information file (SIF) before you upload it.

Usage: python sif_check.py 1000000000001261126093000.SIF

Field rules differ slightly between banks and exchange houses,
so adjust the patterns below to match your agent's SIF guide.
"""
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

PERSON_ID = re.compile(r"\d{14}")        # employee's labour person ID
EMPLOYER_ID = re.compile(r"\d{13}")      # establishment ID
ROUTING = re.compile(r"\d{9}")           # Central Bank routing code
AMOUNT = re.compile(r"\d+(\.\d{1,2})?")  # no minus sign, at most 2 decimals
TIME = re.compile(r"([01]\d|2[0-3])[0-5]\d")             # HHMM
SALARY_MONTH = re.compile(r"(0[1-9]|1[0-2])\d{4}")       # MMYYYY
FILE_NAME = re.compile(r"(\d{13})(\d{6})(\d{6})\.sif", re.IGNORECASE)


def iban_ok(iban):
    """UAE IBAN: AE, 2 check digits, 3-digit bank code, 16-digit account."""
    if not re.fullmatch(r"AE\d{21}", iban):
        return False
    moved = iban[4:] + iban[:4]
    return int("".join(str(int(ch, 36)) for ch in moved)) % 97 == 1


def to_date(text):
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def check_edr(f, bad, today):
    """Check one employee line. Returns (salary, start, end); any can be None."""
    if not PERSON_ID.fullmatch(f[1]):
        bad("person ID should be 14 digits")
    if not ROUTING.fullmatch(f[2]):
        bad("routing code should be 9 digits")
    account = f[3]
    if account.startswith("AE"):
        if not iban_ok(account):
            bad("IBAN is malformed or fails its check digits")
        elif ROUTING.fullmatch(f[2]) and account[4:7] != f[2][1:4]:
            bad("IBAN bank code doesn't match the routing code")
    elif not account.isdigit():
        bad("account should be an IBAN or a salary card number")

    start, end = to_date(f[4]), to_date(f[5])
    if not (start and end):
        bad("pay dates must be YYYY-MM-DD")
        start = end = None
    elif end < start:
        bad("pay end date is before the start date")
    else:
        if not f[6].isdigit() or int(f[6]) != (end - start).days + 1:
            bad(f"days in period should be {(end - start).days + 1}")
        if max(abs((start - today).days), abs((end - today).days)) > 365:
            bad("pay dates are more than a year from today")

    if not (f[9].isdigit() and int(f[9]) <= 999):
        bad("unpaid leave days should be a number from 0 to 999")
    if not (AMOUNT.fullmatch(f[7]) and AMOUNT.fullmatch(f[8])):
        bad("salaries need digits, up to 2 decimals and no minus sign")
        return None, start, end
    return Decimal(f[7]) + Decimal(f[8]), start, end


def check(path):
    problems = []
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    edrs, scrs, seen = [], [], set()
    today = date.today()

    for n, line in enumerate(lines, start=1):
        def bad(msg, n=n):
            problems.append(f"line {n}: {msg}")

        if not line.strip() or '"' in line:
            bad("empty lines and quotation marks aren't allowed")
            continue
        f = [x.strip() for x in line.split(",")]
        if f[0] not in ("EDR", "SCR", "EVP"):
            bad(f"unknown record type {f[0]!r}")
        elif f[0] == "EVP":
            continue  # variable-pay lines: check against your bank's guide
        elif len(f) != 10:
            bad(f"{f[0]} lines need 10 fields, found {len(f)}")
        elif f[0] == "SCR":
            scrs.append((n, f))
        else:
            if f[1] in seen:
                bad(f"employee {f[1]} appears more than once")
            seen.add(f[1])
            edrs.append((n, check_edr(f, bad, today)))

    if len(scrs) != 1 or scrs[0][0] != len(lines):
        return problems + ["file needs exactly one SCR line, as the last line"]

    n, s = scrs[0]
    def bad(msg):
        problems.append(f"line {n}: {msg}")

    if not EMPLOYER_ID.fullmatch(s[1]):
        bad("establishment ID should be 13 digits")
    if not ROUTING.fullmatch(s[2]):
        bad("employer's routing code should be 9 digits")
    created = to_date(s[3])
    if not created or not TIME.fullmatch(s[4]):
        bad("creation date and time must be YYYY-MM-DD and HHMM")
    elif created > today:
        bad("creation date is in the future")
    if not SALARY_MONTH.fullmatch(s[5]):
        bad("salary month must be MMYYYY")
    if not s[6].isdigit() or int(s[6]) != len(edrs):
        bad(f"EDR count says {s[6]}, but the file has {len(edrs)} EDR lines")
    total = sum((r[0] for _, r in edrs if r[0] is not None), Decimal("0"))
    if not AMOUNT.fullmatch(s[7]) or Decimal(s[7]) != total:
        bad(f"salary total says {s[7]}, but the EDR lines add up to {total:.2f}")
    if s[8] != "AED":
        bad("currency must be AED")

    if SALARY_MONTH.fullmatch(s[5]):
        month = (int(s[5][:2]), int(s[5][2:]))
        for edr_line, (_, start, end) in edrs:
            if start and {(start.month, start.year), (end.month, end.year)} != {month}:
                problems.append(f"line {edr_line}: pay period isn't in salary month {s[5]}")

    name = FILE_NAME.fullmatch(path.name)
    if not name:
        problems.append("file name should be the employer ID, YYMMDDHHMMSS and .SIF")
    elif created and TIME.fullmatch(s[4]):
        if (name[1], name[2], name[3][:4]) != (s[1], created.strftime("%y%m%d"), s[4]):
            problems.append("file name doesn't match the SCR employer ID, date and time")

    def line_no(problem):
        m = re.match(r"line (\d+):", problem)
        return int(m[1]) if m else len(lines) + 1

    return sorted(problems, key=line_no)


if __name__ == "__main__":
    found = check(Path(sys.argv[1]))
    print("\n".join(found) or "No problems found.")
    sys.exit(1 if found else 0)
