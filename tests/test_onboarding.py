import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import doctor  # noqa: E402
import init_customer  # noqa: E402


class OnboardingTest(unittest.TestCase):
    def test_initialize_creates_private_customer_structure(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "customer-data"
            init_customer.initialize(data_dir, brand="测试品牌", author="测试作者")
            config = json.loads((data_dir / "wechat_config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["brand"], "测试品牌")
            self.assertEqual(config["author"], "测试作者")
            self.assertTrue((data_dir / "templates" / "01.md").exists())

    def test_doctor_detects_placeholder_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "customer-data"
            init_customer.initialize(data_dir)
            result = doctor.check(data_dir, data_dir / "templates")
            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("appid" in item for item in result["problems"]))

    def test_doctor_rejects_wrong_template_names(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "customer-data"
            init_customer.initialize(data_dir)
            (data_dir / "templates" / "03.md").unlink()
            (data_dir / "templates" / "任意名称.md").write_text("{{keyword}}", encoding="utf-8")
            result = doctor.check(data_dir, data_dir / "templates")
            self.assertTrue(any("03.md" in item for item in result["problems"]))
