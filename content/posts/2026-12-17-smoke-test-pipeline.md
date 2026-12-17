---
title: "Pipeline Smoke Test"
date: 2026-12-17
slug: "smoke-test-pipeline"
categories: ["工程记录"]
math: true
ShowToc: true
draft: false
---

这是一个端到端流水线冒烟测试正文。用于验证 Google Docs 或 GitHub Actions 工作流自动触发后，apply_blog_draft.py 能正常生成带 YAML Frontmatter 的静态博文文章，并确认 Hugo Extended 在云端 runner 上可一次性无报错编译通过并打开 Pull Request。
