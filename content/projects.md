---
title: "项目"
url: "/projects/"
summary: "公开仓库与线上实验台索引：气动基准、量化回测与自动化流水线"
ShowToc: true
TocOpen: true
---

这里只收录当前公开在 GitHub 上的工程项目与在线实验台。与涉密项目或本地未脱敏算例相关的求解脚本、翼型气动计算代码均留在本地工作站运行，不上云。

## 气动与仿真基准

| 项目 | 说明 | 链接 |
| :--- | :--- | :--- |
| **rotor-propeller-benchmarks** | 收录 10 个悬停与轴流工况的旋翼/螺旋桨实验基准算例，含几何参数、拉力/扭矩真值表、NASA/NACA/AIAA 原始文献与自检脚本 | [GitHub](https://github.com/PuddingTower/rotor-propeller-benchmarks) |
| **Asashio** | 硕士阶段整理的通用 MATLAB 数值处理与气动后处理脚本 | [GitHub](https://github.com/PuddingTower/Asashio) |

## 量化回测与在线观测台

| 项目 | 说明 | 链接 |
| :--- | :--- | :--- |
| **trend-trading-backtest（烛台簿）** | 期货与 A 股双工作台（复盘与回测同核）、同花顺全 A 与 90 行业趋势观测台、多规则虚拟盘对照，工作日按小时自动刷新 | [在线访问](https://puddingtower.github.io/trend-trading-backtest/) · [GitHub](https://github.com/PuddingTower/trend-trading-backtest) |

## 云端自动审读与配额观测

| 项目 | 说明 | 链接 |
| :--- | :--- | :--- |
| **bili-nightwatch** | 面向云端多模态代理的 B 站视频检索、逐帧核验与夜间自动汇总流水线 | [GitHub](https://github.com/PuddingTower/bili-nightwatch) |
| **douyin-nightwatch** | 短视频定时巡检与结构化摘录脚本 | [GitHub](https://github.com/PuddingTower/douyin-nightwatch) |
| **magpie-cockpit-antigravity** | 只读插件，用于追踪多账号 5 小时/周配额、重置倒计时与 7 日用量曲线 | [GitHub](https://github.com/PuddingTower/magpie-cockpit-antigravity) |
| **magpie-alibaba-token-plan-team-enterprise** | 阿里云百炼团队/企业版只读配额查询与接口集成插件 | [GitHub](https://github.com/PuddingTower/magpie-alibaba-token-plan-team-enterprise) |

## 桌面与系统效率工具

| 项目 | 说明 | 链接 |
| :--- | :--- | :--- |
| **md2docx-pro** | Markdown 转 Word (`.docx`) PyQt6 桌面排版工具，支持智能列宽、三线表与原生 OMML 公式 | [GitHub](https://github.com/PuddingTower/md2docx-pro) |
| **VenvPyCompiler** | 自动扫描依赖、构建隔离虚拟环境并打包独立可执行文件的 Python 打包器 | [GitHub](https://github.com/PuddingTower/VenvPyCompiler) |
| **CS2StopReflex** | 解析 CS2 `A`/`D` 急停按键时序并给出磁轴触发键程微调建议 | [GitHub](https://github.com/PuddingTower/CS2StopReflex) |
| **adrenalin-log-analyzer** | 解析 AMD Adrenalin CSV 性能日志，输出 GPU/CPU/FPS 时序与相关性热力图 | [GitHub](https://github.com/PuddingTower/adrenalin-log-analyzer) |
