import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_demo_package  # noqa: E402


class DemoPackageTest(unittest.TestCase):
    def test_only_examples_are_packaged_from_customer_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            private = root / "customer-data"
            private.mkdir(parents=True)
            (root / "README.md").write_text("demo", encoding="utf-8")
            (private / "README.md").write_text("private guide", encoding="utf-8")
            (private / "keyword_rules.example.json").write_text("{}", encoding="utf-8")
            (private / "keyword_library.json").write_text("customer secret words", encoding="utf-8")
            (private / "keyword_rules.json").write_text("customer rules", encoding="utf-8")
            (private / "used_keywords.json").write_text("{}", encoding="utf-8")
            (private / "keyword_library.20260821.backup.json").write_text("old", encoding="utf-8")
            report = private / "import-reports"
            report.mkdir()
            (report / "report.json").write_text("history", encoding="utf-8")
            archive_path = root / "demo.zip"
            with patch.object(build_demo_package, "ROOT", root):
                build_demo_package.build(archive_path)
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
            self.assertIn("wechat-oa-daily-publisher-demo/customer-data/keyword_rules.example.json", names)
            self.assertNotIn("wechat-oa-daily-publisher-demo/customer-data/keyword_library.json", names)
            self.assertFalse(any("import-reports" in name or ".backup" in name for name in names))

    def test_packager_includes_customer_entrypoints(self):
        files = {path.name for path in build_demo_package.allowed_files()}
        self.assertIn("01-初始化客户数据.command", files)
        self.assertIn("01-初始化客户数据.bat", files)
        self.assertIn("04-制作客户交付包.command", files)
        self.assertIn("04-制作客户交付包.bat", files)
        self.assertIn("requirements.txt", files)
        self.assertIn("customer-journey.svg", files)
        self.assertIn("deployment-boundary.svg", files)


if __name__ == "__main__":
    unittest.main()
