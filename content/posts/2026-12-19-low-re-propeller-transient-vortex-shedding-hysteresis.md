---
title: "低雷诺数螺旋桨变转速推力反号迟滞与尾迹涡脱落双向偏移实验拆解"
date: 2026-12-19
slug: "low-re-propeller-transient-vortex-shedding-hysteresis"
summary: "拆解低雷诺数双叶螺旋桨变转速锁相粒子追踪实验：弦长雷诺数五万至八万区间内无量纲加速度仅千分之五，加速推力却比稳态暴跌17%且与动态入流预测符号相反；同时核出单截面盲区、近壁反光掩膜与风速螺距混杂三处实验边界。"
tags: ["螺旋桨气动", "低雷诺数边界层", "非定常涡脱落", "动态入流失效", "PTV流场诊断"]
categories: ["文献拆解"]
math: true
ShowToc: true
draft: false
---

## 1. 问题现场与常见误判条件

做小型多旋翼或轻型无人机推进系统建模时，处理电机快速变转速的瞬态推力通常有两种习惯做法。第一种做法是先估算桨叶截面的无量纲切向加速度 $\lvert c\langle a \rangle_{\mathrm{blade}} / \langle u \rangle_{\mathrm{blade}}^2 \rvert$，只要算出来只有 $10^{-3}$ 量级，远低于常规非定常翼型附加质量生效阈值，就直接按瞬时转速和进距比去查稳态推力系数曲线。第二种做法是引入直升机气动里经典的 Pitt-Peters 一阶动态入流模型（Dynamic Rotor Inflow）：假设轴向诱导下洗速度滞后于转速跳变，电机突加转速时下洗还没建立起来，桨叶局部有效迎角短暂偏高，模型便给出"加速瞬间推力高于稳态、减速瞬间推力低于稳态"的预测，不少飞控前馈分配器还会据此在急加速初段微幅削减油门指令以抑制超调。

我今天精读核验的这篇由冯·卡门流体力学研究所（VKI）与代尔夫特理工大学（TU Delft）联合发布的风洞实验论文（`arXiv:2612.28617v1`），直接用实测数据推翻了上述两种工程预设。在 $60\%$ 半径弦长雷诺数 $\mathrm{Re}_c = 5.01 \times 10^4 \sim 8.18 \times 10^4$、轴向来流 $U_\infty = 9 \sim 11\,\mathrm{m/s}$ 的工况下，双叶螺旋桨在 $3000\,\mathrm{RPM}$ 与 $5000\,\mathrm{RPM}$ 之间做常规开环阶跃（$10\% \sim 90\%$ 爬升时间约 $0.10\,\mathrm{s}$，无量纲切向加速度不超过 $0.005$），整桨瞬态推力系数 $\langle C_T \rangle$ 走出了一个幅度极大的逆时针迟滞环：

- 在附加桨距偏置 $\Theta = 5^\circ$（$U_\infty = 9\,\mathrm{m/s}$，进距比 $J = 0.35 \sim 0.58$）下，加速经过 $3500\,\mathrm{RPM}$ 附近时，瞬态推力比同转速稳态值暴跌 $-17\%$；减速经过 $4200 \sim 4300\,\mathrm{RPM}$ 时，瞬态推力反而比稳态值高出 $+8\%$。
- 在附加桨距偏置 $\Theta = 10^\circ$（$U_\infty = 11\,\mathrm{m/s}$，进距比 $J = 0.43 \sim 0.71$）下，加速经过 $3500\,\mathrm{RPM}$ 时推力亏空 $-9\%$，减速经过 $4100 \sim 4250\,\mathrm{RPM}$ 时推力超调 $+5\%$。

实测迟滞的正负号与 Pitt-Peters 动态入流理论完全相反。如果在 $\mathrm{Re}_c < 10^5$ 的小型螺旋桨控制器里照搬动态入流前馈，急加速阶段本身已经亏了 $9\% \sim 17\%$ 的推力，控制器还会反向扣减电机指令，直接拖慢姿态响应甚至引发掉高。

