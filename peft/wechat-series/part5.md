# PEFT 微调（五）：Adapter、Prefix、DoRA 怎么选？

> 没有全能方法，只有不同的交换
>
> 适合读者：要在多个 PEFT 方法之间做选型的工程师

LoRA 不是唯一选择。

Adapter、Prefix Tuning、Prompt Tuning、IA3、BitFit、DoRA 各有各的假设。

理解它们“改哪里”，比记住参数比例更重要。

可以用一句话概括：Adapter 加模块，Prefix/Prompt 加提示，IA3 加缩放，BitFit 加 bias，DoRA 分解权重。

## 01 | 五种交换

**Adapter**：在 Transformer 子层后插入瓶颈 MLP。

```text
h' = h + W_up·act(W_down·h)
```

参数量约 2%–4%，效果稳定，但推理有串行延迟。

瓶颈维度 m 通常远小于 d。它把信息先压到低维，再升回去，用少量参数学习任务特定的变换。

**Prefix Tuning**：在每层注意力的 K/V 前拼一段可训练前缀。

参数量约 0.1%，占用上下文长度，优化不稳定。

Prefix 不改变权重，而是改变注意力看到的上下文。它的代价是占用序列长度，而且训练对初始化比较敏感。

**Prompt Tuning**：只在输入 embedding 加 soft prompt。

参数量 <0.01%，模型越大效果越好，小模型上明显不如 LoRA。

Prompt Tuning 只在输入层加 soft prompt，不碰每一层。它的效果和模型规模强相关：模型越大，越接近全量微调。

**IA³**：用三个向量缩放 K、V、FFN 激活。

参数量约 0.01%，可合并，推理开销极小，但表达能力有限。

IA³ 的参数量比 LoRA 还少一个数量级，适合少样本和参数预算极紧的场景；复杂任务上上限不如 LoRA。

**BitFit**：只训练 bias。

参数量约 0.08%，实现最简单，大模型上通常落后 LoRA。

BitFit 很适合做快速基线：如果只训 bias 就能达到可接受效果，说明任务与预训练分布很接近。

**DoRA**：把权重分解为幅度和方向。

方向用 LoRA 学，幅度单独学。低秩下明显优于 LoRA，但训练稍慢。

DoRA 的公式可以写成：

```text
W' = m · (W0 + B·A) / ||W0 + B·A||
```

m 是幅度向量，分母是按列归一化。方向用 LoRA 学，幅度单独学。

![其他 PEFT 方法，各自改哪里](images/fig12-other-methods.png)

*图 1：Adapter 改结构，Prefix 改上下文，IA3 改激活。*

## 02 | 变体速览

LoRA 本身也在演进：

| 方法 | 核心 | 特点 |
|---|---|---|
| AdaLoRA | 动态分配秩 | 自动，较复杂 |
| rsLoRA | α/√r 缩放 | 高秩更稳定 |
| LoRA+ | A/B 不同学习率 | 收敛更好 |
| PiSSA | SVD 主成分初始化 | 收敛更快 |
| VeRA | 共享随机矩阵 | 参数极少 |
| LoHa/LoKr | Hadamard/Kronecker 积 | 结构化低秩 |

选择变体时，先问三个问题：显存够不够、低秩效果够不够、要不要合并。答案不同，选型就不同。

这些方法大多是在 LoRA 的秩、初始化、缩放、结构上做改进。

先把 LoRA 跑明白，再看它们会容易很多。

## 03 | 横向对比

| 方法 | 可训练参数 | 推理开销 |
|---|---|---|
| Full FT | 100% | 无 |
| LoRA | 0.1%–1% | 无（可合并） |
| QLoRA | 0.1%–1% | 合并后无 |
| Adapter | 2%–4% | 有串行层 |
| Prefix | 约 0.1% | 占上下文 |
| Prompt | <0.01% | 占上下文 |
| IA³ | 约 0.01% | 极小 |
| BitFit | 约 0.08% | 无 |
| DoRA | 同 LoRA | 无（可合并） |

