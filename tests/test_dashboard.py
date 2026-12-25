"""UI regression checks against separately reconciled v1.1 dashboard snapshots."""
import subprocess
import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_study_answers_and_sql(self):
        root = Path(__file__).resolve().parents[1]
        ui = AppTest.from_file(str(root / "dashboard/app.py"), default_timeout=20).run()
        ui.selectbox(key="band").select("Day").run()
        for i in range(1, 13):
            with self.subTest(question=i):
                ui.selectbox(key="study_question").select(f"Q{i}").run()
                self.assertFalse(ui.exception)
                self.assertEqual(ui.code[0].value.strip(),
                                 (root / f"sql/q{i:02}.sql").read_text(encoding="utf-8").strip())
                self.assertIn(f"**Q{i} · ", " ".join(el.value for el in ui.tabs[0].markdown))
        self.assertIn("14.85%", " ".join(el.value for el in ui.tabs[0].markdown))
        ui.button[0].click().run()
        self.assertEqual(ui.selectbox(key="study_question").value, "Q6")

    def test_filters_and_reset(self):
        app = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"
        ui = AppTest.from_file(str(app), default_timeout=20).run()

        def check(*labels):
            self.assertFalse(ui.exception)
            body = " ".join(el.value for el in ui.get("html"))
            for label in labels:
                self.assertIn(label,body)

        check("29,343","₹13,940,154","₹475.08","−₹24.36","85.72%","80.31%")
        ui.selectbox(key="band").select("All").run()
        check("173,726","₹97,003,805","₹558.37","₹74.74","84.40%","68.90%")
        for key,value in [("band","Night"),("week","W2026-11-16"),("arm","control"),("city","Hyderabad")]:
            ui.selectbox(key=key).select(value).run()
        check("Daily · Hyderabad",">287<","₹140,036","₹487.93","−₹49.11","14.34%","79.79%")
        self.assertEqual(len(ui.dataframe[0].value),7)
        ui.selectbox(key="city").set_value(None).run()
        self.assertIn("No deliveries",ui.info[0].value)
        ui.button[0].click().run()
        check("29,343","−₹24.36","Weekly · All cities")

    def test_full_study_keeps_scope(self):
        app = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"
        ui = AppTest.from_file(str(app), default_timeout=20).run()
        ui.selectbox(key="city").select("Mumbai").run()
        self.assertFalse(ui.exception)
        tab = ui.tabs[2]
        self.assertEqual(tab.label, "Daytime & forecast")
        self.assertIn("Full study", tab.caption[0].value)
        body = " ".join(el.value for el in tab.markdown)
        for value in ("3.439", "₹7.75", "14,152", "12,585–15,719", "23 Nov"):
            self.assertIn(value, body)

    def test_entrypoint_without_project_on_pythonpath(self):
        # Module-mode tests can mask missing imports in the console launcher.
        script = """
import sys
from streamlit.testing.v1 import AppTest
ui = AppTest.from_file(sys.argv[1], default_timeout=20).run()
if ui.exception or len(ui.tabs) != 3:
    raise RuntimeError([e.value for e in ui.exception])
"""
        app = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"
        subprocess.run([sys.executable, "-I", "-c", script, str(app)], check=True, timeout=40)
