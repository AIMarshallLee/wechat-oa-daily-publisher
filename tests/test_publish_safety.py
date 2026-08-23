import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import wechat_publish  # noqa: E402


class PublishSafetyTest(unittest.TestCase):
    def test_normalized_hash_ignores_title_and_topics(self):
        first = "# 标题 A\n\n正文内容\n\n#话题A#"
        second = "# 标题 B\n\n正文内容\n\n#话题B#"
        self.assertEqual(wechat_publish.normalized_body_hash(first), wechat_publish.normalized_body_hash(second))

    def test_completed_body_hashes_reads_prior_records(self):
        state = {"completed": {"batch": {"body_hashes": ["abc", "def"]}}}
        self.assertEqual(wechat_publish.completed_body_hashes(state), {"abc", "def"})

    def test_cleanup_flag_is_rejected_before_publish(self):
        with self.assertRaises(SystemExit):
            wechat_publish.parse_args(["daily/example", "--cleanup-old-drafts"])

    def test_dry_run_article_image_uses_local_placeholder_url(self):
        with tempfile.NamedTemporaryFile() as image:
            image.write(b"demo-image")
            image.flush()
            wechat_publish.DRY_RUN = True
            url = wechat_publish.upload_article_image(image.name)
            self.assertTrue(url.startswith("https://example.invalid/wechat-oa-dry-run/"))
            wechat_publish.DRY_RUN = False


if __name__ == "__main__":
    unittest.main()
