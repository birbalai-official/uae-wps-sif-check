"""Tests for sif_check.py. Run with: python -m unittest

The sample files are built from today's date, so the tests keep passing
as time goes on (the checker rejects pay dates more than a year away).
"""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from sif_check import check


class SifCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        today = date.today()
        self.end = today.replace(day=1) - timedelta(days=1)  # last day of last month
        self.start = self.end.replace(day=1)
        self.days = (self.end - self.start).days + 1
        self.month = self.end.strftime("%m%Y")
        self.created = today
        self.name = f"1000000000001{today:%y%m%d}093000.SIF"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, lines, name=None):
        path = self.dir / (name or self.name)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def edr(self, person="10000000000001", routing="203320101",
            iban="AE070331234567890123456", days=None, fixed="8000.00", variable="500.00"):
        days = self.days if days is None else days
        return f"EDR,{person},{routing},{iban},{self.start},{self.end},{days},{fixed},{variable},0"

    def scr(self, count=1, total="8500.00"):
        return f"SCR,1000000000001,203320101,{self.created},0930,{self.month},{count},{total},AED,NONE"

    def test_valid_file(self):
        self.assertEqual(check(self.write([self.edr(), self.scr()])), [])

    def test_bad_iban_check_digits(self):
        problems = check(self.write([self.edr(iban="AE070331234567890123457"), self.scr()]))
        self.assertIn("line 1: IBAN is malformed or fails its check digits", problems)

    def test_iban_bank_code_must_match_routing_code(self):
        problems = check(self.write([self.edr(routing="802420101"), self.scr()]))
        self.assertIn("line 1: IBAN bank code doesn't match the routing code", problems)

    def test_days_in_period(self):
        problems = check(self.write([self.edr(days=self.days - 1), self.scr()]))
        self.assertIn(f"line 1: days in period should be {self.days}", problems)

    def test_negative_salary(self):
        problems = check(self.write([self.edr(fixed="-8000.00"), self.scr(total="500.00")]))
        self.assertIn("line 1: salaries need digits, up to 2 decimals and no minus sign", problems)

    def test_total_must_match(self):
        problems = check(self.write([self.edr(), self.scr(total="9000.00")]))
        self.assertIn("line 2: salary total says 9000.00, but the EDR lines add up to 8500.00", problems)

    def test_duplicate_employee(self):
        problems = check(self.write([self.edr(), self.edr(), self.scr(count=2, total="17000.00")]))
        self.assertIn("line 2: employee 10000000000001 appears more than once", problems)

    def test_file_name_must_match_scr(self):
        path = self.write([self.edr(), self.scr()], name="1000000000001991231235959.SIF")
        self.assertIn("file name doesn't match the SCR employer ID, date and time", check(path))

    def test_scr_must_be_last(self):
        problems = check(self.write([self.scr(), self.edr()]))
        self.assertIn("file needs exactly one SCR line, as the last line", problems)


if __name__ == "__main__":
    unittest.main()
