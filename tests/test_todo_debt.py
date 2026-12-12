import os, pathlib, subprocess, sys, tempfile, unittest
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import todo_debt as td

class Debt(unittest.TestCase):
    def test_interest_compounds(self):
        old = {"marker": "TODO", "date": date(2024, 1, 1)}
        new = {"marker": "TODO", "date": date(2026, 1, 1)}
        self.assertGreater(td.debt(old, date(2026, 1, 1)),
                           td.debt(new, date(2026, 1, 1)))

    def test_fixme_costs_more_than_todo(self):
        d = date(2026, 1, 1)
        self.assertGreater(td.debt({"marker": "FIXME", "date": d}, d),
                           td.debt({"marker": "TODO", "date": d}, d))

    def test_buckets(self):
        self.assertEqual(td.bucket(5), "fresh")
        self.assertEqual(td.bucket(1000), "fossil")

    def test_empty_is_debt_free(self):
        self.assertIn("Debt free", td.analyze([])["verdict"])

class Scan(unittest.TestCase):
    def test_scan_and_blame_real_repo(self):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "GIT_AUTHOR_DATE": "2024-01-01T10:00:00",
                   "GIT_COMMITTER_DATE": "2024-01-01T10:00:00"}
            subprocess.run(["git", "init", "-q", d], check=True)
            subprocess.run(["git", "-C", d, "config", "user.email", "a@example.com"], check=True)
            subprocess.run(["git", "-C", d, "config", "user.name", "Alex"], check=True)
            pathlib.Path(d, "app.py").write_text(
                "# TODO: fix this later\nprint('hi')  # FIXME: broken\n")
            subprocess.run(["git", "-C", d, "add", "."], check=True, env=env)
            subprocess.run(["git", "-C", d, "commit", "-qm", "init"], check=True, env=env)
            entries = td.scan(pathlib.Path(d))
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["author"], "Alex")
            self.assertEqual(entries[0]["date"], date(2024, 1, 1))

class Privacy(unittest.TestCase):
    def test_no_network_code(self):
        src = pathlib.Path(td.__file__).read_text()
        for banned in ("socket", "urllib", "requests", "http.client"):
            self.assertNotIn(banned, src)

if __name__ == "__main__":
    unittest.main()
