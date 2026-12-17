---
title: "把每日文献深读接进个人博客：Google Docs → PR 门禁的零密钥架构"
date: 2026-12-17
slug: "engineering-notes-pipeline"
summary: "用 Google Docs、Apps Script 与 GitHub repository_dispatch 把云端每日文献精读和个人静态博客串起来。新文章默认停在 Pull Request 预览页，人工核过再合并。"
tags: ["自动化流水线", "Hugo", "Cloudflare Pages", "GitHub Actions"]
categories: ["工程记录"]
math: true
ShowToc: true
---

让云端大模型每天 07:30 帮我翻找近 7 到 14 天的新论文、拆出 150 DPI 图表再发一封长 HTML 邮件，这事跑通以后只解决了一半问题。邮件收件箱适合当天扫一眼，不适合按主题归档、站内检索，也不适合随时丢一条链接出去讨论。

顺手把每日精读也接到个人静态博客上，思路其实很简单，但有三个前提必须守住。第一，大模型沙盒里不放任何 GitHub Token，也不能直接向主分支 `git push`。第二，翼型与气动数值求解留在本地跑，云端只碰公开论文与博客草稿。第三，自动产出的文章不能直接上线污染主站，必须先卡在一个可预览、可随时关掉的 Pull Request 上。

## 数据流与安全边界

整个链路分四段跑，每一段只握有自己必需的最小权限：

1. **云端精读层（07:30 CST 定时触发）**：任务在隔离沙盒里抓取 arXiv/Crossref 近两周更新，做全文核验和图注对齐。输出分两份，一份写进 `CandleLedger_MailOutbox_*` 触发全 HTML 早报邮件，另一份按工程笔记口吻写成带 YAML Frontmatter 的 Markdown，存入私有 Google Doc `BlogDraft_<YYYY-MM-DD>`。
2. **中转摆渡层（Google Apps Script，每 5 分钟轮询）**：`BlogDraftPublisher.gs` 只扫描最近 24 小时内的 `BlogDraft_*` 文档。先过一遍正则密钥扫描（拦截 `ghp_`、`github_pat_`、`AIza`、私人邮箱或本地用户目录路径），再算一次正文 SHA-256 去重，用 gzip + base64 打包后调用 GitHub `repository_dispatch`。PAT 只存在 Google Drive 私有凭证文件读入的 `ScriptProperties` 里，仓库内零硬编码。
3. **构建与 PR 门禁层（GitHub Actions）**：`harvest-draft-pr.yml` 收到事件后运行 `scripts/apply_blog_draft.py` 解包校验，紧接着执行一次 `hugo --gc --minify`。只有确定 Frontmatter 合法且静态站能零报错编译出来，Workflow 才把文章提交到 `draft/lit-<date>-<slug>` 分支并自动开 PR。
4. **预览与发布层（Cloudflare Pages）**：仓库绑定 Cloudflare Pages 后，每一个新建的 `draft/*` PR 都会自动获得一个独立的 `https://<hash>.<project>.pages.dev` 预览地址。我点开预览确认公式、表格与口吻没问题，点 Merge 即刻全站上线，觉得水就直接 Close PR。

## 公式与代码排版冒烟校验

博客基于 Hugo 与 PaperMod 主题，开启 Goldmark `passthrough` 扩展，避免行内公式里的下划线被 Markdown 误解析成斜体，渲染引擎使用 KaTeX。以今天顺手排查的分步松耦合（Staggered FSI）一步滞后相位角公式为例，行内 $\theta = 2\pi / N$ 与块级公式都会直接由浏览器端 KaTeX 完成排版：

$$
\varepsilon_{\zeta} \approx -\frac{2\pi}{N} \cot\varphi
$$

这里 $N$ 是每个振荡周期的 CFD 推进步数，$\varphi$ 是气动力相对位移的相位角。如果一个模板在 `hugo --gc --minify` 下把公式里的 `_` 吞成了 `<em>` 标签，在构建检查阶段就能一眼看出来。

## 后续维护约定

- 每篇精读草稿只保留可公开核验的论文结论、实验边界、作者省略掉的前提假设以及工程落地参数。
- 私人观察、未公开实盘标的、本地算例路径与 API 凭证在 Apps Script 和 GitHub Actions 两端同时做正则拦截，匹配即阻断提交。
- 页面布局保持单栏阅读宽度（`780px`）、纯静态检索索引 `index.json` 和亮/暗自适应切换，不做多余动效。
