#!/usr/bin/env python3
"""Validate and materialize a LitLab blog draft into content/posts/<date>-<slug>.md."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    ("github_pat_classic", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("github_pat_fine_grained", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("github_oauth", re.compile(r"gho_[A-Za-z0-9]{20,}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z\-_]{30,}")),
    ("sk_token", re.compile(r"sk-(?:sp-)?[A-Za-z0-9\-_]{24,}")),
    ("private_watch_doc", re.compile(r"CandleLedger_PrivateWatch|private_watch_positions", re.IGNORECASE)),
    ("personal_email", re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|qq|163|126|foxmail)\.com", re.IGNORECASE)),
    ("windows_profile_path", re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+", re.IGNORECASE)),
]

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FRONTMATTER_RE = re.compile(r"^---\s*\n([\s\S]*?)\n---\s*(?:\n([\s\S]*))?$")


def scan_secrets(text: str) -> None:
    """Raise ValueError if any sensitive token, email, or private path is detected."""
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise ValueError(f"Blocked draft containing forbidden pattern ({label}).")


def unwrap_outer_markdown_fence(text: str) -> str:
    """Strip a single outer markdown/yaml code fence if the entire document was wrapped."""
    cleaned = re.sub(r"[\r\u000b\u000c\u0085\u2028\u2029]", "\n", text.replace("\r\n", "\n")).lstrip("\ufeff").strip()
    match = re.match(r"^```(?:markdown|md|yaml)?[ \t]*\n([\s\S]*?)\n?```\s*$", cleaned, re.IGNORECASE)
    if match:
        inner = match.group(1).strip()
        if inner.startswith("---"):
            return inner
    return cleaned


def normalize_yaml_smart_quotes(yaml_block: str) -> str:
    """Normalize Google Docs smart quotes only inside YAML frontmatter."""
    replacements = {
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u00a0": " ",
    }
    out = yaml_block
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out


def strip_wrapping_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1].strip()
    return val


def sanitize_slug(candidate: str, post_date: str, seed_text: str) -> str:
    """Return a safe lowercase ASCII kebab-case slug."""
    raw = strip_wrapping_quotes(candidate or "").lower()
    raw = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    if len(raw) >= 4:
        return raw[:64].rstrip("-")
    digest = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8]
    return f"lit-{post_date.replace('-', '')}-{digest}"


def parse_frontmatter_kv(yaml_block: str) -> dict[str, str]:
    """Extract top-level scalar key-value pairs from YAML frontmatter without external deps."""
    kv: dict[str, str] = {}
    for line in yaml_block.splitlines():
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t", "-")):
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        kv[key.strip()] = val.strip()
    return kv


def update_yaml_lines(yaml_block: str, post_date: str, slug: str) -> str:
    """Ensure required PaperMod fields are present and draft is false for PR preview."""
    lines = yaml_block.splitlines()
    seen_keys: set[str] = set()
    new_lines: list[str] = []

    for line in lines:
        if line.strip() and not line.startswith((" ", "\t", "-")) and ":" in line:
            key = line.split(":", 1)[0].strip()
            seen_keys.add(key)
            if key == "draft":
                new_lines.append("draft: false")
                continue
            if key == "slug":
                new_lines.append(f'slug: "{slug}"')
                continue
            if key == "date":
                new_lines.append(f"date: {post_date}")
                continue
        new_lines.append(line)

    if "date" not in seen_keys:
        new_lines.append(f"date: {post_date}")
    if "slug" not in seen_keys:
        new_lines.append(f'slug: "{slug}"')
    if "draft" not in seen_keys:
        new_lines.append("draft: false")
    if "math" not in seen_keys:
        new_lines.append("math: true")
    if "ShowToc" not in seen_keys:
        new_lines.append("ShowToc: true")

    return "\n".join(new_lines)


def process_draft(
    markdown_text: str,
    payload_date: str | None = None,
    payload_slug: str | None = None,
    doc_title: str | None = None,
    doc_id: str | None = None,
) -> dict[str, str]:
    """Validate, normalize, and extract metadata + normalized Markdown."""
    scan_secrets(markdown_text)
    if doc_title:
        scan_secrets(doc_title)

    text = unwrap_outer_markdown_fence(markdown_text)
    fm_match = FRONTMATTER_RE.match(text)
    if not fm_match:
        raise ValueError("Markdown draft is missing YAML frontmatter delimited by '---'.")

    raw_yaml = normalize_yaml_smart_quotes(fm_match.group(1))
    body = (fm_match.group(2) or "").strip()

    if len(re.sub(r"\s+", "", body)) < 120:
        raise ValueError("Markdown draft body is too short (< 120 non-whitespace chars).")

    kv = parse_frontmatter_kv(raw_yaml)
    title = strip_wrapping_quotes(kv.get("title", ""))
    if not title:
        raise ValueError("YAML frontmatter must define a non-empty 'title'.")

    post_date = strip_wrapping_quotes(kv.get("date", "")) or (payload_date or "").strip()
    if len(post_date) >= 10 and DATE_RE.match(post_date[:10]):
        post_date = post_date[:10]
    if not DATE_RE.match(post_date):
        raise ValueError(f"Invalid or missing YYYY-MM-DD 'date': {post_date!r}")

    raw_slug = strip_wrapping_quotes(kv.get("slug", "")) or (payload_slug or "") or (doc_title or "")
    slug = sanitize_slug(raw_slug, post_date, f"{title}\n{body[:200]}")

    normalized_yaml = update_yaml_lines(raw_yaml, post_date, slug)
    normalized_markdown = f"---\n{normalized_yaml}\n---\n\n{body}\n"

    summary = strip_wrapping_quotes(kv.get("summary", ""))
    branch_name = f"draft/lit-{post_date}-{slug}"
    pr_title = f"draft({post_date}): {title}"

    pr_lines = [
        f"## 每日文献 / 工程笔记草稿提审 (`{post_date}`)",
        "",
        f"- **标题**：{title}",
        f"- **目标文件**：`content/posts/{post_date}-{slug}.md`",
    ]
    if doc_title:
        pr_lines.append(f"- **来源文档**：`{doc_title}`" + (f" (`{doc_id}`)" if doc_id else ""))
    if summary:
        pr_lines.append(f"- **摘要**：{summary}")
    pr_lines.extend([
        "",
        "### 人工核验清单（合并即发布，关闭即丢弃）",
        "- [ ] 语气符合第一人称硬核工程笔记风（无 AI 套话、无模板升华）",
        "- [ ] KaTeX 公式、表格与实验/参数边界核对无误",
        "- [ ] 无涉密算例路径、私人邮箱或凭证信息",
        "- [ ] 在 Cloudflare Pages Preview 链接确认桌面端与暗色模式排版正常",
        "",
    ])

    return {
        "post_date": post_date,
        "slug": slug,
        "title": title,
        "summary": summary,
        "branch_name": branch_name,
        "pr_title": pr_title,
        "pr_body": "\n".join(pr_lines),
        "normalized_markdown": normalized_markdown,
    }


def decode_gz_b64_payload(payload_gz_b64: str) -> dict:
    raw_bytes = base64.b64decode(payload_gz_b64.strip())
    json_bytes = gzip.decompress(raw_bytes)
    data = json.loads(json_bytes.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Decoded draft payload must be a JSON object.")
    return data


def write_github_outputs(output_path: Path, values: dict[str, str]) -> None:
    lines: list[str] = []
    for k, v in values.items():
        if "\n" in v:
            delimiter = f"EOF_{hashlib.sha256(k.encode()).hexdigest()[:10]}"
            lines.append(f"{k}<<{delimiter}\n{v}\n{delimiter}\n")
        else:
            lines.append(f"{k}={v}\n")
    with output_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.writelines(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload-gz-b64", default="", help="Gzip+base64 encoded JSON draft payload")
    parser.add_argument("--raw-markdown-file", default="", help="Raw markdown file path (fallback for workflow_dispatch)")
    parser.add_argument("--date", default="", help="Fallback YYYY-MM-DD date")
    parser.add_argument("--slug", default="", help="Fallback ASCII slug")
    parser.add_argument("--title", default="", help="Optional fallback title when wrapping raw markdown")
    parser.add_argument("--posts-dir", default="content/posts", help="Target Hugo posts directory")
    parser.add_argument("--pr-body-file", default="", help="Optional file path to write PR body markdown")
    parser.add_argument("--github-output", default="", help="Optional GITHUB_OUTPUT path")
    args = parser.parse_args()

    payload_b64 = args.payload_gz_b64.strip() or os.environ.get("DRAFT_GZ_B64", "").strip()
    payload_date = args.date.strip() or None
    payload_slug = args.slug.strip() or None
    doc_title = None
    doc_id = None

    if payload_b64:
        data = decode_gz_b64_payload(payload_b64)
        markdown_text = str(data.get("markdown") or "")
        payload_date = str(data.get("date") or payload_date or "").strip() or None
        payload_slug = str(data.get("slug") or payload_slug or "").strip() or None
        doc_title = str(data.get("doc_title") or "").strip() or None
        doc_id = str(data.get("doc_id") or "").strip() or None
    elif args.raw_markdown_file:
        markdown_text = Path(args.raw_markdown_file).read_text(encoding="utf-8")
        if args.title and not unwrap_outer_markdown_fence(markdown_text).startswith("---"):
            safe_date = payload_date or "2026-12-17"
            safe_slug = sanitize_slug(payload_slug or args.title, safe_date, markdown_text)
            markdown_text = (
                f'---\ntitle: "{args.title}"\ndate: {safe_date}\nslug: "{safe_slug}"\n'
                f'categories: ["工程记录"]\nmath: true\nShowToc: true\n---\n\n{markdown_text}'
            )
    else:
        raise ValueError("Provide either --payload-gz-b64 / DRAFT_GZ_B64 or --raw-markdown-file.")

    result = process_draft(
        markdown_text=markdown_text,
        payload_date=payload_date,
        payload_slug=payload_slug,
        doc_title=doc_title,
        doc_id=doc_id,
    )

    posts_dir = Path(args.posts_dir)
    posts_dir.mkdir(parents=True, exist_ok=True)
    post_path = posts_dir / f"{result['post_date']}-{result['slug']}.md"
    post_path.write_text(result["normalized_markdown"], encoding="utf-8", newline="\n")

    if args.pr_body_file:
        Path(args.pr_body_file).write_text(result["pr_body"], encoding="utf-8", newline="\n")

    rel_post_path = post_path.as_posix()
    outputs = {
        "post_path": rel_post_path,
        "post_date": result["post_date"],
        "slug": result["slug"],
        "title": result["title"],
        "branch_name": result["branch_name"],
        "pr_title": result["pr_title"],
    }
    if args.github_output:
        write_github_outputs(Path(args.github_output), outputs)

    print(json.dumps({k: v for k, v in outputs.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[apply_blog_draft] ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
