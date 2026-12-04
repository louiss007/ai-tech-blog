# LoRA 与 PEFT 技术详解：从低秩适配到 QLoRA 与参数高效微调全景

> 面向读者：具备 Transformer、监督微调（SFT）和大模型推理基础，正在做领域适配、多任务微调或模型服务化的工程师与算法同学。
> 文章定位：不做“某个库怎么调参”的速查手册，而是讲清楚**全量微调为什么贵、LoRA 为什么有效、QLoRA 省在哪、不同 PEFT 方法各自交换了什么**，并给出可落地的配置、代码与选型建议。
> 版本：v1.0（2026-12）

---

## 摘要

大模型落地时，训练往往是一次性的资本开支，微调却是持续发生的工程活动：每个业务线要一个风格适配，每个客户要一个领域版本，每次数据更新要重新训一版。全量微调的代价不只是“多几张 GPU”，而是**每个任务都要保存一份完整权重、维护一套优化器状态、承担一次灾难性遗忘的风险**。一个 7B 模型按混合精度 Adam 训练，单是权重、梯度、主权重和优化器状态就要约 110GB，再叠加激活值，普通团队很难为每个任务都复制一遍。

PEFT（Parameter-Efficient Fine-Tuning，参数高效微调）的核心思路是：**冻结基座模型，只训练极少量新增或选定的参数**。其中 LoRA 用“低秩分解”把权重更新拆成两个小矩阵的乘积，训练完还能合并回原权重，推理零额外延迟；QLoRA 在此基础上把冻结的基座量化到 4-bit，把 65B 模型的微调门槛压到单张 48GB 显卡。除此之外，Adapter、Prefix Tuning、Prompt Tuning、IA³、BitFit、DoRA 等方法分别从“插入模块”“拼接软提示”“缩放激活”“只训 bias”“分解幅度与方向”等角度切入，构成了完整的参数高效微调光谱。

本文按“成本账本 → 问题定义 → LoRA 原理 → 工程实现 → QLoRA → 其他方法 → 对比选型 → 实战 → 高级主题 → 误区 → 趋势”的顺序展开。文中涉及的显存数字均标注假设，用于建立数量级直觉，不作为具体硬件的采购依据；代码基于 PyTorch、HuggingFace Transformers、PEFT 与 bitsandbytes，接口可能随版本变化，落地时以对应版本文档为准。

---

## 阅读约定与假设

1. **模型规模以 LLaMA 风格 dense 模型为参照**：7B 约 32 层、hidden 4096；13B 约 40 层、hidden 5120；65B/70B 约 80 层、hidden 8192。不同架构的层数、头数、FFN 维度不同，具体数字会有偏差。
2. **显存估算只计算主要项**：权重、梯度、优化器状态、LoRA 参数和粗略的激活值，不含 CUDA context、显存碎片、通信 buffer 和框架开销。真实占用通常更高。
3. **“可训练参数占比”相对基座总参数量**：例如 7B 模型上的 40M 适配器约为 0.6%。
4. **训练显存默认混合精度 Adam**：全量微调按约 16 字节/参数估算；使用 8-bit 优化器、ZeRO、FSDP 或 CPU offload 会改变结论。
5. **性能与效果数字除注明“论文报告值”外，均为量级示意**：不同数据、任务、超参和评测口径下的结果不可直接横向比较。
6. **代码示例以可读性优先**：省略了分布式、日志、断点续训和异常处理，生产环境需要补齐。

---

## 目录

