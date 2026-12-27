---
title: "小样本高斯过程代理模型为什么会在高应力边界漏判：交叉保形预测与嵌套残差尺度校准拆解"  
date: 2026-12-27
slug: "cross-conformal-gp-locally-adaptive-intervals-surrogate-screenin"
summary: "拆解CWI交叉保形高斯过程代理论文：双折出嵌套残差辅助GP在三百样本以上压平高应力局部欠覆盖并将漏判率压至百分之一以下，同时指出百五样本区间暴涨与优化器非可交换外推两处工程边界。"  
tags: ["高斯过程回归", "保形预测", "代理模型", "不确定性量化", "结构设计筛选"]  
categories: ["文献拆解"]  
math: true  
ShowToc: true  
draft: false
---

## 1. 问题现场与常见误判条件

在气动外形、叶轮机械或电机多物理场仿真里，单次高保真有限元（FEA）或 CFD 求解往往耗时数十分钟到数小时，早期设计空间探索阶段手头通常只有 $M \in [150, 500]$ 个有效样本。高斯过程回归（GPR）因为能在小样本下同时吐出预测均值 $\hat{\mu}(\mathbf{x})$ 和预测标准差 $\hat{\sigma}(\mathbf{x})$，几乎成了工程代理建模与可行域初筛的默认底座。很多工程流水线直接按正态分布分位数拼出原生可信区间 $[\hat{\mu}(\mathbf{x}^\ast) \pm \Phi^{-1}(1 - \alpha/2)\hat{\sigma}(\mathbf{x}^\ast)]$，用来判断某个候选方案有没有撞上结构应力或气动失速红线。

我这次精读荷兰国家数学与计算机科学研究所（CWI）Dimitrios Loukrezis 刚放出的预印本（arXiv:2612.41079v1），核心收获是它把工程现场最容易踩的三个不确定性误判条件用严格推导和对照实验彻底摊开了：

1. **只拿 GP 预测均值卡设计红线会漏放大量危险方案**：在论文测试的 Galileo Ferraris 纯电牵引电机（Motor A，8 个几何与电磁设计参数，转子 von Mises 等效应力限值 $\text{VM} \le 455\text{ MPa}$，真实不合格率 15.2%）上，直接按 $\hat{\mu}(\mathbf{x}^\ast) \le 455\text{ MPa}$ 放行，虽然测试集 $R^2$ 已经达到 $0.912$ 至 $0.951$，却依然把 15.5% 到 19.9% 的真实超限危险转子误判为合格放行。  
2. **固定超参下的 $\hat{\sigma}(\mathbf{x})$ 只认采样疏密、不认局部模型失配**：GP 原生预测方差在超参给定后，空间起伏完全由训练输入点之间的核距离决定，跟真实物理场在局部好不好拟合无关。一旦物理响应在高应力集中区或流动分离边界出现强非线性梯度，全局平稳 Matérn 核在局部失配，原生可信区间就会在最靠近失效红线的危险区发生严重欠覆盖。  
3. **全量数据先调超参再算交叉验证残差会造成隐蔽的数据泄漏**：为了在小样本下不做分裂保形（Split CP）那种牺牲三分之一训练数据的切割，不少代码先在全量训练集 $\mathcal{D} _ {\text{train}}$ 上跑一次极大似然估计锁死超参，再套留一法闭式公式算残差做保形校准。论文实证表明，被留出的样本输出通过超参反向泄漏进了折外模型，导致 $M = 150$ 小样本下的留一残差系统性偏小，预测区间大面积跌破名义覆盖率 $1 - \alpha$。

## 2. 原文核心机制与关键公式拆解

为了在不浪费小样本数据的前提下拿回有限样本无分布覆盖保证，同时让区间宽度真正跟随局部拟合误差伸缩，作者把 $K$ 折交叉保形预测（CV+，全文取 $K = 10$；当 $K = M$ 时退化为留一法 J+）与嵌套残差辅助尺度 GP 结合成了一套统一算法。

