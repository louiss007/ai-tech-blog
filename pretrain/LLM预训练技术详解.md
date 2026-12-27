# LLM 预训练：技术、原理、实践与主流开源框架

下面按「训练目标 → 数据 → 架构 → 训练工艺 → 分布式与效率 → 稳定性 → 工程实践 → 框架选型」的顺序，系统梳理一遍。

---

## 一、预训练的本质与原理

### 1. 训练目标

现代 LLM 几乎都是 **decoder-only 自回归模型**，预训练目标是最简单的 **Next-Token Prediction（自回归语言建模）**：

$$
\mathcal{L} = -\sum_{t=1}^{T} \log p_\theta(x_t \mid x_{<t})
$$

也就是交叉熵损失。它隐含地压缩了语料中的统计规律；**"随机性/压缩即智能"** 的视角也由此而来。

相关变体：

- **Causal LM**：GPT / Llama / Qwen / DeepSeek 等主流路线。
- **MLM（掩码语言模型）**：BERT 式，现在主要用于理解类模型或 encoder 部分。
- **Prefix LM / UL2 / T5 式去噪**：少量多任务预训练会用到。
- **MTP（Multi-Token Prediction）**：DeepSeek-V3 等多 token 预测，提升样本效率 + 可用于推理加速（投机解码）。
- **Auxiliary objectives**：如 MoE 负载均衡辅助损失、z-loss。

### 2. Scaling Laws（扩展定律）

- **Kaplan et al. (2020)**：损失与参数量 $N$、数据量 $D$、计算量 $C$ 呈幂律关系。
- **Chinchilla (2022)**：在固定预算下，**参数量与 token 数应约为 1:20**（之后发现可以更偏数据，即 "over-training"，如 Llama 3 用 15T token 训练 8B 模型，牺牲训练效率换推理效率）。
- **推断最优缩放**：如果你要自行设定预算，可以用小模型跑短实验拟合 $L(N, D)$ 曲线，再外推大模型配置（这是 Anthropic/OpenAI 的常规做法）。

### 3. 为什么「架构 + 数据 + 算力」同等重要

经验上 **数据质量 > 模型规模 > 训练技巧**；很多「预训练突破」实际来自数据配比与清洗。

---

## 二、数据工程（Data Pipeline）

预训练效果的上限由数据决定。典型流程：

| 阶段 | 关键操作 |
|---|---|
| **采集** | Common Crawl、网页、代码（GitHub）、书籍、论文、百科、多语种 |
| **抽取/解析** | HTML→文本（trafilatura、resiliparse）、PDF 解析（公式/表格） |
| **语言识别** | fastText / CLD3，按目标语种过滤 |
| **质量过滤** | 启发式（长度、符号比、停用词）+ 模型打分（分类器/困惑度，如 FineWeb-Edu 的 LLM 评分） |
| **去重** | 精确去重（hash）+ 近似去重（MinHash LSH / SimHash），**去重是防记忆和提效的关键** |
| **去污染** | 与评测集做 n-gram 重叠过滤，避免 benchmark 泄漏 |
| **敏感内容** | PII 脱敏、毒性过滤（谨慎，过度会伤能力） |
| **分词** | BPE / SentencePiece / tiktoken，词表 32k–256k；**词表与 tokenizer 必须在预训练前固定** |
| **配比（Data Mixture）** | 代码/数学/多语/网页按比例采样，常用 **DoReMi、小模型配比实验** 搜索权重 |
| **打包（Packing）** | 序列拼接成固定长度，配 attention mask 处理跨样本隔离 |

**关键实践点**：

- **数据版本化与可复现**：记录每批数据的来源与处理哈希。
- **在线/离线 tokenizer**：训练时直接读取预处理好的 token 序列可大幅提速且避免 BPE 成为瓶颈。
- **重复 epoch 有代价**：数据不够时的多轮重复会显著降低新数据效率（"数据枯竭"问题）。
- **课程/阶段式数据**：后期退火（anneal）阶段提高高质量数据/代码/数学占比（Llama 3、Qwen 的做法）。

---

## 三、模型架构（现代 Decoder-only 组件）

以 Llama 系为基线，现代预训练模型常见组件：

1. **归一化**：Pre-Norm 为主，**RMSNorm** 替代 LayerNorm（省算力）；有 QK-Norm 防爆。
2. **激活函数**：**SwiGLU**（门控 MLP），中间维 $8/3 d$ 或 $4d$。
3. **位置编码**：**RoPE** 成为标配，支持外推（YaRN、NTK-aware scaling、位置插值）以扩展上下文。
4. **注意力**：
   - **MHA → GQA / MQA**：KV 头共享，显著减少 KV-Cache 与显存。
   - **MLA（DeepSeek）**：低秩压缩 KV，长上下文推理省显存。
   - **滑动窗口/稀疏注意力**：长序列降低复杂度。
   - **FlashAttention 1/2/3**：IO-aware 精确注意力 kernel，是事实标准（配合 Triton/CUDA）。
