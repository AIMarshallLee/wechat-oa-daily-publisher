import sys
import tempfile
import unittest
import zipfile
import json
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_client_package  # noqa: E402


class ClientPackageTest(unittest.TestCase):
    def make_ready_customer_data(self, data):
        modules = [f"模块{index}" for index in range(1, 9)]
        (data / "keyword_library.json").write_text(
            json.dumps({"meta": {"sequence": modules}, "modules": {name: [f"{name}行业词"] for name in modules}}, ensure_ascii=False),
            encoding="utf-8",
        )
        (data / "keyword_rules.json").write_text("{}", encoding="utf-8")
        (data / "used_keywords.json").write_text("{}", encoding="utf-8")
        config = {"app" + "id": "wx" + "client", "se" + "cret": "client" + "secret", "author": "客户作者"}
        (data / "wechat_config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        (data / "templates").mkdir()
        for index in range(1, 9):
            (data / "templates" / f"{index:02d}.md").write_text("# {{keyword}}", encoding="utf-8")

    def test_client_assets_are_included_but_credentials_and_runtime_are_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            data = Path(directory) / "client-data"
            (root / "README.md").parent.mkdir(parents=True)
            (root / "README.md").write_text("demo", encoding="utf-8")
            (root / "customer-data").mkdir()
            (root / "customer-data" / "README.md").write_text("example", encoding="utf-8")
            data.mkdir()
            (data / "README.md").write_text("demo instructions", encoding="utf-8")
            (data / "keyword_library.example.json").write_text("{}", encoding="utf-8")
            (data / "keyword_rules.example.json").write_text("{}", encoding="utf-8")
            (data / "used_keywords.example.json").write_text("{}", encoding="utf-8")
            self.make_ready_customer_data(data)
            (data / ".runtime").mkdir()
            (data / ".runtime" / "run.json").write_text("private", encoding="utf-8")
            (data / "keyword_library.backup.json").write_text("old", encoding="utf-8")
            archive_path = Path(directory) / "client.zip"
            with patch.object(build_client_package, "ROOT", root), patch.object(build_client_package.build_demo_package, "ROOT", root), patch.object(build_client_package.doctor, "check", return_value={"status": "pass", "problems": []}):
                build_client_package.build(data, archive_path)
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
                library = archive.read("wechat-oa-daily-publisher-client/customer-data/keyword_library.json").decode("utf-8")
            self.assertIn("模块1行业词", library)
            self.assertIn("wechat-oa-daily-publisher-client/customer-data/templates/01.md", names)
            self.assertNotIn("wechat-oa-daily-publisher-client/customer-data/wechat_config.json", names)
            self.assertFalse(any(".runtime" in name or ".backup" in name for name in names))

    def test_rejects_missing_required_delivery_files(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "client-data"
            data.mkdir()
            (data / "keyword_library.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "尚未就绪"):
                build_client_package.build(data, Path(directory) / "client.zip")

    def test_rejects_credentials_in_allowed_customer_file(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "client-data"
            data.mkdir()
            self.make_ready_customer_data(data)
            credential_key = "se" + "cret"
            (data / "keyword_rules.json").write_text(json.dumps({credential_key: "bad" + "value"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "疑似凭证"):
                build_client_package.build(data, Path(directory) / "client.zip")

    def test_rejects_unexpected_customer_files(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "client-data"
            data.mkdir()
            (data / "secret.txt").write_text("must-not-ship", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "只允许"):
                build_client_package.customer_files(data)

    def test_rejects_symbolic_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "client-data"
            data.mkdir()
            outside = root / "outside.json"
            outside.write_text("private", encoding="utf-8")
            (data / "keyword_library.json").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "符号链接"):
                build_client_package.customer_files(data)

    def test_rejects_output_inside_customer_data(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "client-data"
            data.mkdir()
            (data / "keyword_library.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "不能位于客户数据目录内"):
                build_client_package.build(data, data / "keyword_library.json")


if __name__ == "__main__":
    unittest.main()