设训练集 $\mathcal{D} _ {\text{train}}$ 含有 $M$ 个样本 $(\mathbf{x}^{(m)}, y^{(m)})$，输入 $\mathbf{x} \in \mathbb{R}^d$，标量输出 $y \in \mathbb{R}$，均匀划分为 $K$ 个不相交折 $\mathcal{D} _ 1, \dots, \mathcal{D} _ K$。基模型采用带常数趋势 $\beta$、各向异性平稳核 $c _ {\boldsymbol{\ell}}(\mathbf{x}, \mathbf{x}^\prime)$、过程方差 $\tau^2$ 以及块金正则项（噪信方差比）$g \ge 0$ 的高斯过程，观测协方差矩阵记为 $\tau^2 \mathbf{R}$，其中 $\mathbf{R} = \mathbf{C} + g\mathbf{I} _ M$。给定超参 $\boldsymbol{\theta} = (\boldsymbol{\ell}, g)$，新输入点 $\mathbf{x}$ 的后验预测均值与预测方差为：

$$\hat{\mu}(\mathbf{x}) = \hat{\beta} + \mathbf{c}(\mathbf{x})^\top \mathbf{R}^{-1}(\mathbf{y} - \hat{\beta}\mathbf{1}), \quad \hat{\sigma}^2(\mathbf{x}) = \hat{\tau}^2 \left[ 1 + g - \mathbf{c}(\mathbf{x})^\top \mathbf{R}^{-1}\mathbf{c}(\mathbf{x}) + \frac{(1 - \mathbf{1}^\top \mathbf{R}^{-1}\mathbf{c}(\mathbf{x}))^2}{\mathbf{1}^\top \mathbf{R}^{-1}\mathbf{1}} \right]$$

对于落在第 $k(m)$ 折内的校准样本 $m$，仅使用折外数据集 $\mathcal{D} _ {-k} = \mathcal{D} _ {\text{train}} \setminus \mathcal{D} _ k$ 构建折外均值模型 $\hat{\mu} _ {-k}$ 与严格为正的局部尺度函数 $u _ {-k}(\mathbf{x})$，计算归一化非一致性得分：

$$s _ m = \frac{\lvert y^{(m)} - \hat{\mu} _ {-k(m)}(\mathbf{x}^{(m)}) \rvert}{u _ {-k(m)}(\mathbf{x}^{(m)})}, \quad m = 1, \dots, M$$

随后在测试点 $\mathbf{x}^\ast$ 处汇总全部 $M$ 个样本对应的折外上下界候选值，构造显著性水平 $\alpha \in (0, 1)$ 下的 CV+ 预测区间：

$$\hat{C} _ {1-\alpha}(\mathbf{x}^\ast) = \left[ \hat{q}^- _ \alpha \left( \lbrace \hat{\mu} _ {-k(m)}(\mathbf{x}^\ast) - s _ m u _ {-k(m)}(\mathbf{x}^\ast) \rbrace _ {m=1}^M \right), \quad \hat{q}^+ _ {1-\alpha} \left( \lbrace \hat{\mu} _ {-k(m)}(\mathbf{x}^\ast) + s _ m u _ {-k(m)}(\mathbf{x}^\ast) \rbrace _ {m=1}^M \right) \right]$$

式中 $\hat{q}^- _ \alpha$ 与 $\hat{q}^+ _ {1-\alpha}$ 分别取集合中第 $\lfloor \alpha(M+1) \rfloor$ 小和第 $\lceil (1-\alpha)(M+1) \rceil$ 小的标量。只要 $\hat{\mu} _ {-k}$ 与 $u _ {-k}$（连同各自超参）完全不接触第 $k$ 折数据，在数据可交换前提下即可保证有限样本边际覆盖率下界：

$$\mathbb{P}\left( y^\ast \in \hat{C} _ {1-\alpha}(\mathbf{x}^\ast) \right) \ge 1 - 2\alpha - \sqrt{2/M}$$

围绕局部尺度函数 $u _ {-k}$ 的构造与计算代价，原文做出了三项实质推进：