更反常的地方出在尾迹流场里。按常规的一阶时间滞后直觉，既然加速时推力偏小、减速时推力偏大，尾迹涡结构在加速途中应该滞后在较低转速的形态，减速途中滞后在较高转速的形态。但作者在 $r/R = 0.60$ 截面采集 $30,000$ 对锁相双帧粒子追踪测速（PTV）图像后发现：在 $\Theta = 5^\circ$ 的模态切换区间内，不管电机正在升速还是正在降速，瞬态尾迹涡脱落结构全都一致朝比当前转速高出 $250 \sim 500\,\mathrm{RPM}$ 的稳态尾迹形态偏移。

## 2. 原文核心机制与关键公式拆解

我把沙盒下载的 20 页原文与 150 DPI 渲染图表逐一核对后，先交代清楚这套实验的硬边界与未提供项。实验在 TU Delft 的 W-tunnel 开口射流风洞（喷口 $60 \times 60\,\mathrm{cm}^2$，收缩比 $4:1$，湍流度约 $0.5\%$）中进行，测试桨为喷涂哑光黑漆的 Holybro X500 V2 1045 双叶螺旋桨（叶片数 $B = 2$，直径 $D = 310.5\,\mathrm{mm}$，带桨尖小翼），安装在两套 CNC 定制桨距偏置夹具（$\Theta = 5^\circ, 10^\circ$）上，在 $r/R = 0.60$ 测量截面的弦长 $c = 24.6\,\mathrm{mm}$。需要注意，原始翼型牌号、几何实度、轮毂直径比、桨尖雷诺数 $\mathrm{Re}_{\mathrm{tip}}$、马赫数 $\mathrm{Ma}$、有量纲桨尖线速度（$\mathrm{m/s}$）以及有量纲角加速度 $\mathrm{d}\Omega/\mathrm{d}t$ 原文未给；同时因 Nd:YAG 激光器最高重频仅 $15\,\mathrm{Hz}$（低于最高转频 $83.3\,\mathrm{Hz}$），采用 $N_{\mathrm{rev}} \bmod 6 = k$（$k \in \{0,\dots,5\}$）跨循环锁相欠采样，每个集总采集 $n_t = 500$ 对互不连续的独立图像，因此时间域涡脱落频率 $f_s$、Strouhal 数 $St$ 与单涡环量 $\Gamma$ 原文未给。

整套无量纲表征与无网格模态相似度推导由以下三组核心公式支撑。

第一组是瞬态对流时间尺度、截面雷诺数与推力相对偏差（原文式 1 至式 5）：

