# uae-wps-sif-check

Check a UAE WPS salary information file (SIF) before you upload it to your bank or exchange house.

It's one Python file that uses only the standard library. It lists every problem with its line number, so you can fix the file before the bank rejects it. Some mistakes, such as an invalid routing code or a wrong IBAN, get the whole file rejected.

## Usage

```bash
python sif_check.py 1000000000001261126093000.SIF
```

It prints each problem and exits with code 1, or prints `No problems found.` and exits with 0. That makes it easy to run in CI or as a step before your payroll export is uploaded.

## What it checks

- **Structure:** every line has 10 fields, and there's exactly one SCR line, as the last line. Empty lines and quotation marks aren't allowed.
- **IDs and routing codes:** a 14-character person ID, a 13-digit establishment ID and 9-digit routing codes. Each employee can appear only once.
- **IBANs:** the check digits (the standard mod-97 test), and that the 3-digit bank code inside the IBAN matches digits 2–4 of the routing code.
- **Dates:** the days in the period equal end − start + 1, every pay period falls inside the salary month, pay dates are within a year of today, and the file isn't dated in the future.
- **Money:** no minus signs, at most two decimals, and the SCR count and total match the EDR lines exactly. Amounts are added with `Decimal`, not `float`.
- **File name:** the establishment ID, date and time in the name (`YYMMDDHHMMSS`) match the SCR line.

## What it can't check

- **Whether the IDs exist.** It checks that IDs and routing codes are well formed, not that they're registered in WPS. Only your bank or exchange house can check that.
- **Your agent's exact rules.** Banks and exchange houses differ. Dubai Islamic Bank's guide, for example, allows employer IDs of 13 to 35 characters, and some agents need EVP lines for variable pay. Adjust the patterns at the top of `sif_check.py` to match your agent's SIF guide.

## Example

A valid file for two employees (the IDs and IBANs are made up, but the IBANs have valid check digits), saved as `1000000000001261126093000.SIF`:

```text
EDR,10000000000001,203320101,AE070331234567890123456,2026-10-01,2026-10-31,31,8000.00,500.00,0
EDR,10000000000002,203320101,AE700330000000000004521,2026-10-01,2026-10-31,31,6000.00,0.00,2
SCR,1000000000001,203320101,2026-11-26,0930,102026,2,14500.00,AED,October payroll
```

A broken version, saved as `1000000000001261126101500.SIF`:

```text
EDR,10000000000001,203320101,AE070331234567890123457,2026-10-01,2026-10-31,30,8000.00,500.00,0
EDR,10000000000001,802420101,AE700330000000000004521,2026-09-01,2026-09-30,30,-6000.00,0.00,0
SCR,1000000000001,203320101,2026-11-26,0930,102026,2,14500.00,AED,October payroll
```

```text
$ python sif_check.py 1000000000001261126101500.SIF
line 1: IBAN is malformed or fails its check digits
line 1: days in period should be 31
line 2: employee 10000000000001 appears more than once
line 2: IBAN bank code doesn't match the routing code
line 2: salaries need digits, up to 2 decimals and no minus sign
line 2: pay period isn't in salary month 102026
line 3: salary total says 14500.00, but the EDR lines add up to 8500.00
file name doesn't match the SCR employer ID, date and time
```

These examples are dated November 2026. If you run them much later, you'll also see the "more than a year from today" check.

## Tests

```bash
python -m unittest
```

The tests build their sample files from today's date, so they keep passing over time.

## Background

- [Check a UAE WPS salary file (SIF) in Python before the bank rejects it](https://dev.to/birbalai/check-a-uae-wps-salary-file-sif-in-python-before-the-bank-rejects-it-2m3b) walks through the format and the code.
- [The UAE Wage Protection System](https://birbalai.com/guides/uae-wage-protection-system) covers the rules around the file, such as payment due dates, enforcement and the upgraded WPS.

Sources for the field rules:

- Mashreq, [Guidelines to WPS File Format](https://netbanking.mashreqbank.com/B001/WPS_File_Format_eng.html)
- Mashreq, [IBAN service guidelines](https://www.mashreq.com/uae/business/important-guidelines/iban-service)
- Emirates Islamic, [Salary WPS file creation guide](https://www.emiratesislamic.ae/-/media/ei/pdfs/business-online/salary-and-utility-payments/ei_businessonline_salary_wps_file_creation_user_guide.pdf)
- Dubai Islamic Bank, [WPS file format reference guide](https://www.dib.ae/docs/default-source/wps-guidelines/wps-file-format-reference-guide_v1-1.pdf)

## Licence

MIT. See [LICENSE](LICENSE).

Built by [Birbal AI](https://birbalai.com), an Emirati national company in Abu Dhabi.