第一，**基于双折出嵌套残差的辅助尺度 GP（$\hat{\eta} _ {-k}$）**。如果直接用 $\hat{\mu} _ {-k}$ 在 $\mathcal{D} _ {-k}$ 上的折内拟合残差训练误差模型，残差会被严重低估。作者对 $\mathcal{D} _ {-k}$ 内属于第 $l$ 折（$l \ne k$）的每个点 $j$，用同时剔除第 $k, l$ 两折的模型 $\hat{\mu} _ {-(k,l)}$ 提取真实样本外嵌套残差 $r^{\text{CV},-k} _ j = y^{(j)} - \hat{\mu} _ {-(k,l)}(\mathbf{x}^{(j)})$。接着在 $\mathcal{D} _ {-k}$ 内部做三步稳定化：先以绝对嵌套残差中位数的 $10^{-3}$ 倍做下限托底，取自然对数后再按经验 5% 与 99% 分位数 $(z^{(-k)} _ {\text{lo}}, z^{(-k)} _ {\text{hi}})$ 做双端温莎截断，拿截断后的目标训练辅助 GP $\hat{\gamma} _ {-k}(\mathbf{x})$（块金搜索域放宽到 $g \in [0.1, 100]$），最后输出同样被双端截断保护的局部尺度 $\hat{\eta} _ {-k}(\mathbf{x}) = \exp(\hat{\gamma} _ {-k}(\mathbf{x}))$。

第二，**固定超参下的 $O(M^3)$ 双折出闭式速算**。定义 $\mathbf{Q} = \mathbf{R}^{-1} - (\mathbf{R}^{-1}\mathbf{1}\mathbf{1}^\top\mathbf{R}^{-1})/(\mathbf{1}^\top\mathbf{R}^{-1}\mathbf{1})$ 与 $\tilde{\mathbf{a}} = \mathbf{Q}\mathbf{y}$，任意指标集 $I$ 被留出时的交叉验证残差满足闭式解 $\mathbf{r}^{\text{CV}} _ I = \mathbf{Q} _ {II}^{-1}\tilde{\mathbf{a}} _ I$。作者将该恒等式推广到双折并集 $I = I _ k \cup I _ l$ 与辅助 GP 折外均值，无需显式训练 $O(K^2)$ 个双折出子模型，把固定超参下 CV+/$\hat{\eta}$ 和 J+/$\hat{\eta}$ 的总复杂度从 $O(K^2 M^3)$ 与 $O(M^5)$ 直接压回与单次 GP 同阶的 $O(M^3)$。

第三，**命题 1 证明独立超参下 J+/$\hat{\sigma}$ 与精确 Full CP 完全等价**。当超参在独立先验集上固定且 $g \gt 0$ 时，全量 GP 均值 $\hat{\mu}(\mathbf{x}^\ast)$ 恒落在全部 $M$ 个学生化留一区间 $[\hat{\mu} _ {-m}(\mathbf{x}^\ast) \pm s _ m \hat{\sigma} _ {-m}(\mathbf{x}^\ast)]$ 的公共交集内，使得 J+/$\hat{\sigma}$ 与求解 $M$ 个二次不等式根的 Full CP/$\hat{\sigma}$ 预测集精确重合。在 $1.35 \times 10^6$ 对实测区间比对中，两者端点相对偏差不超过 $1.4 \times 10^{-13}$，理论覆盖保证从 $1 - 2\alpha$ 直接升至 $1 - \alpha$。

## 3. 我核出来的假设漏洞、边界盲区与附表硬伤