$$\langle \tau \rangle(t) = \frac{1}{c} \int_0^t \sqrt{\langle u \rangle_{\mathrm{blade}}^2(t') + U_\infty^2}\,\mathrm{d}t', \qquad \mathrm{Re}_c = \frac{\sqrt{\langle u \rangle_{\mathrm{blade}}^2 + U_\infty^2}\,c}{\nu}$$

$$\langle C_T \rangle = \frac{\langle T \rangle}{\rho \pi R^2 (\langle \Omega \rangle R)^2}, \qquad \Delta \langle C_T \rangle(n) = \frac{\langle C_T \rangle^{\mathrm{tr}}(n) - \langle C_T \rangle^{\mathrm{st}}(n)}{\langle C_T \rangle^{\mathrm{st}}(n)}$$

其中 $\langle \cdot \rangle$ 表示跨 $500$ 次重复循环或 $500$ 对锁相快照的集总平均，$\langle u \rangle_{\mathrm{blade}} = 2\pi \langle n \rangle r / 60$ 为截面线速度，空气运动黏度取 $\nu = 1.51 \times 10^{-5}\,\mathrm{m}^2/\mathrm{s}$。实测 $10\% \sim 90\%$ 转速上升期间，$60\%$ 展向截面划过的弦长倍数 $\langle \tau \rangle_{10\text{-}90}$ 在两套桨距下分别为 $153$ 与 $151$；而因开环电调降速纯靠气动扭矩制动，下降期间划过的弦长倍数 $\langle \tau \rangle_{90\text{-}10}$ 拉长至 $218$（$\Theta = 5^\circ$，比升速慢约 $40\%$）与 $180$（$\Theta = 10^\circ$，比升速慢约 $20\%$）。推力相对偏差 $\Delta \langle C_T \rangle$ 的 $95\%$ 置信不确定度为 $0.07\% \sim 2.60\%$。

第二组是紧支撑径向基函数（RBF）双阶段回归与解析脉动涡量（原文式 6 至式 7）。为了在不插值到规则网格的前提下抑制散乱 PTV 粒子求导噪声，作者先按尾缘互相关和叶片轮廓拟合消除电调抖动与叶片弹性弯扭位移（未旋转速度分量导致的涡量偏差小于 $0.1\%$），再用开源工具箱 `SPICY` 的五次紧支撑 Wendland $C^4$ 核拟合速度场并对核函数直接求解析偏导：

$$\gamma_m(\boldsymbol{x}) = \left( 1 - (\boldsymbol{x} - \mathbf{X}_{c,m})^{\mathsf{T}} \mathbf{H}_m (\boldsymbol{x} - \mathbf{X}_{c,m}) \right)_+^5$$

$$\omega_z'(\boldsymbol{x}, \mathbf{t}_i) \approx \sum_{m=1}^{n_b} \mathbf{w}_{v,m}(\mathbf{t}_i)\,\partial_x \gamma_m(\boldsymbol{x}) - \mathbf{w}_{u,m}(\mathbf{t}_i)\,\partial_y \gamma_m(\boldsymbol{x})$$

这里第一阶段求集总平均场时，形状矩阵 $\mathbf{H}_m$ 取长短轴比不超过 $4$ 的各向异性椭圆支撑（配点间距 $0.003 \sim 0.030\,c_x$，$c_x$ 为水平投影弦长），顺着剪切层梯度方向压扁以分辨薄尾迹；第二阶段求单帧脉动场时，同一桨距的所有工况共享同一套 Halton 序列配点的各向同性圆形支撑基函数（粒子与基函数数量比 $n_p / n_b = 1.5$，$\Theta = 5^\circ$ 取 $n_b \approx 16,600$，$\Theta = 10^\circ$ 取 $n_b \approx 13,600$，每个支撑圆平均包含 $40$ 个粒子，施加 Tikhonov 正则 $10^{-2}$ 与 Hessian 曲率惩罚 $0.09$）。

第三组是无网格本征正交分解（POD）与有限样本无偏 $\mathrm{RV}$ 空间协方差相似系数（原文式 8 至式 15）。在剔除叶片和阴影区的尾迹域 $\Omega_D$ 上对脉动涡量做分解 $\omega_z'(\boldsymbol{x}, \mathbf{t}_i) = \sum_r \sigma_r \phi_r(\boldsymbol{x}) \boldsymbol{\Psi}_r(\mathbf{t}_i)$（注意文中 $\sigma_r$ 是第 $r$ 阶 POD 奇异值，与叶片几何实度无关）。为了防止过渡转速区两个能量接近的模态交换排序导致逐阶对比失真，定义跨集总空间内积 Gram 矩阵 $\mathbf{K}_{\mathrm{AB}}[i, j] = \langle \omega_{z,\mathrm{A}}'(\mathbf{t}_i), \omega_{z,\mathrm{B}}'(\mathbf{t}_j) \rangle_{\Omega_D}$，其 Frobenius 范数平方天然等于全部模态按拟涡能加权的空间重叠度总和：

$$\lVert \mathbf{K}_{\mathrm{AB}} \rVert_{\mathrm{F}}^2 = \sum_{r,s} \sigma_{\mathrm{A},r}^2 \sigma_{\mathrm{B},s}^2 \langle \phi_{\mathrm{A},r}, \phi_{\mathrm{B},s} \rangle_{\Omega_D}^2$$

扣除 $n_t = 500$ 有限样本带来的对角自相关正偏置后，得到无偏相似系数 $\mathrm{RV}(\mathrm{A}, \mathrm{B})$（$95\%$ 置信不确定度 $0.01 \sim 0.04$）：

$$\mathrm{RV}(\mathrm{A}, \mathrm{B}) = \frac{1}{(n_{t,\mathrm{A}} - 1)(n_{t,\mathrm{B}} - 1)} \frac{\lVert \mathbf{K}_{\mathrm{AB}} \rVert_{\mathrm{F}}^2}{\sqrt{\lVert \mathcal{C}_{\mathrm{A}} \rVert_{\mathrm{unb}}^2 \lVert \mathcal{C}_{\mathrm{B}} \rVert_{\mathrm{unb}}^2}}$$

$$\lVert \mathcal{C}_{\mathrm{A}} \rVert_{\mathrm{unb}}^2 = \frac{1}{n_{t,\mathrm{A}}(n_{t,\mathrm{A}} - 2)(n_{t,\mathrm{A}} - 3)} \left[ (n_{t,\mathrm{A}} - 2)\lVert \mathbf{K}_{\mathrm{AA}} \rVert_{\mathrm{F}}^2 + \frac{\mathrm{tr}(\mathbf{K}_{\mathrm{AA}})^2}{n_{t,\mathrm{A}} - 1} - n_{t,\mathrm{A}}\lVert \mathrm{diag}(\mathbf{K}_{\mathrm{AA}}) \rVert_2^2 \right]$$

依托这套工具，原文在 Fig. 6 至 Fig. 13 揭示了清晰的物理演化链条：

1. **稳态双脱落体制切换**：低转速（$\Theta = 5^\circ$ 在 $2750 \sim 3500\,\mathrm{RPM}$，$\Theta = 10^\circ$ 在 $\le 3000\,\mathrm{RPM}$）有效迎角与 $\mathrm{Re}_c$ 较低，吸力面层流分离后不发生再附，尾迹表现为流向波长 $\lambda_x / c_x \approx 0.22 \sim 0.28$ 的大尺度类卡门涡街，首阶模态拟涡能占比 $\sigma_1^2 / \sum_r \sigma_r^2$ 高达 $23\% \sim 25\%$。高转速（$\Theta = 5^\circ$ 在 $\ge 4750\,\mathrm{RPM}$，$\Theta = 10^\circ$ 在 $\ge 4250\,\mathrm{RPM}$）吸力面形成层流分离泡并完成湍流再附，尾迹切换为上下两条平行剪切层内的小尺度涡脱落，波长减半至 $\lambda_x / c_x \approx 0.10 \sim 0.13$，首阶模态拟涡能暴跌至 $3.3\% \sim 4.8\%$。
2. **上游入流准稳态验证**：一阶动态入流模型估算的诱导速度弛豫时间小于 $0.4$ 圈，且 PTV 实测桨叶上游速度场在整个阶跃期间几乎贴合稳态，证实推力迟滞来自叶片边界层分离与再附动力学，与入流惯性无关。
3. **瞬态尾迹双向朝高转速偏移**：在 $\Theta = 5^\circ$ 下，升速第 $2 \sim 5$ 圈（约 $3520 \sim 4480\,\mathrm{RPM}$）与降速第 $3 \sim 4$ 圈（约 $4550 \sim 4220\,\mathrm{RPM}$）期间，不仅 $x/c_x = 0.35$ 处的平均下洗剖面偏离方向完全一致（$4000\,\mathrm{RPM}$ 以下比稳态弱，$4000\,\mathrm{RPM}$ 以上比稳态强），连主导 POD 模态与最大 $\mathrm{RV}$ 相似峰值（$0.88 \sim 0.95$）都一致指向比当前瞬时转速高出 $250 \sim 500\,\mathrm{RPM}$ 的稳态参考工况。稳态下仅在 $4500\,\mathrm{RPM}$ 才存在的双剪切层细长条带模态，在升速和降速经过约 $4250\,\mathrm{RPM}$ 时均提前出现，直接否定了简单的稳态时间延迟解释。

## 3. 我核出来的假设漏洞、边界盲区与附表硬伤

把原文表格与图片逐项交叉对账后，我记下五处落地时绝对不能忽视的硬伤与盲区：

1. **单一 $r/R = 0.60$ 二维测量截面漏掉外段主承载区与三维旋转效应（Fig. 2a, 9, 13；第 12、17 页）**：螺旋桨大部分推力来自 $0.70 \le r/R \le 0.95$ 外段（$\mathrm{d}T \propto r^2$），且桨尖还带小翼。平面双分量 PTV 完全测不到离心抽吸与科氏力驱动的径向速度分量 $w$（Himmelskamp 失速延迟核心机制）。这直接留下一个全文未能闭合的物理矛盾：在 $\Theta = 5^\circ$ 下，$r/R = 0.60$ 尾迹在加减速中朝同一个方向（更高稳态转速）偏移，整桨推力偏差 $\Delta \langle C_T \rangle$ 却是相反的一正一负（$-17\%$ 对 $+8\%$）。如果拿 $60\%$ 截面的二维尾迹偏移规律去修正叶素动量理论（BEMT），连加速推力偏差的符号都会算错。
2. **近壁 $10 \sim 15\,\mathrm{px}$ 激光反光掩膜导致分离泡完全靠间接推理（Table 1；第 5、16 页）**：为躲避哑光黑漆表面残余激光眩光，PIV 挖掉了近壁 $15\,\mathrm{px}$（$0.304\,\mathrm{mm}$，占弦长 $1.24\%$），PTV 挖掉了 $10\,\mathrm{px}$（$0.202\,\mathrm{mm}$，占弦长 $0.82\%$）。吸力面薄层流分离泡的分离点、转捩点与再附点全程没有被直接拍到。在 $\Theta = 5^\circ$ 升速段，尾迹提前切换成小尺度形态（按稳态类比对应高升力再附态），整桨推力却亏损 $17\%$（按二维翼型理论对应再附受阻）。把"尾迹变碎变窄"直接等同于"吸力面已恢复高升力附着"会严重高估机动推力。
3. **Table 2 实验矩阵把桨距偏置 $\Theta$ 与来流风速 $U_\infty$ 混杂在一起（第 4、13 页）**：$\Theta = 5^\circ$ 只在 $U_\infty = 9\,\mathrm{m/s}$ 下测试，$\Theta = 10^\circ$ 只在 $U_\infty = 11\,\mathrm{m/s}$ 下测试。作者为了把两个工况的模态转变都凑进 $3000 \sim 5000\,\mathrm{RPM}$ 电机窗口而同步改了风速。若据此误以为"加大桨距角就能把瞬态推力亏损从 $-17\%$ 压到 $-9\%$ 并消除尾迹偏移"，在固定飞行速度下换高螺距桨（进距比 $J$ 更低、迎角更高）反而有触发深失速的风险。
4. **测力计 $30\,\mathrm{Hz}$ 低通滤波抹平全部转频载荷，且 $0.1\,\mathrm{s}$ 阶跃间隔偏短（Fig. 4d；第 4、5 页）**：FUTEK QMA150 测力信号施加了 $30\,\mathrm{Hz}$ 三阶零相位 Butterworth 低通滤波，低于 $50.0 \sim 83.3\,\mathrm{Hz}$ 的 $1\mathrm{P}$ 转频与 $100.0 \sim 166.7\,\mathrm{Hz}$ 的 $2\mathrm{P}$ 叶片通过频率；同时升速与降速之间仅留 $0.1\,\mathrm{s}$ 反馈稳速窗口，Fig. 4d 中 $\Theta = 10^\circ$ 降速末端在 $3050\,\mathrm{RPM}$ 处仍留有约 $-3\%$ 的未归零残差。这套推力数据不能直接拿来做叶片疲劳动应力或窄带气动噪声校核。
5. **非时间解析采样与固定半径脉动 RBF 平滑偏差（Table 3；第 7、10 页）**：$15\,\mathrm{Hz}$ 跨圈采样丢失了全部时间频率谱，且 $n_t = 500$ 样本不足以在 $3500 \sim 4250\,\mathrm{RPM}$ 过渡带通过条件平均区分"双稳态间歇跳变"和"双模态共存"；此外不同转速下单帧粒子数波动达 $\pm 50\%$，脉动 RBF 却固定使用 $3000\,\mathrm{RPM}$ 粒子密度标定的支撑半径与 $0.09$ 曲率惩罚，在高粒子密度工况引入了不均匀的空间平滑。

## 4. 放到工程里实际怎么用（参数清单与保守边界）

结合核验出的真实数值与盲区，我在工程建模和实验对标中只取以下四条经过实测支撑的规则：

- **低雷诺数准稳态假设停用阈值**：当小型螺旋桨工作在 $\mathrm{Re}_c \in [5 \times 10^4, 8.2 \times 10^4]$ 且存在轴向进流（$J \in [0.35, 0.71]$）时，哪怕无量纲切向加速度 $\lvert c\langle a \rangle_{\mathrm{blade}} / \langle u \rangle_{\mathrm{blade}}^2 \rvert \le 0.005$（转速爬升时间约 $0.10\,\mathrm{s}$、对应截面走过约 $150$ 倍弦长），准稳态查表在跨越边界层再附区时依然会产生 $-9\% \sim -17\%$ 的加速推力低估风险（实测亏空）与 $+5\% \sim +8\%$ 的减速推力超调，飞控电机饱和裕度必须把这一块留足。
- **动态入流补偿极性熔断与电调加减速不对称修正**：在 $\mathrm{Re}_c < 10^5$ 区间内，诱导速度在 $0.4$ 圈内即完成调整，绝对不能把 Pitt-Peters 动态入流模型作为正极性超前补偿写进多旋翼油门前馈；同时无主动制动的开环电调降速时间比升速时间长 $20\% \sim 40\%$（$\langle \tau \rangle_{90\text{-}10} = 180 \sim 218$ 对比 $\langle \tau \rangle_{10\text{-}90} = 151 \sim 153$），控制律需对升速和降速分别设非对称时间常数。
- **实验与高保真仿真的尾迹模态定量路标**：用尾迹涡量 POD 第一阶模态拟涡能占比加流向波长做双指标判据，拟涡能占比在 $18\% \sim 25\%$ 且 $\lambda_x / c_x \approx 0.22 \sim 0.28$ 对应层流分离未再附态；拟涡能占比跌至 $3.3\% \sim 4.8\%$ 且 $\lambda_x / c_x \approx 0.10 \sim 0.13$ 对应双剪切层 LSB 湍流再附态。
- **散乱 PTV 无网格求导推荐配参**：复用 `SPICY` 做薄尾迹双阶段 RBF 拟合时，平均场采用长短轴比 $\le 4$ 的椭圆支撑配 $0.003 \sim 0.030\,c_x$ 变密度泊松盘（Tikhonov $10^{-3}$）；脉动场采用 $n_p / n_b = 1.5$ 的共享 Halton 配点与平均覆盖 $40$ 个粒子的圆形支撑（Tikhonov $10^{-2}$，Hessian 惩罚 $0.09$），单集总至少采 $500$ 对快照以将无偏 $\mathrm{RV}$ 不确定度控制在 $\pm 0.04$ 以内。

当前这套参数严禁外推到悬停工况（$J = 0$）、高雷诺数全尺寸旋翼（$\mathrm{Re}_c > 5 \times 10^5$）或剧烈角加速度机动（$\lvert c\langle a \rangle_{\mathrm{blade}} / \langle u \rangle_{\mathrm{blade}}^2 \rvert > 0.01$）。下一步最急需查证的是固定相同轴向来流风速 $U_\infty$ 下的纯变距瞬态推力对照实验，以及 $0.75 \sim 0.95\,R$ 外段主承载区的同步三维速度场测量。

## 5. 论文信息

- **标题**：On the vortex shedding from a propeller at low Reynolds numbers in transient conditions
- **作者与机构**：Manuel Ratz（von Karman Institute for Fluid Dynamics; Université Libre de Bruxelles）、Andrea Sciacchitano（Delft University of Technology）、Miguel A. Mendez（von Karman Institute for Fluid Dynamics; Université Libre de Bruxelles; Universidad Carlos III de Madrid）
- **提交日期与编号**：2026-12-17（正文日期 2026-12-18），`arXiv:2612.28617v1`
- **官方公开链接**：[https://arxiv.org/abs/2612.28617](https://arxiv.org/abs/2612.28617)
- **公开实验数据集**：[https://doi.org/10.5281/zenodo.25200618](https://doi.org/10.5281/zenodo.25200618)
