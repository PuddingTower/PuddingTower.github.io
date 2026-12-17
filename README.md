# Asashio's Engineering Notes (`PuddingTower.github.io`)

基于 **Hugo + PaperMod** 构建的个人工程与每日文献拆解博客，托管于 **Cloudflare Pages** 与 **GitHub Pages**，并通过 Google Docs + Apps Script + GitHub Actions Pull Request 门禁串接每日精读工作流。

## 数据流与半自动 PR 门禁

1. **云端精读产出草稿**：Gemini Task 每天 `07:30 CST` 运行，在发送全 HTML 邮件早报的同时，生成第一人称硬核工程笔记 Markdown 写入私有 Google Doc `BlogDraft_<YYYY-MM-DD>`。
2. **Apps Script 中转（`apps_script/BlogDraftPublisher.gs`）**：每 5 分钟扫描最近 24 小时的 `BlogDraft_*` 文档，完成密钥拦截、YAML 智能引号清洗与 SHA-256 去重后，通过 `repository_dispatch` (`blog-draft-incoming`) 推送 gzip+base64 载荷到本仓库。
3. **Actions 验证并开 PR（`.github/workflows/harvest-draft-pr.yml`）**：调用 `scripts/apply_blog_draft.py` 校验字段并写入 `content/posts/<date>-<slug>.md`，运行 `hugo --gc --minify` 确认零构建报错后推送 `draft/lit-<date>-<slug>` 分支并打开 PR。
4. **人工审核后上线**：Cloudflare Pages 自动为每个 PR 生成独立预览链接；合并 PR 即自动发布，关闭 PR 即丢弃草稿。

## Cloudflare Pages 绑定参数

在 Cloudflare Dashboard → **Workers & Pages → Create → Pages → Connect to Git** 选择 `PuddingTower/PuddingTower.github.io` 后按下列参数配置即可：

| 配置项 | 填写值 |
| :--- | :--- |
| Production branch | `main` |
| Framework preset | `None`（由脚本自动保证 Hugo Extended `>= 0.158.0`） |
| Build command | `bash scripts/cf_build.sh` |
| Build output directory | `public` |
| Environment variable (可选) | `HUGO_VERSION` = `0.172.3` |

`scripts/cf_build.sh` 会自动读取 Cloudflare 注入的 `CF_PAGES_URL`，保证主站域名和每一次 PR Preview URL 下的 CSS、KaTeX 公式和 `/search/` 索引都能正常加载。

## 本地验证

```bash
python -m unittest -v scripts/test_apply_blog_draft.py
hugo server -D
```