我把论文正文、附录 A 至 C 以及渲染出的图表逐页核对了一遍。在 Galileo Ferraris 三款电机（Motor A/B/C，测试集 $N _ {\text{test}} = 1000$，50 次随机重复）上，经验规律很统一：只要用保住保证的独立超参（Independent，切走 $\lfloor M/3 \rfloor$ 数据调参）或逐折重拟超参（Refitted，$K = 10$ 折内各自跑 5 起点 L-BFGS-B），所有交叉保形变体的全局平均覆盖率都稳稳达到或略高于 $1 - \alpha$；当 $M \ge 300$ 时，Refitted CV+/$\hat{\eta}$ 不仅取得全场最低的温克勒区间评分（Motor A 在 $M = 500, \alpha = 0.1$ 时中位数约 $56\text{ MPa}$），还把 Motor A 在高应力第 5 五分位 $Q _ 5$ 的局部覆盖率大幅抬平，使其在 $\alpha = 0.05$ 下的筛选误放行率压到 0.23%（$M = 300$）和 0.34%（$M = 500$），远低于 GP 原生可信区间的 1.09% 和 0.85%。而在误差远离 455 MPa 限值的 Motor B 上，$M = 500, \alpha = 0.05$ 的 Refitted CV+/$\hat{\eta}$ 把需补跑 FEA 的待定比例从 CV+/$\hat{\sigma}$ 的 16.0% 砍到 8.4%。

但如果要把这套方法搬进我们自己的气动或结构优化工程代码，有 5 处硬伤和盲区必须提前设防：

1. **优化迭代采样直接打破可交换性假设**：论文的全部覆盖率定理只对与校准集可交换的测试点成立，实验也是在静态大表里均匀随机抽样完成的。但实际工程代理优化里，新候选点是由采集函数顺着极值边界挑出来的，分布持续偏移甚至越出初始采样盒。原文第 6 节承认了这一局限，但全文没有做任何一场主动学习或优化迭代下的覆盖率衰减测试，外推失效判据原文未给。  
2. **$M = 150$ 小样本加低显著性水平下的区间宽度失控**：核对图 2 与附录图 B.2 可以看到，在 $M = 150, \alpha = 0.01$ 时，辅助 GP 尺度 $\hat{\eta}$ 非但没有收益，反而在 Independent 模式下把 Motor A 温克勒评分上须拉高到约 $520\text{ MPa}$、Motor B 冲破 $1300\text{ MPa}$，导致 Motor A 待定补算率飙升到 70.8%（Refitted 下也高达 63.2%）。根源在于样本太少时，辅助 GP 只要对某一个校准点的误差尺度低估，就会造出一个极端非一致性得分并把所有测试点的区间同步撑宽。  
3. **理论下界与单边工程约束之间的效率损耗**：主力推荐的 Refitted CV+/$\hat{\eta}$ 严格理论下界只有 $1 - 2\alpha - \sqrt{2/M}$（$M = 300, \alpha = 0.05$ 时理论保底仅 $0.818$），实测贴近 $0.95$ 依赖基模型稳定性，且在 Motor A 的 $Q _ 5$ 高应力区依然残留约 1% 至 3% 的轻微局部欠覆盖。同时，$\text{VM} \le 455\text{ MPa}$ 属于典型的单边上界准入，原文却全程使用双侧区间，白白浪费了一半的显著性预算并抬高了待定复核率。  
4. **平稳核与 99% 分位截断在物理间断处的抹平风险**：辅助 GP 沿用平稳各向异性 Matérn-5/2 核并对对数残差做 99% 上分位截断。遇到跨声速激波位置跳变、失速骤降或网格拓扑切换引发的窄带误差尖峰时，平稳核平滑加 99% 截断会压扁局部极端残差峰值。原文未测试非平稳或含间断的合成函数。  
5. **$O(M^3)$ 重复分解开销、硬件规格缺失与单输出限制**：表 4 显示 $M = 500$ 时单核跑完 Refitted CV+/$\hat{\sigma}$ 需 $51\text{ s}$、CV+/$\hat{\eta}$ 需 $119\text{ s}$（留一重拟 J+/$\hat{\eta}$ 外推高达 $7253\text{ s}$），但全文未给 CPU 型号与内存参数（原文未给）。当三维样本扩充到数千点时，$2K = 20$ 次多起点 MLE 的 $O(M^3)$ Cholesky 分解会成为瓶颈；且原文明确声明不处理多物理量联合输出，无法直接给出升阻比、力矩与结构应力的联合可行概率保证。

