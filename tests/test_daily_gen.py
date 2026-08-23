import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import daily_gen  # noqa: E402


class DailyGeneratorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_dir = self.root / "customer-data"
        self.templates = self.root / "templates"
        self.output = self.root / "daily"
        self.data_dir.mkdir()
        self.templates.mkdir()
        modules = ["融资", "专精特新", "高新", "实缴", "加计扣除", "知产", "社保", "政策补贴"]
        (self.data_dir / "keyword_library.json").write_text(
            json.dumps({"modules": {m: [f"{m}服务"] for m in modules}}, ensure_ascii=False), encoding="utf-8"
        )
        (self.data_dir / "used_keywords.json").write_text("{}", encoding="utf-8")
        for index in range(1, 9):
            (self.templates / f"{index:02d}.md").write_text("# 原标题\n![封面:原封面](cover)\n#标签#\n", encoding="utf-8")
        (self.templates / "08_tax.md").write_text("# 原标题\n![封面:原封面](cover)\n#标签#\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_day_is_idempotent_without_force(self):
        day = dt.date(2026, 7, 14)
        first = daily_gen.generate(day, self.data_dir, self.templates, self.output)
        second = daily_gen.generate(day, self.data_dir, self.templates, self.output)
        self.assertEqual(first["status"], "generated")
        self.assertEqual(second["status"], "already_generated")
        self.assertEqual(len(list((self.output / day.isoformat()).glob("*.md"))), 8)

    def test_force_requires_an_explicit_operator_choice(self):
        day = dt.date(2026, 7, 14)
        daily_gen.generate(day, self.data_dir, self.templates, self.output)
        result = daily_gen.generate(day, self.data_dir, self.templates, self.output, force=True)
        self.assertEqual(result["status"], "generated")

    def test_keyword_placeholder_changes_the_body(self):
        template = "# 标题\n正文关键词：{{keyword}}\n#话题#\n"
        first = daily_gen.inject(template, "融资", "关键词甲")
        second = daily_gen.inject(template, "融资", "关键词乙")
        self.assertNotEqual(first, second)
        self.assertIn("关键词甲", first)

    def test_cli_defaults_to_customer_templates(self):
        with patch.object(
            sys,
            "argv",
            [
                "daily_gen.py",
                "2026-07-14",
                "--data-dir",
                str(self.data_dir),
                "--output-root",
                str(self.output),
                "--runtime-dir",
                str(self.root / "runtime"),
            ],
        ), patch.object(daily_gen, "generate", return_value={"status": "generated", "manifest": "test", "articles": []}) as generate:
            daily_gen.main()
        self.assertEqual(generate.call_args.args[2], self.data_dir / "templates")

    def test_cli_generates_from_customer_template_content(self):
        customer_templates = self.data_dir / "templates"
        customer_templates.mkdir()
        for index in range(1, 9):
            (customer_templates / f"{index:02d}.md").write_text(
                "# 客户专属标题\n客户专属标记：{{keyword}}\n#客户#\n", encoding="utf-8"
            )
        with patch.object(
            sys,
            "argv",
            [
                "daily_gen.py",
                "2026-07-15",
                "--data-dir",
                str(self.data_dir),
                "--output-root",
                str(self.output),
                "--runtime-dir",
                str(self.root / "runtime"),
            ],
        ):
            daily_gen.main()
        article = next((self.output / "2026-07-15").glob("*.md"))
        self.assertIn("客户专属标记", article.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
