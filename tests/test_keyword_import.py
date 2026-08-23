import json
import sys
import tempfile
import unittest
import datetime as dt
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import import_keywords  # noqa: E402
import daily_gen  # noqa: E402


class KeywordImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "customer-data"
        self.data.mkdir()
        self.rules = self.data / "keyword_rules.json"
        modules = [f"模块{i}" for i in range(1, 9)]
        self.rules.write_text(json.dumps({"sequence": modules, "modules": {name: {"include": [f"词{i}"]} for i, name in enumerate(modules, 1)}}, ensure_ascii=False), encoding="utf-8")
        self.source = self.root / "keywords.csv"
        self.source.write_text("关键词\n词1方案\n词2方案\n词1方案\n未分类内容\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_preview_does_not_write_customer_library(self):
        import_keywords.main(["--input", str(self.source), "--customer-data", str(self.data), "--preview"])
        self.assertFalse((self.data / "keyword_library.json").exists())

    def test_import_uses_the_same_keyword_filter_as_generator(self):
        self.source.write_text("关键词\n有效词条\n这是一个超过生成器最大长度限制的关键词示例文本内容\n", encoding="utf-8")
        cleaned = [import_keywords.clean_keyword(value) for value in import_keywords.read_words(self.source)]
        self.assertIn("有效词条", cleaned)
        self.assertNotIn("这是一个超过生成器最大长度限制的关键词示例文本内容", cleaned)

    def test_duplicate_sequence_is_rejected(self):
        invalid = {"sequence": ["模块1"] * 8, "modules": {"模块1": {"include": ["词"]}}}
        self.rules.write_text(json.dumps(invalid, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "不重复"):
            import_keywords.load_rules(self.rules)

    def test_merge_blocks_removed_existing_modules_without_confirmation(self):
        (self.data / "keyword_library.json").write_text(
            json.dumps({"meta": {}, "modules": {"已移除模块": ["历史关键词"]}}, ensure_ascii=False), encoding="utf-8"
        )
        with self.assertRaisesRegex(RuntimeError, "已移除模块"):
            import_keywords.main(["--input", str(self.source), "--customer-data", str(self.data)])

    def test_explicit_module_removal_is_recorded(self):
        (self.data / "keyword_library.json").write_text(
            json.dumps({"meta": {}, "modules": {"已移除模块": ["历史关键词"]}}, ensure_ascii=False), encoding="utf-8"
        )
        result = import_keywords.main([
            "--input", str(self.source), "--customer-data", str(self.data), "--allow-module-removal"
        ])
        self.assertEqual(result["meta"]["last_import"]["removed_modules"], ["已移除模块"])

    def test_merge_writes_library_and_backup(self):
        old = {"meta": {}, "modules": {"模块1": ["旧词"]}}
        (self.data / "keyword_library.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
        import_keywords.main(["--input", str(self.source), "--customer-data", str(self.data)])
        library = json.loads((self.data / "keyword_library.json").read_text(encoding="utf-8"))
        self.assertIn("旧词", library["modules"]["模块1"])
        self.assertIn("词1方案", library["modules"]["模块1"])
        self.assertEqual(library["meta"]["sequence"], [f"模块{i}" for i in range(1, 9)])
        self.assertTrue(list(self.data.glob("keyword_library.*.backup.json")))
        self.assertTrue(list((self.data / "import-reports").glob("*.json")))

    def test_imported_custom_sequence_generates_eight_articles(self):
        modules = [f"模块{i}" for i in range(1, 9)]
        self.source.write_text("关键词\n" + "\n".join(f"词{i}主题" for i in range(1, 9)), encoding="utf-8")
        import_keywords.main(["--input", str(self.source), "--customer-data", str(self.data)])
        templates = Path(__file__).resolve().parents[1] / "demo-templates"
        output = self.root / "daily"
        result = daily_gen.generate(dt.date(2026, 8, 21), self.data, templates, output)
        self.assertEqual(result["status"], "generated")
        self.assertEqual(len(result["articles"]), 8)
        first = (output / "2026-08-21" / result["articles"][0]["file"]).read_text(encoding="utf-8")
        self.assertIn("模块1内容要点", first)


if __name__ == "__main__":
    unittest.main()