效果不能只看参数：

- LoRA 在通用领域适配最稳；
- DoRA 在低秩下更强；
- Adapter 在多任务融合里有积累；
- Prefix/Prompt 对规模敏感；
- IA³/BitFit 适合极省参数或快速基线。

参数少不等于效果好，也不等于推理便宜。Adapter 参数多但有串行延迟，Prefix 参数少但占上下文，LoRA 参数中等但可合并。

## 04 | 选型决策

先看显存，再看任务，最后看服务形态。

![PEFT 选型决策树](images/fig13-decision-tree.png)

*图 2：先看显存，再看任务，最后看服务形态。*

**显存够 BF16 LoRA**：

- 通用领域适配：LoRA + 全线性层 + r=16；
- 低秩效果不够：DoRA 或增大秩；
- 多任务：适配器池 + 多 LoRA 服务。

**显存不够**：

- 选 QLoRA；
- 质量不够：换更大模型或全量；
- 太慢：减序列、换 BF16。

**极少样本**：

- 试 IA³、Prompt Tuning、BitFit；
- 复杂任务还是先用小秩 LoRA 做基线。

**新语言/新知识**：

- 高秩 LoRA + 全线性层；
- 必要时训练 embedding/lm_head；
- 数据足够时，全量仍是上限最高。

一个实用原则：先用 LoRA 建立基线，再针对瓶颈换方法。不要一开始就上最复杂的方法。

## 05 | 成本要算三本账

选型不能只看“能不能跑”，还要看训练、存储、推理。

![成本要算三本账](images/fig14-cost-model.png)

*图 3：训练、存储、推理，省的不是同一件事。*

**训练成本**：GPU 小时 × 单价。QLoRA 可能更慢，要看单位任务成本。

**存储成本**：全量 14GB/任务，LoRA 约 80MB/任务，基座只存一份。

**推理成本**：

- 合并部署延迟最低，但每任务一份权重；
- 热插拔省存储，但有切换开销；
- 多 LoRA 批处理吞吐高，适合多租户。

一个常见误区是“PEFT 一定降低推理成本”。

如果每个任务都单独部署基座 + 适配器，显存并不会比合并后省。

真正的节省来自共享基座和多适配器批处理。

把三本账加起来，才是单位任务成本。只看单卡显存，很容易选出“训练便宜、推理很贵”的方案。

## 06 | 什么时候不该用 PEFT

以下场景，PEFT 可能不是最优解：

- 大规模分布迁移：新语言、新模态、新领域；
- 继续预训练：需要注入大量新知识；
- 架构改动：新增模块、改注意力或位置编码；
- 极高精度要求：量化或低秩误差不可接受；
- 数据量极大：全量成本被摊薄，效果上限更高。

如果任务需要改变模型的结构或推理方式，PEFT 的“冻结基座”前提就不成立了。这时候应该考虑全量微调、继续预训练或换模型。

PEFT 是“在约束下逼近全量”的工具，不是“替代全量”的银弹。

下一篇，落到 7B 实战：配置、评估、排错和避坑。

*下一篇：7B 模型实战、评估与避坑*

## 参考文献

1. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
2. Li, X. L., Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
3. Lester, B., et al. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
4. Liu, H., et al. Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning. NeurIPS 2022. arXiv:2205.05638.
5. Ben Zaken, E., et al. BitFit: Simple Parameter-efficient Fine-tuning for Transformer-based Masked Language-models. ACL 2022. arXiv:2106.10199.
6. Liu, S.-Y., et al. DoRA: Weight-Decomposed Low-Rank Adaptation. ICML 2024. arXiv:2402.09353.
7. Zhang, Q., et al. Adaptive Budget Allocation for Parameter-Efficient Fine-Tuning. ICLR 2023. arXiv:2303.10512.
8. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
