import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
DEMO = json.loads((HERE / "demo.json").read_text())


class CliTests(unittest.TestCase):
    def cli(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "case.json"
            p.write_text(data if isinstance(data,str) else json.dumps(data))
            run = subprocess.run([sys.executable,str(HERE/"main.py"),str(p)],
                                 capture_output=True,text=True,timeout=5)
            return run.returncode,json.loads(run.stdout),run.stdout

    def test_demo(self):
        code,r,_ = self.cli(DEMO)
        self.assertEqual((code,r["status"],r["total"],r["passed"],r["held"]),
                         (1,"HOLD",4,1,3))
        rows = {a["id"]:a for a in r["calls"]}
        self.assertEqual(rows["correct"]["issues"],[])
        self.assertEqual(rows["wrong-promise"]["issues"],
                         ["spoken_answer_mismatch","spoken_and_verified_disagree"])
        self.assertEqual(rows["unverified"]["issues"],["missing_final_verification"])
        self.assertEqual(rows["stale-source"]["issues"],["stale_verification_revision"])

    def test_pass_exit(self):
        self.assertEqual(self.cli({"calls":[DEMO["calls"][0]]})[0],0)

    def test_empty_hold(self):
        code,r,_ = self.cli({"calls":[]})
        self.assertEqual((code,r["reason"]),(1,"no_calls"))

    def test_duplicate(self):
        code,r,_ = self.cli({"calls":[DEMO["calls"][0]]*2})
        self.assertEqual((code,r["status"]),(2,"INVALID"))

    def test_bad_time(self):
        for bad in ("24:00","9:00","10:60",None,True,"09:00"):
            d=copy.deepcopy(DEMO)
            d["calls"][0]["expected"]["closes"]=bad
            self.assertEqual(self.cli(d)[0],2)

    def test_day_type(self):
        for bad in ("Sat",[],False):
            d=copy.deepcopy(DEMO)
            d["calls"][0]["spoken"]["day"]=bad
            self.assertEqual(self.cli(d)[0],2)

    def test_missing_spoken(self):
        d=copy.deepcopy(DEMO)
        d["calls"][0]["spoken"]=None
        _,r,_=self.cli(d)
        self.assertEqual(r["calls"][0]["issues"],["missing_final_spoken_answer"])

    def test_both_wrong_agree(self):
        d=copy.deepcopy(DEMO)
        d["calls"][0]["spoken"]["closes"]="18:00"
        d["calls"][0]["verified"]["answer"]["closes"]="18:00"
        _,r,_=self.cli(d)
        self.assertEqual(r["calls"][0]["issues"],
                         ["spoken_answer_mismatch","verified_answer_mismatch"])

    def test_missing_field(self):
        d=copy.deepcopy(DEMO)
        del d["calls"][0]["verified"]
        self.assertEqual(self.cli(d)[0],2)

    def test_duplicate_key(self):
        self.assertEqual(self.cli('{"calls":[],"calls":[]}')[0],2)

    def test_deep_malformed(self):
        code,r,_=self.cli("["*2000 + "]"*2000)
        self.assertEqual((code,r["status"]),(2,"INVALID"))

    def test_whitespace_id(self):
        d=copy.deepcopy(DEMO)
        d["calls"][0]["id"]=" correct "
        self.assertEqual(self.cli(d)[0],2)

    def test_order_independent(self):
        self.assertEqual(self.cli({"calls":list(reversed(DEMO["calls"]))})[2],
                         self.cli(DEMO)[2])

    def test_invalid_revision(self):
        d=copy.deepcopy(DEMO)
        d["calls"][0]["verified"]["revision"]=True
        self.assertEqual(self.cli(d)[0],2)


if __name__ == "__main__":
    unittest.main()