1. [引言：全量微调的账本](#一引言全量微调的账本)
2. [PEFT 的问题定义与分类](#二peft-的问题定义与分类)
3. [LoRA 原理](#三lora-原理)
4. [LoRA 的工程实现](#四lora-的工程实现)
5. [QLoRA 原理](#五qlora-原理)
6. [其他代表性 PEFT 方法](#六其他代表性-peft-方法)
7. [方法对比与选型](#七方法对比与选型)
8. [实战：7B 模型的 LoRA 与 QLoRA 微调](#八实战7b-模型的-lora-与-qlora-微调)
9. [高级主题](#九高级主题)
10. [常见误区](#十常见误区)
11. [未来趋势](#十一未来趋势)
12. [总结](#十二总结)
13. [附录 A：术语表](#附录-a术语表)
14. [附录 B：配置速查表](#附录-b配置速查表)
15. [附录 C：常见模型的 target_modules](#附录-c常见模型的-target_modules)

---

# 一、引言：全量微调的账本

## 1.1 全量微调的显存账本

全量微调（Full Fine-Tuning）看起来只是“把模型加载进来，再训一遍”，但训练状态远不止权重本身。以混合精度 + Adam 为例，每个参数大约要占：

| 组成 | 精度 | 字节/参数 |
| --- | --- | --- |
| 模型权重 | FP16/BF16 | 2 |
| 梯度 | FP16/BF16 | 2 |
| FP32 主权重 | FP32 | 4 |
| Adam 一阶动量 m | FP32 | 4 |
| Adam 二阶动量 v | FP32 | 4 |
| **合计** |  | **≈16** |

按这个口径估算：

| 模型规模 | 全量微调训练状态 | 说明 |
| --- | --- | --- |
| 7B | ≈110GB | 还没算激活值 |
| 13B | ≈210GB | 单卡基本不可行 |
| 70B | ≈1.1TB | 必须多卡 + 切分/卸载 |

这还只是“训练状态”。实际训练时，激活值会随 batch size、序列长度、层数和是否使用梯度检查点显著变化。长上下文场景下，激活值很容易再增加几十 GB。

使用 ZeRO-3、FSDP、8-bit 优化器或 CPU offload 可以降低单卡占用，但代价是通信开销、训练速度和工程复杂度。对多数团队来说，**为每个下游任务都做一次全量微调，仍然是一件昂贵且难以复制的事情**。

## 1.2 存储与多任务成本

比训练更隐蔽的是存储和运维成本。假设一个 7B 模型以 BF16 保存约 14GB：

- 10 个业务任务各存一份全量模型：约 140GB；
- 100 个客户各存一份：约 1.4TB；
- 每次数据更新还要保留历史版本，用于回滚和 A/B 测试。

如果改用 LoRA，一个 r=16、作用于全部线性层的适配器大约 80MB（BF16），只作用于 q/v 时约 8MB。**基座只存一份，适配器按任务增量存储**，存储成本从“任务数 × 模型大小”变成“模型大小 + 任务数 × 适配器大小”。

多任务切换也更简单：加载基座后，按请求挂载不同适配器即可。对客服、营销、代码、法律等场景，这种“基座 + 适配器池”的模式已经成为主流。

## 1.3 一个具体例子：十条业务线的微调需求

假设一家公司有一个 7B 基座模型，要服务十条业务线：

- 每条业务线有 5 万~20 万条指令数据；
- 需要独立的语气、格式和领域知识；
- 上线后还要按周迭代；
- 线上要求同一套推理服务能同时承载多个版本，支持灰度。

全量微调方案下，每条业务线要一套 8 卡训练环境、一份 14GB 权重、一套独立推理部署；十条线就是十套。LoRA 方案下，可以共用一份基座和一套推理服务，训练时只更新几十 MB 的适配器，推理时按租户路由。**这不是“省一点显存”，而是把微调从项目制变成了可运营的基础设施。**

## 1.4 PEFT 的核心思想与边界

PEFT 的共同假设是：**下游任务不需要改变基座的全部参数，只需要在低维子空间或少量关键位置做调整**。具体实现可以是：

- 在模型里插入小模块（Adapter）；
- 给权重加一个低秩增量（LoRA）；
- 在输入或每层注意力前拼接可训练的软提示（Prompt/Prefix Tuning）；
- 只训练少量已有参数（BitFit）；
- 对激活或权重做缩放（IA³、DoRA）。

但 PEFT 不是免费的午餐。它牺牲的是**表示容量**：当任务需要注入大量新知识、学习新语言、改变模型的推理模式，或者与预训练分布差异很大时，低秩/少量参数的约束会成为瓶颈。理解这一点，才能避免“上了 LoRA 却发现效果不如全量”的失望。

---

# 二、PEFT 的问题定义与分类

## 2.1 形式化定义

设基座模型参数为 `θ0`，下游任务损失为 `L`。全量微调求解：

```text
min_θ  L(θ)
```

PEFT 把参数限制在一个由 `φ` 参数化的小空间中：

```text
θ = θ0 + Δθ(φ),   |φ| << |θ0|
min_φ  L(θ0 + Δθ(φ))
```

不同方法的区别，本质上是 `Δθ(φ)` 的结构不同：

- Adapter：`Δθ` 是插入的瓶颈 MLP；
- LoRA：`Δθ = B·A`，低秩矩阵；
- Prefix/Prompt Tuning：`Δθ` 体现为额外的 Key/Value 或输入 embedding；
- BitFit：`Δθ` 只包含 bias；
- IA³：`Δθ` 体现为对激活的逐元素缩放。

## 2.2 四类方法

| 类别 | 核心思路 | 代表方法 | 是否改变结构 |
| --- | --- | --- | --- |
| 加性方法 | 插入新的可训练模块或向量 | Adapter、LoRA、Prefix Tuning | 是 |
| 选择性方法 | 只训练原模型的部分参数 | BitFit、Fisher mask | 否 |
| 重参数化方法 | 用低秩/结构化参数化权重更新 | LoRA、DoRA、LoKr | 训练时是，推理可合并 |
| 表示方法 | 直接干预隐层表示 | ReFT、LoReFT | 是 |

注意，分类不是绝对的。LoRA 既是“加性”的（训练时多了一条路径），也是“重参数化”的（可以合并回原权重）；DoRA 在 LoRA 基础上增加了幅度分解；Adapter 也可以设计成可合并的形式。

## 2.3 衡量 PEFT 的五个维度

评价一个 PEFT 方法，不能只看“可训练参数有多少”。至少要同时看：

| 维度 | 关键问题 | 常见陷阱 |
| --- | --- | --- |
| 可训练参数 | 占基座比例多少 | 参数少不等于显存少 |
| 训练显存 | 基座、梯度、优化器、激活各占多少 | 长上下文下激活值才是大头 |
| 推理开销 | 是否增加延迟、是否可合并 | 不合并时多一条计算路径 |
| 效果 | 与全量微调的差距 | 小数据集上差异可能被噪声掩盖 |
| 运维复杂度 | 多任务切换、版本管理、部署 | 适配器多了以后路由和缓存变复杂 |

## 2.4 一个常见误解：参数少不等于显存少

很多人把 PEFT 等同于“显存一定很低”。这只对了一半。

训练显存大致由四部分组成：

```text
训练显存 ≈ 基座权重
         + 可训练参数的权重/梯度/优化器状态
         + 激活值
         + 临时 buffer 与框架开销
```

LoRA 把第二项压得很小，但第一项（基座）和第三项（激活值）还在。7B 模型 BF16 基座就是 14GB；如果序列长度 8K、batch 较大，激活值可能比 LoRA 参数本身大两个数量级。QLoRA 进一步把第一项压到约 3.5GB，但激活值仍然存在。

所以：

- **短序列、小 batch**：QLoRA 的显存优势非常明显；
- **长序列、大 batch**：激活值主导，QLoRA 省下的基座显存可能只占一部分；
- **多卡训练**：还要考虑通信、切分和负载均衡。

---

# 三、LoRA 原理

## 3.1 低秩假设

LoRA（Low-Rank Adaptation）由 Hu 等人于 2021 年提出。它的出发点是一个经验观察：**预训练模型在下游任务上的权重更新，往往具有很低的内在秩（intrinsic rank）**。

Aghajanyan 等人的工作表明，语言模型的微调可以发生在很低维的子空间中；LoRA 把这一观察从“隐层表示”推进到“权重更新”：与其学习完整的 `ΔW ∈ R^(d×k)`，不如假设 `ΔW` 可以分解为两个小矩阵的乘积。

这个假设并不总是成立。任务越接近预训练分布、越偏向风格/格式/领域术语，低秩近似越有效；任务需要大量新知识或新推理模式时，低秩约束可能不够。后文会展开讨论。

## 3.2 数学形式

对原权重 `W0 ∈ R^(d×k)`，LoRA 引入：

```text
W' = W0 + ΔW = W0 + B·A
B ∈ R^(d×r),  A ∈ R^(r×k),  r << min(d, k)
```

前向计算为：

```text
h = W0·x + (α/r)·B·A·x
```

其中：

- `W0` 冻结，不参与训练；
- `A`、`B` 可训练；
- `r` 是秩，常见 4~64；
- `α` 是缩放系数，`α/r` 用于稳定不同秩下的更新幅度。

训练时，原路径和 LoRA 路径同时存在；推理时可以把 `B·A` 合并进 `W0`，恢复成普通线性层。

## 3.3 初始化与缩放

LoRA 的初始化有一个关键设计：

- `A`：高斯或 Kaiming 随机初始化；
- `B`：**零初始化**。

这样训练开始时 `B·A = 0`，模型输出与原始基座完全一致，不会因为随机扰动破坏预训练能力。随着训练进行，`B` 逐渐离开零，LoRA 路径开始起作用。

缩放系数 `α/r` 的作用是让不同秩下的有效更新幅度大致可比。假设 `A`、`B` 的元素尺度固定，`B·A` 的尺度会随 `r` 变化；除以 `r` 可以抵消一部分影响。常见设置是 `α = r` 或 `α = 2r`。当 `r` 较大时，`α/r` 会让更新过小，此时可以使用 **rsLoRA** 的 `α/√r` 缩放。

## 3.4 参数量分析

对一个 `d × k` 的权重矩阵：

```text
全量参数：d·k
LoRA 参数：r·(d + k)
```

以 4096×4096 的方阵为例：

| 秩 r | LoRA 参数 | 相对全量 |
| --- | --- | --- |
| 4 | 32,768 | 0.20% |
| 8 | 65,536 | 0.39% |
| 16 | 131,072 | 0.78% |
| 64 | 524,288 | 3.13% |

放到 7B 模型上：

| 配置 | 可训练参数 | 占基座比例 |
| --- | --- | --- |
| 仅 q/v，r=8 | ≈4.2M | ≈0.06% |
| 全部线性层，r=8 | ≈20M | ≈0.30% |
| 全部线性层，r=16 | ≈40M | ≈0.60% |
| 全部线性层，r=64 | ≈160M | ≈2.4% |

可以看到，即使把所有线性层都加上 LoRA，r=16 时也只有 0.6% 左右。**这就是 LoRA 能在单卡上训练 7B 模型的根本原因：优化器状态和梯度只针对这 0.6% 的参数。**

## 3.5 前向与反向传播

前向：

```text
y = W0·x + (α/r)·B·(A·x)
```

反向时，`W0` 不需要梯度，只需要计算 `A`、`B` 的梯度：

```text
∂L/∂B = (α/r)·(∂L/∂y)·(A·x)^T
∂L/∂A = (α/r)·B^T·(∂L/∂y)·x^T
```

这意味着：

- 不需要为 `W0` 保存梯度；
- 不需要为 `W0` 保存 Adam 的 m/v；
- 显存中的优化器状态从“基座参数量 × 8 字节”降到“LoRA 参数量 × 8 字节”。

但要注意，`W0` 的权重仍然要加载，前向仍然要算 `W0·x`，所以**基座权重的显存和计算量没有消失**。LoRA 省的是训练状态，不是基座本身。

## 3.6 合并与推理

LoRA 最吸引工程团队的特性是**可合并**：

```text
W_merged = W0 + (α/r)·B·A
```

合并后，模型结构与原模型完全相同，推理时没有任何额外分支、额外矩阵乘或额外延迟。对在线服务来说，这一点非常关键：很多 PEFT 方法（如 Adapter、Prefix Tuning）会在推理时引入额外计算或占用上下文，而 LoRA 合并后是“零成本”的。

合并需要注意：

1. **只对线性层成立**。如果 LoRA 加在 embedding、LayerNorm 或卷积上，合并逻辑不同。
2. **合并精度**。通常在 FP16/BF16 下合并；如果基座是 4-bit，不能直接原地合并，需要先反量化到 16-bit，或保留适配器单独推理。
3. **多适配器**。多个 LoRA 可以线性相加，但可能相互干扰；合并前要评估。
4. **训练时 dropout**。推理时 dropout 关闭，合并的是期望意义上的权重。

## 3.7 秩、alpha 与目标模块

### 3.7.1 秩 r 怎么选

秩决定了 LoRA 的表达能力。经验上：

- **r=4~8**：风格、格式、简单分类、语气适配；
- **r=16~32**：大多数领域适配任务的默认区间；
- **r=64~128**：复杂任务、较大数据量、需要更多新知识；
- **r=256 以上**：接近全量微调的参数量，收益递减，通常不如直接全量或换方法。

秩不是越大越好。数据量小的时候，大秩容易过拟合；数据量大、任务复杂时，小秩又可能欠拟合。**应该把秩当作一个需要评估的超参数，而不是“越大越强”的旋钮。**

### 3.7.2 alpha 怎么选

`α` 控制 LoRA 路径的相对强度。有效缩放是 `α/r`：

- `α = r`：缩放为 1，最直观；
- `α = 2r`：缩放为 2，常见默认；
- `α` 固定、`r` 变化：有效学习率会随之变化，调参时要一起看。

如果发现 Loss 下降很慢，可能是 `α/r` 太小；如果训练不稳定或输出崩坏，可能是太大。rsLoRA 用 `α/√r` 替代 `α/r`，在高秩下更稳定。

### 3.7.3 目标模块怎么选

原论文只对 `Wq`、`Wv` 加 LoRA，因为这两个矩阵对注意力行为影响最大，参数也省。后续实践发现，**对全部线性层加 LoRA 通常效果更好**，尤其是领域适配和复杂任务：

| 目标模块 | 参数量 | 效果倾向 | 适用场景 |
| --- | --- | --- | --- |
| 仅 q/v | 最小 | 风格/格式适配够用 | 快速实验、数据少 |
| q/k/v/o | 较小 | 注意力行为调整更充分 | 对话风格、指令跟随 |
| 全部线性层 | 较大 | 领域适配、复杂任务更稳 | 主流默认 |
| 全部线性层 +（可选）embedding/lm_head | 最大 | 新词表、新语言、新知识 | 继续预训练式适配 |

实际模块名因架构而异：LLaMA 是 `q_proj`、`k_proj`、`v_proj`、`o_proj`、`gate_proj`、`up_proj`、`down_proj`；GPT-2 是 `c_attn`、`c_proj`；不同模型要用 `named_modules()` 确认。PEFT 支持用正则或后缀匹配。注意，embedding 和 lm_head 不一定是标准 `nn.Linear`；需要训练时通常用 `modules_to_save` 或单独解冻，不要直接套 LoRA。

## 3.8 学习率与训练动态

LoRA 的学习率通常比全量微调高一个数量级：

| 方法 | 常见学习率 |
| --- | --- |
| 全量微调 | 1e-5 ~ 5e-5 |
| LoRA | 1e-4 ~ 3e-4 |
| QLoRA | 1e-4 ~ 2e-4 |

原因是 LoRA 只更新小矩阵，且 `B` 从零开始，需要更大的步长才能快速离开零点。LoRA+ 进一步指出，`A` 和 `B` 的梯度尺度不同，建议对 `B` 使用更高的学习率（常见比例 16:1），以改善收敛。

训练轮数通常 1~3 个 epoch。LoRA 参数少，过拟合速度可能比全量慢，但在小数据上仍然会过拟合；要配合验证集和早停。

## 3.9 LoRA 的局限

LoRA 不是万能的，主要局限包括：

1. **低秩假设不总成立**。需要注入大量新知识、学习新语言或改变推理模式时，低秩约束可能成为瓶颈。Biderman 等人的研究发现，LoRA 在代码和数学等任务上“学得更少，也忘得更少”（LoRA Learns Less and Forgets Less），与全量微调仍有差距。
2. **秩和模块选择依赖经验**。不同层、不同任务的敏感度不同，统一秩未必最优；AdaLoRA 等方法试图自动分配秩。
3. **多适配器合并会干扰**。多个 LoRA 线性相加时，参数空间可能冲突，导致某些能力互相覆盖。
4. **不改变基座结构**。对需要新增模块、改变注意力机制或大幅调整表示的任务，LoRA 的表达能力有限。
5. **不保证不遗忘**。虽然冻结基座降低了遗忘风险，但 LoRA 路径仍可能改变模型行为；多任务顺序训练时仍要评估回归。

## 3.10 LoRA 与全量微调的效果差异

一个绕不开的问题是：LoRA 到底能不能追平全量微调？答案取决于任务。

**LoRA 通常接近甚至追平全量的场景：**

- 指令跟随、对话风格、语气和格式适配；
- 领域术语、分类体系、输出模板；
- 基座已经具备相关能力，只需要“激活”或“对齐”；
- 数据量中等（几千到几万条），任务分布与预训练接近。

**LoRA 容易落后的场景：**

- 注入大量新事实、新知识、新实体；
- 学习新语言或新词表；
- 代码生成、数学推理等需要高精度模式的任务；
- 继续预训练式的分布迁移；
- 需要改变模型内部算法/推理路径的任务。

Biderman 等人在《LoRA Learns Less and Forgets Less》中系统比较了 LoRA 与全量微调：LoRA 在代码和数学任务上“学得更少”，但对基座原有能力的破坏也更小；在相同数据下，全量微调的上限更高，LoRA 对超参更鲁棒。这个结论很重要：**LoRA 的优势不只是省，还包括“更保守”**。如果你的目标是保留基座能力、做轻量适配，LoRA 的保守是优点；如果目标是最大化目标任务性能，全量或高秩 LoRA 更合适。

实践建议：

| 任务类型 | LoRA 适用性 | 建议 |
| --- | --- | --- |
| 风格/格式/语气 | 高 | r=8~16，q/v 或全线性层 |
| 领域术语/分类 | 高 | r=16，全线性层 |
| 新知识/新实体 | 中 | r=64~128，全线性层，增数据 |
| 新语言/继续预训练 | 低 | 高秩 LoRA 或全量 |
| 代码/数学 | 中低 | 高秩 + 全线性层，评估后再定 |
| 复杂推理/Agent | 中 | 高秩，配合高质量轨迹数据 |

一个实用的判断方法是做“三档对照”：

1. 小秩 LoRA（r=8）；
2. 大秩 LoRA（r=64~128，全线性层）；
3. 全量微调（如果资源允许）。

如果大秩 LoRA 已经接近全量，就用 LoRA；如果差距明显，再考虑全量或换数据/目标。不要只跑一档就下结论。

---

# 四、LoRA 的工程实现

## 4.1 从零实现一个 LoRALinear

下面是一个最小可读实现，帮助理解形状、初始化和合并逻辑：

```python
import math
import torch
import torch.nn as nn


class LoRALinear(nn.Module):
    def __init__(self, base: nn.Linear, r=8, alpha=16, dropout=0.0):
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False

        self.r = r
        self.scaling = alpha / r
        self.lora_A = nn.Parameter(torch.empty(r, base.in_features))
        self.lora_B = nn.Parameter(torch.zeros(base.out_features, r))
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        out = self.base(x)
        if self.lora_A is None:      # 已合并，退化为普通线性层
            return out
        lora = self.dropout(x) @ self.lora_A.T @ self.lora_B.T
        return out + self.scaling * lora

    @torch.no_grad()
    def merge(self):
        self.base.weight.data += (
            self.scaling * self.lora_B @ self.lora_A
        )
        self.lora_A = None
        self.lora_B = None
```

几个要点：

- `lora_A` 形状是 `[r, in_features]`，`lora_B` 是 `[out_features, r]`；
- `B` 零初始化，保证训练开始时输出不变；
- `x @ A.T` 得到 `[..., r]`，再 `@ B.T` 得到 `[..., out_features]`；
- `merge()` 把 `scaling * B @ A` 加回原权重，之后可以删除 LoRA 参数。

真实实现还要处理 bias、设备、dtype、量化基座和多适配器，PEFT 已经封装好了这些细节。

## 4.2 使用 HuggingFace PEFT 配置 LoRA

```python
from peft import LoraConfig, get_peft_model, TaskType

config = LoraConfig(
    task_type=TaskType.CAUSAL_LM,
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ],
)

model = get_peft_model(model, config)
model.print_trainable_parameters()
```

`print_trainable_parameters()` 会输出类似：

```text
trainable params: 40,370,176 || all params: 6,778,000,000 || trainable%: 0.5956
```

`target_modules` 可以用列表、正则或后缀匹配。不同模型的模块名不同，建议先打印：

```python
for name, module in model.named_modules():
    if isinstance(module, torch.nn.Linear):
        print(name)
```

## 4.3 训练脚本的关键配置

以 7B 模型、单卡 24GB 为例，一个可用的起点是：

| 配置 | 建议值 | 说明 |
| --- | --- | --- |
| 精度 | BF16 | Ampere 及以上优先 BF16 |
| batch size | 1~2 | 配合梯度累积 |
| 梯度累积 | 8~32 | 等效 batch 8~64 |
| 最大长度 | 1024~2048 | 长上下文按显存调整 |
| 学习率 | 1e-4 ~ 3e-4 | LoRA 常用区间 |
| epoch | 1~3 | 小数据 2~3，大数据 1 |
| 梯度检查点 | 开启 | 用计算换显存 |
| FlashAttention | 可用则开启 | 降低注意力显存 |
| 优化器 | AdamW | QLoRA 可用 paged optimizer |
|  scheduler | cosine | 线性预热 3%~5% |

一个简化的训练循环：

```python
from transformers import Trainer, TrainingArguments

args = TrainingArguments(
    output_dir="out",
    per_device_train_batch_size=1,
    gradient_accumulation_steps=16,
    learning_rate=2e-4,
    num_train_epochs=2,
    bf16=True,
    gradient_checkpointing=True,
    logging_steps=10,
    save_strategy="epoch",
    eval_strategy="epoch",
    report_to="none",
)

trainer = Trainer(
    model=model,
    args=args,
    train_dataset=train_ds,
    eval_dataset=eval_ds,
    data_collator=collator,
)
trainer.train()
```

如果使用 TRL 的 `SFTTrainer`，它已经处理了 chat template、tokenization 和 completion-only loss 等细节，适合指令微调。

## 4.4 保存、加载与合并

保存适配器：

```python
model.save_pretrained("adapter")
```

只保存 LoRA 权重和配置，通常是几十 MB。加载时：

```python
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained(base_id, torch_dtype=torch.bfloat16)
model = PeftModel.from_pretrained(base, "adapter")
```

合并并导出完整模型：

```python
merged = model.merge_and_unload()
merged.save_pretrained("merged")
merged.push_to_hub("my-org/model-lora-merged")
```

合并前建议：

1. 在验证集上对比“合并前”和“合并后”的输出，确认没有数值误差导致的退化；
2. 确认合并精度与推理精度一致（BF16 合并、BF16 推理）；
3. 如果基座是 4-bit，不要直接原地合并，先加载一份 16-bit 基座再合并。

## 4.5 多适配器管理

PEFT 支持在同一个基座上挂载多个适配器：

```python
model.load_adapter("adapter_a", adapter_name="a")
model.load_adapter("adapter_b", adapter_name="b")

model.set_adapter("a")   # 激活 a
model.set_adapter("b")   # 激活 b
```

也可以做加权合并：

```python
model.add_weighted_adapter(
    adapters=["a", "b"],
    weights=[0.6, 0.4],
    adapter_name="merged",
    combination_type="linear",
)
model.set_adapter("merged")
```

加权合并适合把多个任务的风格混合，但不是所有能力都能线性叠加。合并后要在目标任务上重新评估，避免“两个都会，两个都不精”。

## 4.6 部署形态

| 形态 | 做法 | 优点 | 缺点 |
| --- | --- | --- | --- |
| 合并部署 | 把 LoRA 合并进基座，导出完整模型 | 推理零开销，兼容所有引擎 | 每任务一份完整权重 |
| 适配器热插拔 | 基座常驻，按请求加载适配器 | 存储省，切换灵活 | 有加载/切换开销 |
| 多 LoRA 批处理 | 一次 batch 内混合多个适配器 | 吞吐高，适合多租户 | 需要专用推理引擎 |
| 离线批量 | 按任务合并后离线跑 | 简单、稳定 | 不适合在线多任务 |

在线多租户场景可以关注 vLLM 的 multi-LoRA、S-LoRA、Punica 等方案。它们把适配器当成“可调度的资源”，在同一个 batch 里服务不同适配器的请求，显著降低多任务服务的显存和切换成本。

## 4.7 数据与训练策略

PEFT 的效果上限，很大程度上由数据决定。相同配置下，数据质量的变化往往比秩的变化更大。

**数据量。** 经验区间：

| 目标 | 数据量 | 说明 |
| --- | --- | --- |
| 风格/格式适配 | 500~5,000 条 | 少量高质量样本即可 |
| 领域术语/分类 | 5,000~50,000 条 | 覆盖主要类别和边界 |
| 复杂指令/Agent | 10,000~100,000 条 | 需要多样性和轨迹质量 |
| 新知识注入 | 50,000 条以上 | 可能需要全量或继续预训练 |

**数据质量。** 重点检查：

- 去重：训练集内部去重，训练集与评测集去重；
- 过滤：低质量、截断、格式错误、答案不完整的样本；
- 一致性：同一类问题的答案风格、格式、术语统一；
- 覆盖：长尾、边界、否定、多轮、工具调用等场景；
- 合规：隐私、版权、安全。

**Loss masking。** 指令微调只对 assistant 回复计算 loss，用户输入和系统提示 mask 掉。否则模型会学习“复述问题”，而不是“回答问题”。

**Packing。** 把多条短样本拼成一个长序列可以提高吞吐，但要注意：

- 用 attention mask 或位置 id 重置，避免跨样本注意力；
- 不要切断关键答案；
- 评估 packing 对 loss 和生成质量的影响。

**混合通用数据。** 纯领域数据容易导致灾难性遗忘。可以在训练集中混入 5%~20% 的通用指令数据，或使用 LoRA 的低秩约束来降低遗忘。混合比例要在回归集上评估。

**训练策略。**

- 先小数据、小秩跑通，再逐步放大；
- 用验证集早停，不要盲目跑满 epoch；
- 学习率预热 3%~5%，cosine 衰减；
- 固定随机种子，记录配置；
- 至少跑 2~3 个种子，观察方差。

---

# 五、QLoRA 原理

## 5.1 动机：基座才是大头

LoRA 把可训练参数压到 0.6%，但基座权重仍然是 14GB（7B，BF16）。对 65B 模型，BF16 基座约 130GB，单卡根本放不下。QLoRA 的思路是：**既然基座冻结，为什么不把它压到 4-bit？**

QLoRA 由 Dettmers 等人于 2023 年提出，核心组合是三件事：

1. **NF4 量化**：把冻结基座压到 4-bit；
2. **双重量化**：进一步压缩量化常数；
3. **分页优化器**：用 CPU 内存兜底，避免显存尖峰 OOM。

论文报告，QLoRA 可以在单张 48GB GPU 上微调 65B 模型，并在多个任务上保持与 16-bit 全量微调相当的效果。

## 5.2 NF4：面向正态分布的 4-bit 量化

传统 INT4 量化把数值均匀切成 16 档。但预训练权重近似服从零均值正态分布：大部分值集中在 0 附近，极端值很少。均匀量化会把大量“桶”浪费在尾部，而 0 附近的分辨率不够。

NF4（4-bit NormalFloat）使用**分位数量化**：

1. 假设权重服从标准正态分布；
2. 按累计分布函数（CDF）把概率质量等分成 16 份；
3. 取每个分位点作为量化值；
4. 对每个块做 absmax 归一化后映射到这些分位点。

这样每个量化桶包含的概率质量大致相等，在信息论意义上对正态分布最优。相比 INT4，NF4 在相同 4-bit 位宽下保留了更多有效信息。

一个简化的量化/反量化过程：

```text
absmax = max(|x|)
x_norm = x / absmax
q = nearest_quantile(x_norm)      # 16 个 NF4 分位点之一
x_dequant = q * absmax
```

实际实现使用分块量化：每 64 个参数一个块，每块单独计算 absmax，减少离群值的影响。

## 5.3 双重量化

分块量化需要为每个块保存一个缩放常数（absmax）。如果常数用 32-bit 浮点保存，每 64 个参数就要多 4 字节，折合 **0.5 bit/参数**。对 65B 模型，这相当于约 4GB 额外显存。

双重量化（Double Quantization）把这些常数再量化一次：

- 第一层：每 64 个权重一个 absmax，32-bit；
- 第二层：每 256 个 absmax 一个块，用 8-bit 量化这些常数；
- 额外开销从 `32/64 = 0.5 bit/参数` 降到 `8/64 + 32/(64×256) ≈ 0.127 bit/参数`；
- 节省约 **0.373 bit/参数**。

对 65B 模型，约省 3GB。数字不大，但在 48GB 卡上往往是“能不能跑起来”的关键。

## 5.4 分页优化器

即使权重压到 4-bit，训练过程中仍可能出现显存尖峰：长序列、梯度检查点、batch 抖动都可能导致瞬时 OOM。QLoRA 使用 **Paged Optimizer**：

- 基于 NVIDIA 统一内存（unified memory）；
- 当显存不足时，把优化器状态自动换出到 CPU 内存；
- 显存恢复后再换入。

它不会让训练变快，但能显著降低“差一点就 OOM”的失败率。注意，分页优化器依赖 CUDA 和统一内存支持，不是所有平台都能用；换页本身也有性能开销。

## 5.5 计算流程与显存账本

QLoRA 的训练流程可以概括为：

```text
4-bit NF4 基座（冻结）
        │
        ├── 反量化到 BF16（按需、分块）
        │
        ├── 与输入做矩阵乘
        │
        └── LoRA 路径（BF16 训练）
```

关键点：

- 基座以 4-bit 存储，计算时反量化到 BF16；
- LoRA 参数始终以 BF16 训练；
- 梯度和优化器状态只针对 LoRA；
- 前向/反向的计算精度主要由 `bnb_4bit_compute_dtype` 决定。

显存估算（数量级）：

| 模型 | BF16 基座 | 4-bit 基座 | QLoRA 训练可行性 |
| --- | --- | --- | --- |
| 7B | ≈14GB | ≈3.5GB | 8~12GB 显存可起步 |
| 13B | ≈26GB | ≈6.5GB | 12~16GB 显存可起步 |
| 65B | ≈130GB | ≈32.5GB | 单张 48GB 可训练 |

这里的“可起步”指 batch=1、序列长度适中、开启梯度检查点的情况。实际占用受序列长度、batch、优化器、框架和碎片影响，建议先用小配置跑通再逐步放大。

## 5.6 QLoRA 配置

使用 Transformers + bitsandbytes 加载 4-bit 基座：

```python
import torch
from transformers import AutoModelForCausalLM, BitsAndBytesConfig

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
)

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto",
    torch_dtype=torch.bfloat16,
)
```

在挂 LoRA 之前，通常要先调用：

```python
from peft import prepare_model_for_kbit_training

model = prepare_model_for_kbit_training(model)
```

它会做几件事：把 LayerNorm 等层转为 FP32、开启输入梯度、配合梯度检查点，避免 4-bit 训练中的数值问题。然后再 `get_peft_model(model, config)`。

训练参数建议：

| 参数 | 建议 |
| --- | --- |
| `bnb_4bit_quant_type` | `"nf4"` |
| `bnb_4bit_use_double_quant` | `True` |
| `bnb_4bit_compute_dtype` | `torch.bfloat16` |
| 优化器 | `paged_adamw_8bit` 或 `paged_adamw_32bit` |
| 梯度检查点 | 开启 |
| 学习率 | 1e-4 ~ 2e-4 |
| batch | 1，配合梯度累积 |

## 5.7 QLoRA 的局限与常见坑

1. **训练更慢**。每步都要反量化，吞吐通常比 BF16 LoRA 低 20%~40%。如果显存够，BF16 LoRA 往往更划算。
2. **量化误差**。对数学、代码、长上下文等敏感任务，4-bit 基座可能放大误差；要在目标任务上做回归评估。
3. **不能直接合并进 4-bit**。常见做法是合并到一份 BF16/FP16 基座，或推理时保留适配器、在线反量化。
4. **分页优化器有平台限制**。依赖 CUDA 统一内存，某些环境不支持；换页也会拖慢训练。
5. **“4-bit 一定省”是误解**。省的是基座权重，激活值仍然随序列长度和 batch 增长；长上下文场景要单独算账。
6. **compute dtype 不要用 FP16**。FP16 在部分数值范围容易溢出，Ampere 及以上优先 BF16；老卡再考虑 FP16 + 损失缩放。

## 5.8 QLoRA 的推理与部署

QLoRA 训练完，部署有三条常见路径：

| 路径 | 做法 | 优点 | 缺点 |
| --- | --- | --- | --- |
| 4-bit 基座 + 适配器 | 保留 NF4 基座，在线反量化 | 显存最省，适配器可切换 | 推理有反量化开销 |
| 合并到 BF16 | 先加载 BF16 基座，合并 LoRA | 推理零额外开销 | 显存占用高 |
| 合并后再量化 | 合并到 BF16，再用 AWQ/GPTQ 量化 | 显存和速度平衡 | 多一次量化误差 |

推荐流程：

1. 训练时用 QLoRA，节省显存；
2. 导出适配器；
3. 在 BF16 基座上合并，验证输出；
4. 如果部署显存紧张，再对合并后的模型做 AWQ/GPTQ；
5. 在目标引擎上做延迟、吞吐、质量回归。

注意：

- 不要在 4-bit 权重上直接 `merge_and_unload`，除非确认工具链支持并验证过数值；
- 合并前后要做输出对比，量化会引入额外误差；
- 多适配器服务可以保留 4-bit 基座，按请求挂载适配器；
- 推理引擎对 4-bit + LoRA 的支持不同，选型前先做小流量验证。

---

# 六、其他代表性 PEFT 方法

## 6.1 Adapter

Adapter 由 Houlsby 等人于 2019 年提出，是 PEFT 的早期代表。它在 Transformer 的每个子层后插入一个瓶颈 MLP：

```text
h' = h + W_up · activation(W_down · h)
W_down: d → m,  W_up: m → d,  m << d
```

- 参数量：约 2%~4%（BERT 上约 3.6%）；
- 优点：结构直观、效果稳定、多任务切换方便；
- 缺点：**串行插入带来推理延迟**，因为每个 Adapter 都要额外做两次矩阵乘；除非做剪枝、蒸馏或合并，否则推理成本高于 LoRA。

后续有 Pfeiffer Adapter（只插在 FFN 后，参数更少）、AdapterFusion（多任务融合）等变体。Adapter 在传统 NLP 和多任务学习里很成熟，但在大模型时代，LoRA 因为“可合并、零推理延迟”更受欢迎。

## 6.2 Prefix Tuning

Prefix Tuning 由 Li 和 Liang 于 2021 年提出。它不在权重上加增量，而是在每层注意力的 Key/Value 前拼接一段可训练的连续向量（prefix）：

```text
K' = [P_k; K],  V' = [P_v; V]
```

- 参数量：约 0.1%；
- 优点：极省参数，不改变模型结构；
- 缺点：占用上下文长度；优化不稳定、对初始化敏感；推理时有额外注意力计算；效果对任务和规模敏感。

为了稳定训练，Prefix Tuning 通常用一个 MLP 重新参数化 prefix，训练完再展开。P-Tuning v2 把 prefix 加到每一层，提升了小模型上的效果，是 Prefix Tuning 的实用化版本。

## 6.3 Prompt Tuning 与 P-Tuning

Prompt Tuning 由 Lester 等人于 2021 年提出，只在输入 embedding 层拼接可训练的 soft prompt：

```text
input = [P_1, ..., P_m, x_1, ..., x_n]
```

- 参数量：<0.01%；
- 特点：**模型越大效果越好**。论文报告在 10B 以上可以接近全量微调；在 1B 以下明显不如 LoRA；
- 缺点：占用输入长度，表达能力有限，对初始化敏感。

P-Tuning（v1）在输入层加可训练的连续提示，并用一个小 MLP 做重参数化；P-Tuning v2 则把提示加到每一层，兼顾了小模型和跨任务效果。可以粗略理解为：

- Prompt Tuning：只在输入层加软提示；
- Prefix Tuning：在每层 K/V 前加前缀；
- P-Tuning v2：在每层加可训练的 deep prompt。

## 6.4 IA³

IA³（(IA)³）由 Liu 等人于 2022 年提出。它不改变权重，而是用三个可学习的向量分别缩放 Key、Value 和 FFN 中间激活：

```text
K' = l_k ⊙ K
V' = l_v ⊙ V
h_ffn' = l_ff ⊙ h_ffn
```

- 参数量：约 0.01%，比 LoRA 还少一个数量级；
- 优点：极少样本场景表现好，可合并，推理开销极小；
- 缺点：表达能力弱于 LoRA，复杂任务上上限较低。

IA³ 适合“数据很少、任务简单、参数预算极紧”的场景，比如少样本分类、风格适配。对需要学习复杂新行为的任务，LoRA 通常更稳。

## 6.5 BitFit

BitFit 只训练模型中的 bias 项，其余参数全部冻结：

- 参数量：约 0.08%；
- 优点：实现最简单，几乎不需要改模型结构；
- 缺点：中小模型尚可，大模型上通常落后 LoRA；对没有 bias 的结构覆盖有限。

BitFit 适合作为快速基线：如果连只训 bias 都能达到可接受效果，说明任务与预训练分布很接近；如果差距很大，再考虑 LoRA 或全量。

## 6.6 DoRA

DoRA（Weight-Decomposed Low-Rank Adaptation）由 Liu 等人于 2024 年提出。它把权重分解为**幅度（magnitude）**和**方向（direction）**：

```text
W' = m · (W0 + B·A) / ||W0 + B·A||_c
```

其中 `m` 是可训练的幅度向量，`||·||_c` 是按列归一化。DoRA 用 LoRA 学习方向，用单独的向量学习幅度。

- 优点：在低秩下明显优于 LoRA，更接近全量微调的学习动态；可以合并；
- 缺点：训练计算量略增，实现稍复杂；显存和速度比 LoRA 稍差。

如果任务对低秩很敏感，比如 r=4~8 时 LoRA 效果不够，DoRA 是一个值得尝试的升级。

## 6.7 其他值得关注的方法

| 方法 | 核心思想 | 特点 |
| --- | --- | --- |
| AdaLoRA | 用 SVD 参数化，按重要性动态分配各层秩 | 自动秩分配，训练更复杂 |
| rsLoRA | 把缩放从 `α/r` 改为 `α/√r` | 高秩更稳定 |
| LoRA+ | 对 A、B 使用不同学习率 | 改善收敛，改动小 |
| PiSSA | 用权重主奇异向量初始化 A、B | 收敛更快，效果更好 |
| LoRA-GA | 用梯度信息初始化 | 减少初期震荡 |
| VeRA | 共享冻结随机矩阵，只训缩放向量 | 参数极少，适合多任务 |
| LoHa/LoKr | 用 Hadamard/Kronecker 积参数化 | 结构化低秩，适合视觉/多模态 |
| ReFT | 直接干预隐层表示 | 参数极少，解释性强 |

这些方法大多是在 LoRA 的“秩、初始化、缩放、结构”上做改进。理解 LoRA 之后，再看它们会容易很多。

---

# 七、方法对比与选型

## 7.1 统一对比表

以 7B 级 LLM、任务适配场景为参照，数值为量级估计：

| 方法 | 可训练参数 | 训练显存 | 推理开销 | 效果上限 | 多任务 |
| --- | --- | --- | --- | --- | --- |
| Full FT | 100% | 极高 | 无 | 最高 | 差 |
| LoRA | 0.1%~1% | 低 | 无（可合并） | 接近全量 | 优 |
| QLoRA | 0.1%~1% | 极低 | 合并后无 | 接近 LoRA | 优 |
| Adapter | 2%~4% | 中 | 有（串行层） | 高 | 优 |
| Prefix Tuning | ≈0.1% | 低 | 有（占上下文） | 中 | 优 |
| Prompt Tuning | <0.01% | 极低 | 有（占上下文） | 大模型尚可 | 优 |
| IA³ | ≈0.01% | 极低 | 极小（可合并） | 中 | 优 |
| BitFit | ≈0.08% | 低 | 无 | 中偏低 | 优 |
| DoRA | 同 LoRA | 略高于 LoRA | 无（可合并） | 高于 LoRA（低秩） | 优 |

## 7.2 按场景选型

### 7.2.1 通用领域适配

默认选 **LoRA + 全部线性层 + r=16 + α=32**。这是效果、成本、生态最平衡的起点。数据量小的时候先试 r=8，数据量大、任务复杂再升到 32/64。

### 7.2.2 显存受限

选 **QLoRA**。7B 可在 8~12GB 显存起步，13B 在 12~16GB，65B 在 48GB。能接受训练变慢和量化误差，就用它换门槛。

### 7.2.3 多任务/多租户服务

选 **LoRA + 适配器池 + 多 LoRA 推理引擎**。基座常驻，适配器按请求路由；存储和切换成本远低于每任务一份全量模型。

### 7.2.4 极少样本

可以试 **IA³、Prompt Tuning、BitFit**。但如果任务复杂，别指望它们能替代 LoRA；先用小秩 LoRA 做基线更稳。

### 7.2.5 低秩下追求质量

选 **DoRA**，或者 LoRA + 更大秩 + 全部线性层。DoRA 在 r=4~8 时通常比 LoRA 更接近全量。

### 7.2.6 新语言/新知识/继续预训练

LoRA 可能不够。考虑：

- 高秩 LoRA（r=128~256）+ 全部线性层；必要时用 `modules_to_save` 训练 embedding/lm_head；
- 全量微调或继续预训练；
- 数据量足够时，全量仍然是上限最高的方案。

### 7.2.7 传统 NLP/多任务学习

Adapter 仍然可用，尤其是 BERT 类模型和多任务融合场景。它的推理延迟可以通过剪枝、蒸馏或合并缓解。

## 7.3 效果与成本的权衡

PEFT 的选型不是“越省越好”，而是“在可接受的效果下，成本最低”。可以用一个简单的决策顺序：

```text
显存是否足够做 BF16 LoRA？
├── 是 → LoRA（默认全线性层 r=16）
│         ├── 低秩效果不够 → DoRA / 增大秩
│         └── 多任务 → 适配器池
└── 否 → QLoRA
          ├── 质量仍不够 → 换更大模型 / 全量
          └── 训练太慢 → 减序列长度 / 换 BF16
```

三个经验判断：

1. **数据质量 > 秩**。1 万条高质量数据，往往比 10 万条噪声数据 + 更大秩更有效。
2. **评估决定一切**。不要凭 Loss 选配置，要在目标任务、回归集和安全集上评估。
3. **先跑通再放大**。先用小模型、小数据、小秩跑通全流程，再逐步增加规模。

## 7.4 什么时候不该用 PEFT

以下场景，PEFT 可能不是最优解：

- **大规模分布迁移**：新语言、新模态、新领域，基座表示不够用；
- **继续预训练**：需要注入大量新知识，低秩容量有限；
- **架构改动**：需要新增模块、改变注意力或位置编码；
- **极高精度要求**：量化或低秩带来的误差不可接受；
- **数据量极大**：全量微调的成本被摊薄，效果上限更高。

PEFT 是“在约束下逼近全量”的工具，不是“替代全量”的银弹。

## 7.5 成本模型：训练、存储、推理三本账

选型时建议把成本拆成三本账，而不是只看“能不能跑”。

**训练成本。** 主要由 GPU 小时决定：

```text
training_cost ≈ GPU 数 × 训练小时 × 单价
```

PEFT 减少的是单卡显存需求，不一定减少总 GPU 小时；QLoRA 因为反量化更慢，训练时间可能更长。要比较“单位任务成本”，而不是“单卡显存”。

**存储成本。** 全量微调每个任务一份完整权重；PEFT 一份基座 + 多个适配器。以 7B 为例：

| 方案 | 每任务存储 | 10 个任务 | 100 个任务 |
| --- | --- | --- | --- |
| Full FT (BF16) | ≈14GB | ≈140GB | ≈1.4TB |
| LoRA r=16 (BF16) | ≈80MB | ≈0.8GB | ≈8GB |
| QLoRA 适配器 | ≈80MB | ≈0.8GB | ≈8GB |

**推理成本。** 取决于部署形态：

| 形态 | 显存 | 延迟 | 适用 |
| --- | --- | --- | --- |
| 合并后部署 | 一份完整模型 | 最低 | 单任务、高 QPS |
| 适配器热插拔 | 基座 + 少量适配器 | 有切换开销 | 多任务、低 QPS |
| 多 LoRA 批处理 | 基座 + 适配器池 | 接近合并 | 多租户、中高 QPS |

一个常见的误区是“PEFT 一定降低推理成本”。如果每个任务都单独部署一个基座 + 适配器，显存并不会比合并后省；真正的节省来自**共享基座和多适配器批处理**。如果每个任务 QPS 都很高，合并后独立部署可能更划算。

---

# 八、实战：7B 模型的 LoRA 与 QLoRA 微调

## 8.1 环境与依赖

一个常见的组合：

```bash
pip install "transformers>=4.40" "peft>=0.10" \
  "bitsandbytes>=0.43" "accelerate>=0.30" \
  "trl>=0.9" "datasets"
```

硬件建议：

- LoRA：7B + BF16，24GB 显存可起步；
- QLoRA：7B + 4-bit，8~12GB 显存可起步；
- 训练前确认 CUDA、BF16、bitsandbytes 版本匹配。

## 8.2 数据格式

指令微调常用 JSONL，每行一条：

```json
{"instruction": "把下面的句子翻译成英文", "input": "今天天气很好", "output": "The weather is nice today."}
```

对话数据可以用 messages 格式：

```json
{"messages": [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好，有什么可以帮你？"}]}
```

关键处理：

1. **套用模型的 chat template**，不要手拼特殊 token；
2. **只对 assistant 回复计算 loss**，用户输入部分 mask 掉；
3. **截断/打包**要注意不要切断关键答案；
4. **去重、去噪、去污染**，尤其是评测集泄漏。

## 8.3 LoRA 配置

一个 7B 指令微调的起点：

```python
from peft import LoraConfig, get_peft_model

lora_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ],
)
model = get_peft_model(model, lora_config)
```

如果显存紧张，先减 `r`、减 target modules、减序列长度，再考虑 QLoRA。

## 8.4 QLoRA 配置

在 4-bit 基座上挂同样的 LoRA：

```python
from transformers import BitsAndBytesConfig
from peft import prepare_model_for_kbit_training
import torch

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
)

model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto",
)
model = prepare_model_for_kbit_training(model)
model = get_peft_model(model, lora_config)
```

训练参数里加：

```python
optim="paged_adamw_8bit"
gradient_checkpointing=True
bf16=True
```

## 8.5 训练与显存观测

训练时至少观察四个指标：

| 指标 | 看什么 | 异常信号 |
| --- | --- | --- |
| loss | 是否稳定下降 | 震荡、发散、长期不降 |
| 显存 | 峰值是否接近上限 | 频繁 OOM、换页 |
| 吞吐 | tokens/s | 突然掉速 |
| 梯度范数 | 是否爆炸/消失 | 持续增大或为 0 |

建议先跑 50~100 步的小实验，确认 loss 下降、显存稳定，再跑完整训练。记录配置和结果，避免“上次能跑，这次 OOM”的玄学。

## 8.6 评估

PEFT 的评估不能只看训练 loss。至少包括：

1. **任务指标**：分类准确率、F1、BLEU/ROUGE、代码通过率、数学准确率等；
2. **生成质量**：人工抽检、LLM-as-judge（注意偏差）、格式合规率；
3. **回归集**：基座原有能力是否退化，尤其是通用问答、安全性、拒答；
4. **鲁棒性**：换 prompt、换输入长度、换语言后的表现；
5. **成本**：延迟、吞吐、显存、单位请求成本。

一个常见错误是“只在训练分布上评估”。LoRA 很容易在训练集上表现很好，但换一个 prompt 或换一个领域就崩。**评估集要覆盖真实流量分布，而不是只覆盖训练数据的同分布样本。**

## 8.7 合并与部署

如果只服务一个任务，合并后部署最省心：

```python
merged = model.merge_and_unload()
merged.save_pretrained("merged")
```

如果服务多个任务，保留适配器：

```python
model.save_pretrained("adapter_task_a")
```

部署时根据请求路由到对应适配器。注意：

- 合并前在验证集上对比输出；
- 4-bit 基座不要直接合并；
- 合并后可以再做 AWQ/GPTQ 量化，但要重新评估质量；
- 多 LoRA 服务要关注适配器加载、缓存和批处理策略。

## 8.8 常见问题排查

| 现象 | 可能原因 | 处理 |
| --- | --- | --- |
| Loss 不下降 | 学习率太低、target modules 不对、数据格式错 | 提高 lr、检查模块名、打印样本 |
| Loss 震荡/发散 | 学习率太高、α/r 太大、数据噪声 | 降 lr、降 α、清洗数据 |
| 显存 OOM | 序列太长、batch 太大、未开梯度检查点 | 减长度、减 batch、开 checkpoint |
| 适配器无效 | 未激活适配器、合并失败、scaling 为 0 | 检查 `set_adapter`、合并日志 |
| 过拟合 | 数据少、epoch 多、秩太大 | 早停、增数据、降秩、加 dropout |
| 合并后效果下降 | 精度不一致、合并逻辑错 | 用 BF16 合并、对比合并前后 |
| QLoRA 太慢 | 反量化开销、换页 | 换 BF16 LoRA、减序列、调 batch |

## 8.9 实验记录模板

PEFT 实验很容易变成“配置地狱”。建议每次实验记录以下字段：

| 字段 | 示例 | 作用 |
| --- | --- | --- |
| 实验 ID | lora-7b-r16-v3 | 唯一标识 |
| 基座 | Llama-3.1-8B | 可复现 |
| 方法 | LoRA / QLoRA / DoRA | 对比 |
| 秩/alpha | r=16, α=32 | 超参 |
| 目标模块 | all-linear | 影响参数量 |
| 数据版本 | v3-2026-11 | 数据溯源 |
| 学习率/epoch | 2e-4 / 2 | 训练配置 |
| 评测结果 | task=0.82, reg=0.91 | 效果 |
| 显存/吞吐 | 18GB / 1.2k tok/s | 成本 |
| 结论 | 保留/淘汰 | 决策 |

建议把配置存成 YAML，和适配器、评测报告一起归档。这样做的目的不是“文档好看”，而是避免三个月后无法回答“这个适配器是怎么训出来的”。

---

# 九、高级主题

## 9.1 多 LoRA 服务

当任务数从几个增长到几百个，适配器的管理会成为新问题：

- **加载/卸载**：按请求动态加载，还是常驻显存？
- **批处理**：不同适配器的请求能否放在同一个 batch？
- **缓存**：哪些适配器是热门的，如何做 LRU？
- **隔离**：一个租户的适配器会不会影响另一个？

S-LoRA、Punica、vLLM multi-LoRA 等方案通过“统一分页 + 适配器批处理”解决这些问题：把不同 LoRA 的请求合并成一个 batch，用自定义 kernel 处理不同适配器的矩阵乘。对多租户 SaaS 来说，这是比“每任务一份模型”更可持续的架构。

## 9.2 LoRA 合并与任务算术

多个 LoRA 可以线性相加：

```text
W' = W0 + λ1·ΔW1 + λ2·ΔW2 + ...
```

这被称为“任务算术”（task arithmetic）。它可以用来：

- 合并多个任务的风格；
- 放大/削弱某个能力；
- 做模型编辑。

但线性相加可能冲突：两个 LoRA 修改同一组参数，方向相反时会互相抵消。TIES-Merging、DARE 等方法通过裁剪、符号选举、随机丢弃来缓解干扰。合并后一定要在目标任务上评估，不要假设“能力会自然叠加”。

## 9.3 秩分配与自适应秩

不同层对秩的敏感度不同。AdaLoRA 用 SVD 参数化 `ΔW = P·Λ·Q`，根据重要性分数动态裁剪秩，把参数预算分配给更重要的层。它的优点是自动，缺点是训练更复杂、超参更多。

实践中，如果没有精力做自适应秩，可以用简单的分层策略：

- 注意力层用较大秩；
- FFN 层用较小秩；
- 或者统一秩 + 评估，够用就好。

## 9.4 与量化推理的配合

LoRA 和量化可以组合，但有顺序问题：

1. **先合并 LoRA，再量化**：得到一份量化模型，部署简单；量化会带来额外误差，要评估。
2. **先量化基座，再挂 LoRA**：训练/推理时保留适配器，基座 4-bit；适合多适配器，但推理有反量化开销。
3. **QLoRA 训练，BF16 合并，再 AWQ/GPTQ 量化**：常见生产路径，兼顾训练成本和推理成本。

注意，量化后的模型不一定能直接合并 LoRA；要确认工具链支持，或先在 BF16 下合并再量化。

## 9.5 与 RLHF/DPO 的结合

LoRA 也常用于偏好优化：

- **DPO**：在策略模型上挂 LoRA，冻结参考模型，显存大幅下降；
- **RLHF**：策略、奖励、价值模型都可以用 LoRA/QLoRA；
- **QLoRA + DPO**：在消费级显卡上做小规模偏好优化。

注意事项：

- DPO 的参考模型通常是基座或 SFT 模型，要保持一致；
- LoRA 的秩和学习率对偏好优化更敏感，建议小学习率、短训练；
- 评估要看偏好胜率、长度偏差、安全性，不能只看 loss。

## 9.6 长上下文与 MoE

- **长上下文**：LoRA 本身不解决位置外推，但可以配合 RoPE 缩放、位置插值、长上下文数据训练；序列越长，激活值越主导显存。
- **MoE**：需要对专家层做适配时，target modules 要覆盖专家 FFN；不同专家的负载可能不均衡，训练时要监控。
- **多模态**：LoRA 可以加在视觉编码器、投影层或语言模型上；不同模块的学习率要分开调。

## 9.7 安全与合规

适配器是“可分发的能力包”，也带来新的安全风险：

- **恶意适配器**：可能注入后门、越狱行为或数据泄露；
- **供应链**：从不可信来源加载适配器，要扫描、隔离、评估；
- **许可**：基座和适配器的许可证可能不同，商用前要确认；
- **数据隐私**：适配器可能记忆训练数据，分发前要做泄露评估。

生产环境应把适配器当成“模型制品”管理：版本、签名、扫描、回滚、审计，一个都不能少。

## 9.8 PEFT 的评估与实验设计

PEFT 的评估比全量微调更容易“看起来很好”。原因是适配器参数少、训练快，容易在训练集或同分布验证集上过拟合，而真实流量的分布更复杂。

**评估层次：**

| 层次 | 评什么 | 常见方法 |
| --- | --- | --- |
| 训练损失 | 是否收敛、是否过拟合 | train/val loss 曲线 |
| 任务指标 | 目标任务效果 | 准确率、F1、BLEU、通过率 |
| 生成质量 | 格式、语气、事实性 | 人工抽检、LLM-as-judge |
| 回归能力 | 基座原有能力 | 通用问答、安全、拒答测试集 |
| 鲁棒性 | 换 prompt/长度/语言 | 扰动测试、对抗样本 |
| 成本 | 延迟、吞吐、显存 | 压测、线上监控 |

**实验设计：**

1. **固定评测集和评测脚本**，不要每次换口径；
2. **至少 2~3 个随机种子**，报告均值和方差；
3. **做消融**：秩、目标模块、学习率、数据量各变一档；
4. **保留基线**：基座、全量（如果可能）、上一版适配器；
5. **看长尾**：平均值好看不代表 P95 好看；
6. **线上 A/B**：离线指标和真实用户反馈经常不一致。

**LLM-as-judge 的注意事项：**

- 评审模型本身有偏差（长度偏好、格式偏好、位置偏好）；
- 要用人工标注校准；
- 不要用同一个模型既生成又评审；
- 对关键任务，人工抽检不可省略。

**统计显著性。** 小评测集上的 1~2 个百分点差异可能只是噪声。用置信区间或 bootstrap 估计，避免“调参调到随机波动上”。

---

# 十、常见误区

1. **“LoRA 一定和全量微调一样好”**。不一定。任务越偏离预训练分布，差距越大；新知识、新语言、复杂推理尤其明显。
2. **“参数少就等于显存少”**。基座权重和激活值仍然占大头；长上下文下激活值可能远超 LoRA 参数。
3. **“秩越大越好”**。大秩增加参数量和过拟合风险，收益递减；应该用评估决定。
4. **“alpha 越大越好”**。`α/r` 改变有效学习率，太大会不稳定，太小会学不动。
5. **“所有层都加 LoRA 一定更好”**。更多参数可能在小数据上过拟合；先从 q/v 或注意力层开始，再逐步扩展。
6. **“LoRA 可以随便合并”**。多个适配器可能冲突，合并后要重新评估；TIES/DARE 也不是万能。
7. **“QLoRA 一定比 LoRA 省”**。省的是基座权重，训练更慢，量化有误差；显存够时 BF16 LoRA 往往更划算。
8. **“PEFT 不会遗忘”**。冻结基座降低遗忘，但不等于零遗忘；多任务顺序训练仍要回归评估。
9. **“Loss 下降就说明模型变好了”**。Loss 只反映训练分布；要看任务指标、回归集和真实流量。
10. **“适配器可以随便从网上下载”**。适配器是代码/权重制品，有后门和许可风险，必须做安全评估。

---

# 十一、未来趋势

1. **PEFT 从“单任务工具”变成“模型服务基础设施”**。多 LoRA 批处理、适配器路由、热更新、灰度发布，会像今天的模型版本管理一样成为标配。
2. **自适应秩与结构化适配**。AdaLoRA、DoRA、LoHa/LoKr 等方向会继续演进，目标是在更少参数下逼近全量。
3. **量化与 PEFT 深度融合**。QLoRA 之后，4-bit/3-bit 训练、量化感知适配、低比特推理会进一步降低门槛。
4. **多模态与 Agent 场景**。LoRA 会更多用于视觉编码器、工具调用策略、记忆模块，而不仅是语言模型。
5. **适配器生态与标准化**。适配器的格式、元数据、许可、安全扫描、评测基准会逐步标准化，形成“基座 + 适配器市场”的生态。
6. **与推理引擎协同**。未来推理引擎会把“多适配器”作为一等公民，支持按租户、按任务、按版本的动态路由。

---

# 十二、总结

如果只记住五句话：

1. **全量微调贵在训练状态和存储，不只是权重**。7B 模型按混合精度 Adam 约 110GB 训练状态，每个任务再存一份完整权重。
2. **LoRA 用低秩分解把权重更新压成两个小矩阵**，可训练参数降到 0.1%~1%，合并后推理零额外延迟。
3. **QLoRA 把冻结基座压到 4-bit**，用 NF4 + 双重量化 + 分页优化器，把 65B 微调门槛降到单张 48GB。
4. **不同 PEFT 方法交换的是不同东西**：Adapter 换结构、Prefix/Prompt 换上下文、IA³ 换激活缩放、BitFit 换 bias、DoRA 换幅度/方向分解。没有全能方法。
5. **选型看场景，不看参数排行榜**。显存够就 LoRA，不够就 QLoRA，多任务就适配器池，新知识/新语言再考虑高秩或全量。

PEFT 的意义，不只是“省显存”。它把微调从“每个任务复制一个模型”的重资产模式，变成了“共享基座 + 增量适配器”的可运营模式。理解每种方法的假设和边界，才能在实际项目里做出正确的交换。

---

# 附录 A：术语表

| 术语 | 含义 | 备注 |
| --- | --- | --- |
| PEFT | 参数高效微调 | 冻结基座，只训少量参数 |
| LoRA | 低秩适配 | ΔW = B·A |
| QLoRA | 4-bit 基座 + LoRA | NF4 + 双重量化 + 分页优化器 |
| rank (r) | 低秩矩阵的秩 | 控制表达能力 |
| alpha (α) | LoRA 缩放系数 | 有效缩放 α/r |
| target modules | 加 LoRA 的层 | q/k/v/o/FFN 等 |
| merge | 合并适配器 | W' = W0 + BA |
| adapter | 适配器 | 可指 LoRA 权重或 Adapter 模块 |
| NF4 | 4-bit NormalFloat | 面向正态分布的分位量化 |
| double quantization | 双重量化 | 量化量化常数 |
| paged optimizer | 分页优化器 | 显存不足时换出到 CPU |
| DoRA | 权重分解适配 | 幅度 + 方向分解 |
| IA³ | 激活缩放适配 | 缩放 K/V/FFN 激活 |
| prefix tuning | 前缀微调 | 每层 K/V 前加可训练前缀 |
| prompt tuning | 提示微调 | 输入层加 soft prompt |

# 附录 B：配置速查表

| 场景 | 方法 | 秩/alpha | 目标模块 | 学习率 |
| --- | --- | --- | --- | --- |
| 快速风格适配 | LoRA | r=8, α=16 | q/v | 2e-4 |
| 通用领域适配 | LoRA | r=16, α=32 | all-linear | 2e-4 |
| 复杂任务 | LoRA/DoRA | r=32~64, α=64 | all-linear | 1e-4 |
| 显存受限 | QLoRA | r=16, α=32 | all-linear | 1e-4 |
| 多任务服务 | LoRA | r=8~16 | all-linear | 2e-4 |
| 极少样本 | IA³/Prompt | — | — | 1e-3~1e-2 |

注意：这张表只是起点，不是最优配置。实际项目要在验证集上做消融，并记录数据版本、基座版本和评测口径。

# 附录 C：常见模型的 target_modules

不同模型的线性层命名不同，下面是常见对照。落地前务必用 `named_modules()` 确认。

| 模型家族 | 常见 target_modules |
| --- | --- |
| LLaMA / Mistral / Qwen2 | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj |
| GPT-2 | c_attn, c_proj |
| BERT | query, key, value, dense |
| T5 | q, k, v, o, wi_0, wi_1, wo |
| Falcon | query_key_value, dense, dense_h_to_4h, dense_4h_to_h |
| ChatGLM | query_key_value, dense, dense_h_to_4h, dense_4h_to_h |

检查方法：

```python
for name, module in model.named_modules():
    if isinstance(module, torch.nn.Linear):
        print(name)
```

如果模块名带前缀（如 `model.layers.0.self_attn.q_proj`），PEFT 的后缀匹配通常能处理；不确定时用正则或完整列表。

---

# 参考文献

以下文献用于延伸阅读。文中涉及的具体数字如无特别说明，均为论文报告值或量级示意；不同模型、数据和方法下的结果不可直接横向比较。

1. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
2. Dettmers, T., et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS 2023. arXiv:2305.14314.
3. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
4. Li, X. L., Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
5. Lester, B., et al. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
6. Liu, X., et al. P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks. arXiv:2110.07602, 2021.
7. Liu, H., et al. Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning. NeurIPS 2022. arXiv:2205.05638.
8. Ben Zaken, E., et al. BitFit: Simple Parameter-efficient Fine-tuning for Transformer-based Masked Language-models. ACL 2022. arXiv:2106.10199.
9. Liu, S.-Y., et al. DoRA: Weight-Decomposed Low-Rank Adaptation. ICML 2024. arXiv:2402.09353.
10. Zhang, Q., et al. Adaptive Budget Allocation for Parameter-Efficient Fine-Tuning. ICLR 2023. arXiv:2303.10512.
11. Hayou, S., et al. LoRA+: Efficient Low Rank Adaptation of Large Models. arXiv:2402.12354, 2024.
12. Kalajdzievski, D. A Rank Stabilization Scaling Factor for Fine-Tuning with LoRA. arXiv:2312.03732, 2023.
13. Meng, F., et al. PiSSA: Principal Singular Values and Singular Vectors Adaptation of Large Language Models. NeurIPS 2024. arXiv:2404.02948.
14. Wang, S., et al. LoRA-GA: Low-Rank Adaptation with Gradient Approximation. arXiv:2407.05000, 2024.
15. Kopiczko, D. J., et al. VeRA: Vector-based Random Matrix Adaptation. ICLR 2024. arXiv:2310.11454.
16. Wu, Z., et al. ReFT: Representation Finetuning for Language Models. NeurIPS 2024. arXiv:2404.03592.
17. Aghajanyan, A., et al. Intrinsic Dimensionality Explains the Effectiveness of Language Model Fine-Tuning. ACL 2021. arXiv:2012.13255.
18. Biderman, D., et al. LoRA Learns Less and Forgets Less. TMLR 2024. arXiv:2405.09673.
19. Sheng, Y., et al. S-LoRA: Serving Thousands of Concurrent LoRA Adapters. MLSys 2024. arXiv:2311.03285.
20. Chen, L., et al. Punica: Multi-Tenant LoRA Serving. MLSys 2024. arXiv:2310.18547.
21. Dettmers, T., et al. LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale. NeurIPS 2022. arXiv:2208.07339.
22. Yadav, P., et al. TIES-Merging: Resolving Interference When Merging Models. NeurIPS 2023. arXiv:2306.01708.
23. Yu, L., et al. Language Models are Super Mario: Absorbing Abilities from Homologous Models as a Free Lunch. ICML 2024. arXiv:2311.03099.
24. Zhao, Z., et al. Merging LoRAs like Playing LEGO: Pushing the Modularity of LoRA to Extremes Through Rank-Wise Clustering. ICLR 2025. arXiv:2409.16167.
