"""Offline unit tests for scripts/apply_blog_draft.py."""

from __future__ import annotations

import base64
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_blog_draft  # noqa: E402


SAMPLE_BODY = (
    "在交错松耦合推进下，一步载荷滞后等价于相位角 $\\theta = 2\\pi / N$ 的旋转。\\n\\n"
    "即使单个 CFD 子步已经完全收敛，虚假阻尼残差仍然会把微弱正阻尼的符号翻转，将真实颤振误算成收敛。\\n\\n"
    "实测每周期 64 步算例的数值误差显著高于预期，仅靠加密步长压缩到 1% 以内需要约 1840 步；采用单步模态回退校正器后，几乎不增加额外计算耗时即可将残差降至五阶。"
).replace("\\n", "\n")


class ApplyBlogDraftTests(unittest.TestCase):
    def test_valid_gz_payload_and_frontmatter(self) -> None:
        md = (
            "---\n"
            'title: "交错松耦合 FSI 相位滞后误差分析"\n'
            "date: 2026-12-17\n"
            "slug: fsi-phase-lag\n"
            'summary: "一步载荷滞后带来的虚假阻尼符号翻转拆解"\n'
            'tags: ["FSI", "CFD"]\n'
            "draft: true\n"
            "---\n\n"
            + SAMPLE_BODY
        )
        raw = json.dumps({
            "date": "2026-12-17",
            "slug": "fsi-phase-lag",
            "doc_title": "BlogDraft_2026-12-17",
            "doc_id": "doc123",
            "markdown": md,
        }).encode("utf-8")
        b64 = base64.b64encode(gzip.compress(raw)).decode("ascii")
        decoded = apply_blog_draft.decode_gz_b64_payload(b64)
        res = apply_blog_draft.process_draft(
            decoded["markdown"],
            payload_date=decoded["date"],
            payload_slug=decoded["slug"],
            doc_title=decoded["doc_title"],
            doc_id=decoded["doc_id"],
        )
        self.assertEqual(res["post_date"], "2026-12-17")
        self.assertEqual(res["slug"], "fsi-phase-lag")
        self.assertEqual(res["branch_name"], "draft/lit-2026-12-17-fsi-phase-lag")
        self.assertIn("draft: false", res["normalized_markdown"])
        self.assertIn("math: true", res["normalized_markdown"])

    def test_smart_quotes_in_yaml_only_and_fenced_doc(self) -> None:
        fenced = (
            "```markdown\n"
            "---\n"
            "title: \u201c带有智能引号的工程笔记\u201d\n"
            "date: 2026-12-17\n"
            "---\n\n"
            "正文里保留中文“双引号”不改动。\n\n"
            + SAMPLE_BODY
            + "```\n"
        )
        res = apply_blog_draft.process_draft(fenced)
        self.assertEqual(res["title"], "带有智能引号的工程笔记")
        self.assertTrue(res["slug"].startswith("lit-20261217-"))
        self.assertIn('title: "带有智能引号的工程笔记"', res["normalized_markdown"])
        self.assertIn("正文里保留中文“双引号”不改动。", res["normalized_markdown"])

    def test_secret_detection_blocks_leaks(self) -> None:
        for secret in [
            "ghp_abcdefghijklmnopqrstuvwxyz123456",
            "private-user@gmail.com",
            r"C:\Users\Developer\secret",
            "CandleLedger_PrivateWatch",
        ]:
            md = f'---\ntitle: "Bad"\ndate: 2026-12-17\n---\n\n{SAMPLE_BODY}\n{secret}\n'
            with self.assertRaises(ValueError, msg=f"Failed to block {secret}"):
                apply_blog_draft.process_draft(md)

    def test_missing_frontmatter_raises(self) -> None:
        with self.assertRaises(ValueError):
            apply_blog_draft.process_draft("# No frontmatter\n\n" + SAMPLE_BODY)

    def test_vertical_tab_soft_breaks_normalized(self) -> None:
        raw = "---\u000btitle: \"软换行测试\"\u000bdate: 2026-12-17\u000bslug: soft-break\u000b---\u000b\u000b" + SAMPLE_BODY
        res = apply_blog_draft.process_draft(raw)
        self.assertEqual(res["slug"], "soft-break")
        self.assertIn('title: "软换行测试"', res["normalized_markdown"])

    def test_too_short_body_raises(self) -> None:
        with self.assertRaises(ValueError):
            apply_blog_draft.process_draft('---\ntitle: "Too Short"\ndate: 2026-12-17\n---\n\n太短了。\n')

    def test_cli_writes_file_and_github_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            raw_md = tmp_path / "draft.md"
            raw_md.write_text(SAMPLE_BODY, encoding="utf-8")
            gh_out = tmp_path / "gh_output.txt"
            pr_body = tmp_path / "pr_body.md"
            posts_dir = tmp_path / "posts"

            old_argv = sys.argv
            try:
                sys.argv = [
                    "apply_blog_draft.py",
                    "--raw-markdown-file",
                    str(raw_md),
                    "--date",
                    "2026-12-17",
                    "--slug",
                    "cli-smoke",
                    "--title",
                    "CLI 写入测试",
                    "--posts-dir",
                    str(posts_dir),
                    "--pr-body-file",
                    str(pr_body),
                    "--github-output",
                    str(gh_out),
                ]
                rc = apply_blog_draft.main()
            finally:
                sys.argv = old_argv

            self.assertEqual(rc, 0)
            self.assertTrue((posts_dir / "2026-12-17-cli-smoke.md").exists())
            self.assertIn("branch_name=draft/lit-2026-12-17-cli-smoke", gh_out.read_text(encoding="utf-8"))
            self.assertIn("CLI 写入测试", pr_body.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