5. **MoE（混合专家）**：
   - DeepSeek / Mixtral / Qwen-MoE 路线。
   - 关键点：router（top-k）、**负载均衡损失**、容量因子、专家并行（EP）。
   - 以相同 FLOPs 换更大参数容量，但要面对通信与训练不稳定。
6. **深度/宽度配置**：常见 dim/层数/头数关系；支持 **MuP（Tensor Program / μP）** 实现超参从小模型迁移到大模型。
7. **长上下文**：扩展 RoPE base / 位置插值 + 长文本续训（continued pretraining），配合 Ring Attention / Context Parallel。
8. **Attention 替代方案**：线性注意力、Mamba/SSM（混合架构是趋势），但纯 Transformer 仍是预训练主流。

---

## 四、训练工艺（Training Recipe）

### 1. 初始化与超参

- 初始化：Xavier、缩放初始化；深度大模型需仔细控制残差缩放（如 `1/sqrt(2L)`）。
- 学习率：**Warmup + Cosine/Linear decay**；峰值 LR 与模型宽度相关（μP 可迁移）。
- 优化器：**AdamW**（默认），β₂=0.95，weight decay 分参数组（norm/bias 不衰减）；显存吃紧用 **Adafactor / Lion / 8-bit Adam / 分布式分片优化器**。
- 梯度裁剪：全局 L2 norm 1.0 左右。
- Batch size：从小起步或大 batch 配合 warmup；有 **critical batch size** 概念。

### 2. 精度与数值

- **BF16** 为主（动态范围大，比 FP16 稳），权重复制一份 FP32 master weights。
- **FP8**（DeepSeek-V3、H100）配合细粒度量化与 scaling 已可大规模使用。
- 损失计算在 FP32。

### 3. 训练阶段设计

```text
Pretraining (主体) → Continued Pretraining (长上下文/领域) → Mid-training
→ SFT (指令微调) → RLHF/DPO/RL → 蒸馏/量化部署
```

预训练本身也常分期：早期宽数据、后期退火提高高质量配比 + 降 LR。

### 4. 评估与监控

- 持续跟踪 train/validation loss、梯度范数、**loss spike**、吞吐（tokens/s、MFU）。
- 下游评测（MMLU、GSM8K、HumanEval、C-Eval 等）阶段性跑，警惕污染。
- **Checkpoint 策略**：定期 + 熔断；保存可恢复的完整状态（模型、优化器、数据位置、随机数状态）。

---

## 五、分布式训练与并行策略

大模型预训练必须做**分布式并行**，核心思想是沿不同维度切分：

| 并行方式 | 切分对象 | 说明 |
|---|---|---|
| **数据并行 DP** | 数据 batch | 梯度 all-reduce；大模型用 **ZeRO / FSDP** 分片参数/梯度/优化器状态 |
| **张量并行 TP** | 单层矩阵 | 层内切分，通信频繁，需高速互联（NVLink），通常 ≤ 8 卡一组 |
| **流水线并行 PP** | 层 | 层间切分，micro-batch + 调度（1F1B、interleaved）；要处理气泡 |
| **序列/上下文并行 SP/CP** | 序列维 | 长上下文训练，Ring Attention 等 |
| **专家并行 EP** | MoE 专家 | MoE 专用，配合 all-to-all 通信 |
| **卸载 Offloading** | 显存→CPU/NVMe | 显存不够时用，代价是带宽 |

**3D 并行** = TP × PP × DP；MoE 再加入 EP。选型原则：

- 单机内用 TP（带宽高）；
- 跨机用 PP / DP / FSDP；
- 通信量大的是 TP > EP > SP > PP > DP。

**ZeRO 三阶段**：

1. 切分优化器状态
2. 切分梯度
3. 切分参数

配合 FSDP（PyTorch 原生等价物）可省大量显存。

**MFU（Model FLOPs Utilization）** 是衡量训练效率的关键指标，成熟大模型训练常做到 30%–50%+。

---

## 六、系统效率优化手段

- **算子层**：FlashAttention、fused layernorm/rope/optimizer、triton kernel、cuBLAS/cuDNN 调优。
- **显存层**：**激活重计算（activation checkpointing）**、ZeRO-Offload、CPU offload、梯度累积。
- **通信层**：梯度压缩、**overlap 通信与计算**（异步 all-reduce、融合 all-to-all）、NCCL 拓扑与 NVLink/RDMA 利用。
- **精度层**：BF16/FP8、混合精度、量化通信。
- **数据层**：预 tokenized 数据直接 mmap 读取、DataLoader 异步预取、避免 CPU 瓶颈。
- **调度层**：弹性训练、容错恢复（节点故障是常态）、自动并行策略（Megatron 的 auto-config、torchtitan 的 DeviceMesh）。