## 4. 放到工程里实际怎么用

结合论文实测边界与上述硬伤，如果要在高成本仿真代理初筛流水线里接入交叉保形校准，我整理的直接可执行参数与保守边界如下：

1. **按样本规模硬切算法档位**：当有效仿真样本 $M \lt 300$ 时，禁用辅助尺度 $\hat{\eta}$，直接采用 $K = 10$ 折 **Refitted CV+/$\hat{\sigma}$**（$M = 150$ 单核仅需 $3.5\text{ s}$）；当 $300 \le M \le 1000$ 时，切换为 **Refitted CV+/$\hat{\eta}$**（$K = 10$），输入按范围归一化至 $[0, 1]^d$，核函数选各向异性 Matérn-5/2，长度尺度边界设 $\ell _ j \in [0.05, 20]$，基 GP 块金设 $g \in [10^{-6}, 10]$，辅助 GP 块金设 $g \in [0.1, 100]$，统一用 5 个固定数据无关起点跑 L-BFGS-B。即便仿真器完全确定，也必须强制 $g \gt 0$。  
2. **严防折外信息泄漏**：代码审计时必须确认超参优化、嵌套残差 $10^{-3} \times \text{median}$ 托底地板值以及 [5%, 99%] 温莎截断阈值全部写在折外集 $\mathcal{D} _ {-k}$ 循环内部，严禁先在全量数据上算分位数或调超参。  
3. **上线前必查高风险分位箱覆盖率**：离线交叉验证不仅要看全局覆盖率是否不低于 $1 - \alpha$，还必须把验证集按输出大小切成 5 个分位箱（$Q _ 1$ 至 $Q _ 5$）或单独拎出设计红线 $\pm 10$% 邻域样本；只要红线所在分位箱的局部覆盖率低于名义值超过 3% 至 5%，说明局部失配未被吸收，必须在该区域补点加密而不能直接上线筛选。  
4. **明确补算预算与 $\alpha$ 配额**：一般设计空间粗筛设 $\alpha = 0.05$，按 15% 到 26% 的候选点进入待定池准备高保真仿真复核预算；涉及结构破坏或失速边界的严苛卡口设 $\alpha = 0.01$，须预留 30% 到 40%（小样本下超过 60%）的高保真补算配额。  
5. **加装优化外推熔断判据**：在贝叶斯优化或进化寻优循环中，对每个新候选点 $\mathbf{x}^\ast$ 同步检查三项指标：是否越出训练超盒 $[0, 1]^d$、到最近训练样本的归一化距离是否超过训练集留一最近邻距离的 95% 分位、以及 $\hat{\sigma}(\mathbf{x}^\ast)$ 是否退化逼近过程标准差 $\hat{\tau}$。任一条件触发即判定可交换性失效，直接将该点打入待定队列强制调用真实求解器复核。

下一步我计划在 300 至 500 样本规模的单边约束基准函数上做两项小范围对比核查：一是把式 (4) 的双侧区间改成单侧 $1 - \alpha$ 保形上界后，实测待定复核率能否在误放行率不恶化的前提下再降 $5$ 到 $8$ 个百分点；二是定量摸底按 EI 采集函数连续主动加点 50 步后，未加权 Refitted CV+/$\hat{\eta}$ 在前沿邻域的实际覆盖率漂移幅度。

## 5. 论文信息

- **英文原题**：Cross-conformal Gaussian process regression with locally adaptive prediction intervals for reliable data-driven electric motor design  
- **作者与单位**：Dimitrios Loukrezis（Centrum Wiskunde & Informatica, Scientific Computing, Amsterdam, The Netherlands）  
- **预印本编号与日期**：arXiv:2612.41079v1（提交日期：2026-12-24，分类：stat.ML / cs.CE / cs.LG）  
- **公开链接**：https://arxiv.org/abs/2612.41079v1  
- **基准数据集链接**：Galileo Ferraris Contest Multiphysics Datasets（Zenodo，https://doi.org/10.5281/zenodo.17648857；论文算法代码仓库原文未给）