---

## 七、训练稳定性（实战重点）

1. **Loss spike / 崩溃**：常见于 LR 过大、数据脏、FP16 溢出；应对：降低 LR、梯度裁剪、回滚 checkpoint、跳过坏 batch。
2. **z-loss / logit soft-capping**：稳定输出层（PaLM 等）。
3. **QK-Norm**：防止注意力 logits 爆炸（ViT-22B、Gemma 等）。
4. **MoE 负载均衡**：aux loss / aux-free bias 调节（DeepSeek-V3）。
5. **数值监控**：梯度范数、激活分位数、每层 norm 增长。
6. **随机种子与确定性**：记录并行切分对数值的影响（TP 改变会带来微小数值差异）。

---

## 八、主流开源训练框架

| 框架 | 现属/来源 | 特点与适用场景 |
|---|---|---|
| **Megatron-LM / Megatron-Core** | NVIDIA | 业界 TP/PP/SP/EP 事实标准，性能最强，常与其他框架组合；MoE、FP8、长上下文支持好。可独立用 `megatron-core` |
| **Megatron-DeepSpeed** | NVIDIA + Microsoft | 结合两者：Megatron 并行 + DeepSpeed ZeRO/offload，曾是 Bloom/LLaMA 等路线 |
| **DeepSpeed** | Microsoft | ZeRO 全套、offload、推理/训练一体化，易用，生态广 |
| **PyTorch FSDP / TorchTitan** | Meta / PyTorch | FSDP2 原生分片，TorchTitan 提供参考「预训练大模型」最佳实践（含 3D 并行、Meta 设备化） |
| **NeMo / NeMo Framework** | NVIDIA | 基于 Megatron 的企业级封装，和 NeMo-Run/Guardrails 配套 |
| **Colossal-AI** | 社区 | ZeRO、并行策略齐全，中文社区活跃 |
| **MaxText** | Google | 基于 **JAX** 的高性能 LLM 训练参考实现，TPU/GPU 均可 |
| **Mosaic Composer / MPT** | Databricks | 研究友好、恢复与 checkpoint 机制好，易读 |
| **Nanotron** | Hugging Face | 极简、教学友好的 3D 并行实现，适合入门读懂原理 |
| **LitGPT** | Lightning AI | 单文件模型实现 + 训练配置，适合学习与中小规模 |
| **LLaMA-Factory / OpenRLHF / trl / verl** | 社区 | 偏 **微调/对齐/RL**，预训练主体通常不用，但接续训练常用 |
| **Liger-Kernel / Unsloth** | 社区 | kernel 级加速，多用于微调，部分优化可用于预训练 |
| **TinyLlama / llama2.c / nanoGPT** | 教学 | 从零理解预训练全流程的最佳起点 |

**选型建议**：

- **追求极致性能、超大集群**：Megatron-Core（+ NeMo 或自研调度）+ FP8。
- **想快速跑通、生态成熟**：DeepSpeed ZeRO / FSDP2。
- **TPU 或 JAX 栈**：MaxText / Pax。
- **学习原理**：nanoGPT → Nanotron → Megatron。

---

## 九、预训练实践清单（Checklist）

1. **先拟合 Scaling Law**：小模型跑 10–20 个点，外推大模型 LR/批次/token 数。
2. **固定 tokenizer 与数据配比，版本化数据**。
3. **小规模验证 pipeline**：100M 级模型单机跑通，再过 1B 多机，最后放大。
4. **从头到尾监控**：loss、grad norm、MFU、显存、通信、数据摄入速率。
5. **稳定性预案**：checkpoint 高频保存 + 自动回滚 + 跳过异常 batch。
6. **算力/显存估算**：
   - 显存 ≈ 参数 ×（2 字节 BF16）+ 优化器状态（Adam 约 8–16 字节/参）+ 激活 + 梯度；
   - 计算量 ≈ $6ND$（$N$ 参数、$D$ token）。
7. **成本估算**：以 A100/H100 小时数 × MFU 折算，训练 token 数按目标能力选定（对 7B–70B 常用 1T–15T token）。
8. **预留退火/续训预算**，不要在末期临时改架构。

---

## 十、一句话总结

> **预训练 = 在正确配比的高质量数据上，用稳定的自回归目标和现代 Transformer 组件，配合 3D/ZeRO 并行与 kernel 级优化，按 Scaling Law 选定的规模与超参，长时间稳定地跑完数十万亿 token。**

如果你有具体目标（例如「想在 8×H100 上预训练一个 7B 模型」或「想读懂 DeepSeek-V3 的训练配方」），我可以给出更贴近的配置、显存/吞吐估算和框架脚手架方案。
