# DeepSeek-V3 论文精读：671B 参数、37B 激活与 278.8 万 GPU 小时

> 逐节拆解 2024 年 12 月的《DeepSeek-V3 Technical Report》
>
> 适合读者：想搞清 671B/37B 的 MoE 账本、想知道 aux-loss-free 和 MTP 到底改了什么、想理解 2.788M GPU 小时与 557.6 万美元这些数字口径的读者

2024 年 12 月 27 日，DeepSeek-AI 把 DeepSeek-V3 的技术报告挂上 arXiv（2412.19437），2025 年 2 月更新到 v2。距离 DeepSeek-V2 过去七个月，距离 DeepSeek-R1 的正式报告只差一个月。V3 没有换掉 V2 的骨架：仍然是 Transformer，仍然是 MLA + DeepSeekMoE，仍然用 YaRN 扩上下文，仍然用 GRPO 做 RL。它真正做的，是在同一套骨架上把规模、目标函数和训练工程同时往前推了一大步。

论文的主线不是“671B 有多大”，而是**“671B 怎么才训得起”**。总参数 671B、每 token 激活 37B，容量/算力比约 18.1×；预训练 14.8T token，每 1T token 只需 180K H800 GPU 小时，整个预训练 2.664M GPU 小时；加上上下文扩展 119K、后训练 5K，全流程 2.788M GPU 小时，按每 GPU 小时 2 美元算约 557.6 万美元。论文把这套账拆成三层：架构上沿用 MLA 和 DeepSeekMoE，目标上加了 aux-loss-free 负载均衡和多 token 预测（MTP），工程上用 DualPipe 和 FP8 把通信与精度成本压下去。

结果按论文的口径是：基座是“当时最强的开源基座”，代码和数学尤其突出；Chat 版在一系列标准基准和开放式评测上“与 GPT-4o、Claude-3.5-Sonnet 可比”。但“可比”不是“全面超过”：SimpleQA 的事实知识、GPQA 的博士级科学题、SWE-bench 的软件工程，V3 仍落后于最强的闭源模型。这些差距在正文里会逐项拆。

这篇精读按论文结构走：先看全貌和参数账，再拆 MLA 的缓存、aux-loss-free 的 bias、MTP 的第二个 token，然后拆 DualPipe、FP8、部署和硬件建议，接着看预训练、长上下文、基座评测、成本、SFT、RL、Chat 评测，最后看局限、后视镜与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeek-V3 Technical Report |
| 作者 | DeepSeek-AI |
| 发表 | 2024 年 12 月 27 日首次挂出，2025 年 2 月更新到 v2；arXiv:2412.19437 |
| 总参数 / 激活参数 | 671B / 37B，比值约 18.1× |
| 层数 / 隐藏维 | 61 层 / 7,168 |
| 注意力 | MLA：128 头 × 128 维；KV 压缩维 512；Query 压缩维 1,536；解耦 RoPE 每头 64 维 |
| FFN | 前 3 层稠密；其余 58 层 MoE：1 个共享专家 + 256 个路由专家，每 token 激活 8 个路由专家，专家中间维 2,048 |
| 词表 / 预训练 | 128K BBPE；14.8T token；最大序列长度 4K |
| 上下文 | 预训练 4K，YaRN 两阶段扩到 32K、128K |
| 训练目标 | 下一 token 预测 + MTP（D = 1，额外预测 1 个 token） |
| 负载均衡 | aux-loss-free bias + 极小的序列级辅助损失（α = 0.0001） |
| 对齐 | SFT 150 万条、2 epoch；GRPO；从 R1 系列蒸馏推理数据 |
| 训练设施 | 2,048 张 H800；16 路流水并行、64 路专家并行、ZeRO-1；不用张量并行；DualPipe；FP8 |
| 关键数字 | 2.788M H800 GPU 小时；约 557.6 万美元；MMLU 88.5；MATH-500 90.2；AIME 39.2 |

论文的一句话结论是：

**DeepSeek-V3 在 V2 的 MLA + DeepSeekMoE 骨架上，用 aux-loss-free 负载均衡、多 token 预测、DualPipe 和 FP8 训练，把 671B 总参数、37B 激活的 MoE 训到了 2.788M H800 GPU 小时；基座是当时最强的开源基座，Chat 版在多数标准基准上进入第一梯队，但事实知识和软件工程仍有明确短板。**

四个必须记住的数字，以及它们各自的尺子：

- **671B / 37B**：总参数 / 每 token 激活参数。671B 是存储和专家并行的账，37B 是每 token 的矩阵乘账；两者不能互换，也不能把 37B 当成显存占用；
- **14.8T**：预训练 token 数。这是数据账，不是参数账；V3 的训练 token 是 V2 的 1.83 倍，模型总参数是 V2 的 2.84 倍；
- **2.788M**：全流程 H800 GPU 小时，其中预训练 2.664M、上下文扩展 119K、后训练 5K。按 2 美元/GPU 小时折合约 557.6 万美元；这个数字不含此前的架构、算法、数据研究和消融实验，也不含数据管线、人工标注、集群空闲与故障；
- **88.5 / 90.2 / 51.6 / 42.0**：Chat 版的 MMLU / MATH-500 / Codeforces 百分位 / SWE-bench Verified。前三个是 V3 的强项，SWE 是它明确落后 Claude-3.5-Sonnet（50.8）的格子。

![DeepSeek-V3 的三本账](images/fig01-overview.png)

*图 1：V3 的三本账。容量账看 671B/37B，训练账看 14.8T token 与 2.788M GPU 小时，效果账看基座与 Chat 的分项成绩；三本账要分开读。*

## 01 | 全貌：V3 改了什么，没改什么

V3 的基本结构仍然是 Transformer：每个 block 一个注意力模块加一个 FFN。和 V2 相比，未变的部分很多：

- 注意力仍然是 **MLA**，头数与压缩维照搬：128 头 × 128 维，KV 压缩维 512，Query 压缩维 1,536，解耦 RoPE 每头 64 维；
- FFN 仍然是 **DeepSeekMoE**：细粒度专家 + 共享专家，路由专家按 token 稀疏激活；
- 长上下文仍然用 **YaRN**，只作用在解耦的共享键上；
- 对齐仍然用 **GRPO**，仍然从 SFT 模型初始化奖励模型；
- 预训练序列长度仍然是 **4K**，长上下文靠后训练扩展。

变的部分集中在五处：

1. **规模**：61 层、隐藏维 7,168，总参数 671B，激活 37B；
2. **MoE 配置**：前 3 层稠密（V2 是第 1 层稠密）；每层 1 个共享专家 + 256 个路由专家（V2 是 2 + 160）；每 token 激活 8 个路由专家（V2 是 6）；专家中间维 2,048（V2 是 1,536）；
3. **路由打分**：从 softmax 改成 sigmoid，并在选中的专家之间做归一化；
4. **负载均衡**：从“三个辅助损失”改成“aux-loss-free 的 bias 调整 + 一个极小的序列级辅助损失”；
5. **训练目标与工程**：加入 MTP（D = 1）；用 DualPipe 做流水并行；用 FP8 混合精度训练；不做 token dropping。

这些改动可以概括成一句话：**V3 不是在 V2 之外另起炉灶，而是在 V2 的蓝图上继续施工，把“能训”变成“训得起、训得稳、训得强”。**

| 项目 | DeepSeek-V2 | DeepSeek-V3 |
|---|---|---|
| 总参数 / 激活参数 | 236B / 21B | 671B / 37B |
| 层数 / 隐藏维 | 60 / 5,120 | 61 / 7,168 |
| 稠密层 | 第 1 层 | 前 3 层 |
| 共享专家 / 路由专家 | 2 / 160 | 1 / 256 |
| 每 token 激活路由专家 | 6 | 8 |
| 专家中间维 | 1,536 | 2,048 |
| 路由打分 | Softmax | Sigmoid + 选中归一化 |
| 负载均衡 | 专家级 + 设备级 + 通信级三个辅助损失 | aux-loss-free bias + 序列级辅助损失 |
| 训练目标 | 下一 token 预测 | 下一 token 预测 + MTP（D = 1） |
| 预训练 token | 8.1T | 14.8T |
| 预训练精度 | BF16 | FP8 混合精度 |
| 流水并行 | 16 路零气泡流水 | DualPipe（16 路流水） |
| 训练 GPU 小时 | 未给全流程口径 | 2.788M（预训练 2.664M） |

*V2 的配置来自 DeepSeek-V2 报告；V3 的配置来自本报告 §2.1、§4.2。两代的训练成本口径不同，不能直接相减。*

这里有一个容易被忽略的继承关系：V3 的 MLA 和 DeepSeekMoE 不是“又一次创新”，而是“已经被 V2 验证过的结构”。论文把创新点放在负载均衡、MTP、FP8 和 DualPipe 上，这个选择本身就说明：**V3 的重点不在结构创新，而在训练系统。**

## 02 | 参数账：671B 装在哪里

先按公开配置粗算一遍参数分布。单个专家的参数量是：

- 3 × 7,168 × 2,048 ≈ 44.0M。

每层 1 个共享 + 256 个路由，共 257 个专家：

- 257 × 44.0M ≈ 11.32B / 层；
- 58 个 MoE 层 ≈ 656.5B。

MLA 每层约 187M，61 层约 11.4B；前 3 层稠密 FFN 每层约 396M，合计约 1.19B；词嵌入和输出头各约 0.93B。加起来约 670.9B，和论文的 671B 对得上。

| 项目 | 粗算 | 说明 |
|---|---|---|
| 单个专家 | 3 × 7,168 × 2,048 ≈ 44.0M | SwiGLU 的三个矩阵 |
| 每层专家 | 257 × 44.0M ≈ 11.32B | 1 共享 + 256 路由 |
| 58 层专家 | 58 × 11.32B ≈ 656.5B | 占总参数约 98% |
| MLA（61 层） | 61 × 187M ≈ 11.4B | 约占 1.7% |
| 前 3 层稠密 FFN | 3 × 396M ≈ 1.19B | 约占 0.2% |
| 词嵌入 + 输出头 | 2 × 0.93B ≈ 1.85B | 128K 词表 × 7,168 |
| 总参数 | 约 670.9B | 论文口径 671B |
| 激活专家 | 9 × 44.0M × 58 ≈ 23.0B | 8 路由 + 1 共享 |
| 激活注意力 | 约 11.4B | 61 层全部经过 |
| 激活稠密 FFN | 约 1.19B | 前 3 层 |
| 激活合计 | 约 37.4B | 论文口径 37B |

这张表说明三件事。

第一，**V3 的容量几乎全在专家里**。656.5B / 671B ≈ 97.9%，比 V2 的 95% 还高。注意力只占 1.7%，稠密 FFN 和嵌入加起来不到 0.5%。MoE 的“容量杠杆”在 V3 上被拉到了 671 / 37 ≈ 18.1×，V2 是 11.2×。

第二，**37B 激活里，专家占 62%，注意力占 31%**。23.0B 专家 + 11.4B 注意力 + 1.2B 稠密 FFN，再加上嵌入/输出头，约 37.4B。V2 的 21B 激活里，注意力约 9B，接近一半；V3 把注意力的绝对容量也放大了，但因为专家放得更多，注意力占比反而降到三成左右。

第三，**MoE 省的是每 token 的矩阵乘，不省存储和通信**。671B 参数在 FP8 下约 671GB，BF16 下约 1.34TB；推理时仍然要把这些参数放进显存/主机内存，训练时仍然要做 64 路专家并行的 all-to-all。18.1× 是“容量/算力”的杠杆，不是“显存/算力”的杠杆。

![MoE 的预算表](images/fig02-moe.png)

*图 2：671B 的预算表。58 个 MoE 层，每层 1 个共享专家常亮、256 个路由专家里选 8 个；专家占总参数约 98%，激活约 37B，容量/算力比约 18.1×。*

## 03 | MLA：V3 原样继承的缓存账

V3 没有改 MLA，但 MLA 仍然是理解 V3 推理成本的前提。它的核心是一个低秩联合压缩：不分别缓存 K 和 V，而是先把它们压成一个共享的潜向量 c^KV，需要时再上投影回 K、V。

公式和 V2 一样：

- c_t^KV = W^DKV · h_t，c_t^KV ∈ R^{d_c}；
- k_t^C = W^UK · c_t^KV；
- v_t^C = W^UV · c_t^KV；
- k_t^R = RoPE(W^KR · h_t)；
- k_t,i = [k_t,i^C ; k_t^R]。

V3 的配置是 d_c = 512、d_h^R = 64、n_h = 128、d_h = 128、61 层。所以每 token 每层只需要缓存：

- 512 + 64 = 576 个元素；
- 61 层共 35,136 个元素。

对比同配置的 MHA：

- MHA 每 token 每层 2 × 128 × 128 = 32,768 个元素；
- 61 层共 1,998,848 个元素；
- MLA 是 MHA 的 576 / 32,768 ≈ 1.76%，结构上缩减约 98.2%。

| 项目 | MHA | MLA（V3） |
|---|---|---|
| 每 token 每层缓存元素 | 2 × 128 × 128 = 32,768 | 512 + 64 = 576 |
| 61 层缓存元素 | 1,998,848 | 35,136 |
| 相对 MHA | 100% | 约 1.76% |
| 128K 序列 FP16 缓存 | 约 524GB | 约 9.2GB |
| 128K 序列 FP8 缓存 | 约 262GB | 约 4.6GB |

*128K = 131,072 token；FP16/BF16 每元素 2 字节，FP8 每元素 1 字节。这里只算 KV cache，不含权重和激活。*

这张账还可以换个算法。MLA 的缓存量 (d_c + d_h^R) × l = 576 × 61 = 35,136，等价于 GQA 的 2 × n_g × d_h × l 在 n_g ≈ 2.25 时的量。所以论文在 V2 里说它“等于只有 2.25 组的 GQA”，但质量比 MHA 更强。2.25 不是整数，这也说明 MLA 不是 GQA 的某种分组，而是一个独立的压缩结构。

对 V3 来说，MLA 的意义有两层。第一，**它让 128K 上下文的 KV cache 从同配置 MHA 的 524GB（FP16）降到 MLA 的 9.2GB（FP16），FP8 下进一步降到 4.6GB**，这是 V3 能在 320 卡上做解码部署的结构性前提。第二，**它把注意力的参数压到 11.4B**，在 37B 激活里只占三成；如果没有 MLA，V3 的注意力参数会大得多，37B 的激活预算就不够分给专家。

需要克制的一点：论文没有在 V3 上重新做 MLA vs MHA 的消融。MLA 的“质量不降”证据来自 V2 的 16B/250B 两组实验，V3 是直接继承。这个继承是合理的，但读者不能把 V2 的消融结论当成 V3 终态的严格证明。

## 04 | 负载均衡：从“三个辅助损失”到“一个 bias”

MoE 的路由是学出来的，学出来的路由会偷懒：少数专家吃掉大部分 token，其余专家得不到训练，这叫路由坍缩；专家分布在不同卡上时，负载不均还会直接变成计算瓶颈。V2 用三个辅助损失分别管专家级、设备级、通信级均衡，系数分别是 0.003、0.05、0.02。

这套方法有效，但有一个副作用：**辅助损失越强，路由越均衡，模型性能越容易受伤**。V2 的调参哲学是“专家级约束只用来防坍缩，设备级和通信级可以放心加大”，但到了 V3 的 256 个路由专家，辅助损失的取舍更难：专家越多，均衡约束对路由语义的干扰越大。

V3 的做法是 aux-loss-free（无辅助损失）负载均衡。具体来说：

- 给每个专家一个 bias 项 b_i；
- 路由时用 s_i,t + b_i 做 top-K 选择；
- **bias 只用于路由，不用于门控值**；门控值仍然来自原始的 s_i,t；
- 每个训练 step 结束后，统计整个 batch 的专家负载：过载的专家 b_i 减 γ，欠载的专家 b_i 加 γ；
- γ 叫 bias update speed，V3 取 0.001，前 14.3T token 使用，最后 500B token 设为 0。

这个设计的巧妙之处在于：**bias 只改变“谁被选中”，不改变“选中后给多少权重”**。所以它不会像辅助损失那样，通过梯度直接扭曲路由的打分函数；它只是在路由门口做一点动态的“交通调度”。

V3 还保留了一个极小的序列级辅助损失，α = 0.0001，目的不是全局均衡，而是防止单条序列内部出现极端不平衡。论文说这个值“极小”，只是为了兜底。

| 指标 | 小模型 aux-loss | 小模型 aux-free | 大模型 aux-loss | 大模型 aux-free |
|---|---|---|---|---|
| 激活 / 总参数 | 2.4B / 15.7B | 2.4B / 15.7B | 20.9B / 228.7B | 20.9B / 228.7B |
| 训练 token | 1.33T | 1.33T | 578B | 578B |
| Pile-test BPB | 0.727 | **0.724** | 0.656 | **0.652** |
| BBH | 37.3 | **39.3** | 66.7 | **67.9** |
| MMLU | 51.0 | **51.8** | **68.3** | 67.2 |
| DROP | 38.1 | **39.0** | 67.1 | 67.1 |
| TriviaQA | 58.3 | **58.5** | 66.7 | **67.7** |
| NQ | 23.2 | **23.4** | 27.1 | **28.1** |
| HumanEval | 22.0 | **22.6** | 40.2 | **46.3** |
| MBPP | **36.6** | 35.8 | 59.2 | **61.2** |
| GSM8K | 27.1 | **29.6** | 70.7 | **74.5** |
| MATH | 10.9 | **11.1** | 37.2 | **39.6** |

*小模型 15.7B/1.33T，大模型 228.7B/578B；两组都保持训练数据和其他架构不变，只改负载均衡策略。NQ = NaturalQuestions。*

这张表要分三层读。

第一层，**aux-free 在多数格子里更好，但不是全面更好**。小模型的 MBPP 低 0.8 分，大模型的 MMLU 低 1.1 分；大模型的 DROP 打平。论文的结论是“on most of the evaluation benchmarks”，不是“all”。

第二层，**真正的变量不是“有没有辅助损失”，而是“均衡的范围”**。论文在 §4.5.3 里补了一组 1B/3B 的实验：序列级辅助损失的验证 loss 是 2.258（1B）、2.085（3B）；aux-free 是 2.253、2.080；batch 级辅助损失也是 2.253、2.080。也就是说，**aux-free 和 batch-wise 辅助损失几乎等价**，它们都比 sequence-wise 好。aux-free 只是实现 batch-wise 均衡的一种更干净的方式。

第三层，**batch-wise 均衡给专家更多专业化空间**。序列级损失要求每条序列内部都均衡，等于强迫每个 token 的专家选择在序列内部分散；batch 级只要求整个 batch 均衡，专家可以按领域分化。论文在 Pile 的三个领域（Wikipedia、Github、DM Mathematics）上记录了专家负载，aux-free 模型的专家专业化更明显（Figure 9、Appendix C）。

这组证据比“aux-free 涨点”更有价值：它解释了为什么涨点——**不是 bias 本身有魔法，而是它把均衡约束从“每条序列”放宽到“每个 batch”，让专家可以学得更专。**

需要保留的疑问：

- γ 的调度是经验性的：前 14.3T 用 0.001，最后 500B 设为 0；论文没有给 γ 的敏感性分析；
- 消融只做了 15.7B 和 228.7B 两个规模，没有在 671B 终态上做 aux-loss vs aux-free 的对照；
- 大模型 MMLU 低 1.1 分，说明“多数更好”不等于“每个能力都更好”；
- bias 只影响路由、不影响门控，这个设计很干净，但它是否能完全替代辅助损失，论文只用“most benchmarks”来表述，没有给训练稳定性的长程数据。

## 05 | MTP：一次预测两个 token

MTP（Multi-Token Prediction）是 V3 的第二个新训练目标。它的动机很直接：标准的下一 token 预测，每个位置只给一个监督信号；如果让每个位置同时预测未来多个 token，训练信号会更密，模型也可能提前规划表示。

V3 的 MTP 不是“并行加几个独立的输出头”，而是**串行预测，并保留完整的因果链**。具体实现是 D = 1，即除了下一个 token，再预测一个额外的 token。第 k 个 MTP 模块包含：

- 共享的词嵌入层 Emb(·)；
- 共享的输出头 OutHead(·)；
- 一个 Transformer block TRM_k(·)；
- 一个投影矩阵 M_k ∈ R^{d × 2d}。

对第 i 个输入 token，在第 k 个预测深度，先把上一层的表示 h_i^{k-1} 和第 i+k 个 token 的嵌入拼接，再投影：

- h'^k_i = M_k [RMSNorm(h_i^{k-1}) ; RMSNorm(Emb(t_{i+k}))]；
- h^k_{1:T-k} = TRM_k(h'^k_{1:T-k})；
- P^k_{i+k+1} = OutHead(h^k_i)。

当 k = 1 时，h_i^0 就是主模型的表示。每个 MTP 模块的嵌入层和输出头都与主模型共享；TRM_k 是独立的。训练损失是每个深度的交叉熵的平均，再乘一个权重 λ：

- L_MTP = (λ / D) · Σ_{k=1}^{D} L_MTP^k。

V3 取 D = 1，λ 在前 10T token 为 0.3，后 4.8T token 为 0.1。

推理时，MTP 模块可以直接丢掉，主模型独立运行，推理成本不变。这是 MTP 最舒服的地方：**训练时多一个头，推理时不加钱**。它还可以反过来用于投机解码（speculative decoding）：用 MTP 模块预测第二个 token，再用主模型验证。论文报告第二个 token 的接受率在 85%–90% 之间，解码速度提升 1.8× TPS。

| 指标 | 小模型 baseline | 小模型 + MTP | 大模型 baseline | 大模型 + MTP |
|---|---|---|---|---|
| 激活 / 总参数 | 2.4B / 15.7B | 2.4B / 15.7B | 20.9B / 228.7B | 20.9B / 228.7B |
| 训练 token | 1.33T | 1.33T | 540B | 540B |
| Pile-test BPB | 0.729 | 0.729 | 0.658 | **0.657** |
| BBH | 39.0 | **41.4** | 70.0 | **70.7** |
| MMLU | 50.0 | **53.3** | **67.5** | 66.6 |
| DROP | 39.2 | **41.3** | 68.5 | **70.6** |
| TriviaQA | 56.9 | **57.7** | 67.0 | **67.3** |
| NQ | **22.7** | 22.3 | 27.2 | **28.5** |
| HumanEval | 20.7 | **26.8** | 44.5 | **53.7** |
| MBPP | 35.8 | **36.8** | 61.6 | **62.2** |
| GSM8K | 25.4 | **31.4** | 72.3 | **74.0** |
| MATH | 10.7 | **12.6** | 38.6 | **39.8** |

*小模型 15.7B/1.33T，大模型 228.7B/540B；推理时丢掉 MTP 模块，两个对照的推理成本完全相同。NQ = NaturalQuestions。*

这张表的读法和 aux-free 类似：**多数更好，但不是每个格子都更好**。小模型的 NQ 低 0.4，大模型的 MMLU 低 0.9；Pile BPB 基本打平。提升最大的是代码和数学：小模型 HumanEval +6.1、GSM8K +6.0；大模型 HumanEval +9.2、GSM8K +1.7。论文的结论是“consistently enhances the model performance on most benchmarks”，这个措辞是准确的。

MTP 的收益可以拆成两层：

- **训练信号更密**：每个位置多一个监督 token，等价于在同样的 token 数下多了一份梯度；对代码和数学这种“下一步很关键”的任务，收益最明显；
- **表示提前规划**：模型在预测当前 token 时，要顺带考虑下一个 token，表示里会多一层“未来”的信息；这可能解释 BBH、DROP 这类多步推理任务的提升。

需要保留的疑问：

- D = 1 是论文的选择，更深的 MTP（D = 2、3）没有做消融；论文引用 Gloeckle et al. 的并行 MTP，但自己的串行实现只验证了 D = 1；
- λ 的调度（0.3 → 0.1）是经验性的，没有敏感性分析；
- 接受率 85%–90% 是“各种生成主题”的平均，论文没有给分主题的分布；投机解码的实际加速还取决于验证成本和 batch 结构；
- MTP 在推理时被丢掉，所以它不改变“37B 激活”的口径；但训练时的额外算力是否计入 2.788M GPU 小时，论文没有单独拆。

## 06 | DualPipe：把 all-to-all 藏进计算

V3 的训练系统是整篇报告最“工程”的部分。先看并行策略：

- 2,048 张 H800，每节点 8 张，节点内 NVLink/NVSwitch，节点间 InfiniBand；
- **16 路流水并行（PP）**；
- **64 路专家并行（EP）**，跨 8 个节点；
- **ZeRO-1 数据并行（DP）**；
- **不用张量并行（TP）**。

不用 TP 是一个很直接的选择：V3 的激活参数只有 37B，MLA 又做了低秩压缩和重计算，单层激活显存可控；省下 TP 的通信开销，比多切一刀更划算。这和 V2 的思路一致。

问题在专家并行。64 路 EP 跨 8 个节点，每个 token 要发往多个节点上的专家，all-to-all 的通信量和计算量之比大约是 **1:1**。如果串行执行，GPU 有一半时间在等通信。DualPipe 就是为这件事设计的。

DualPipe 的关键做法是：

1. 把每个 chunk 拆成四个组件：**attention、all-to-all dispatch、MLP、all-to-all combine**；
2. 反向 chunk 再拆成 **backward for input** 和 **backward for weights** 两部分（类似 ZeroBubble）；
3. 再加上 **PP 通信**组件；
4. 对一对前向/反向 chunk，重新排列这些组件，并手动调整 GPU SM 在通信与计算之间的分配比例；
5. 用**双向流水调度**：从流水线两端同时喂 micro-batch，让前向和反向的通信/计算互相覆盖。

结果是 all-to-all 和 PP 通信都可以被“完全隐藏”在计算里。论文给了一张 8 个 PP rank、20 个 micro-batch 的调度图（Figure 5），以及一个气泡对比表：

| 方法 | 气泡 | 参数内存 | 激活内存 |
|---|---|---|---|
| 1F1B | (PP − 1)(F + B) | 1× | PP |
| ZB1P | (PP − 1)(F + B − 2W) | 1× | PP |
| DualPipe | (PP/2 − 1)(F&B + B − 3W) | 2× | PP + 1 |

*F 是一个前向 chunk 的时间，B 是一个完整反向 chunk 的时间，W 是 backward-for-weights chunk 的时间，F&B 是两个互相重叠的前向/反向 chunk 的时间。*

DualPipe 的代价也很清楚：

- **参数内存 2×**：需要保留两份模型参数；论文说因为 EP 很大，这个开销不显著；
- **激活内存 PP + 1**：比 1F1B/ZB1P 多一份；
- **实现复杂**：需要精细的 SM 分配和双向调度，不是改一个开关就能用。

通信本身也做了深度优化：

- 跨节点用 IB，节点内用 NVLink；NVLink 带宽 160 GB/s，约是 IB（50 GB/s）的 3.2 倍；
- 每个 token 最多发往 **4 个节点**（M = 4），先通过 IB 发到目标节点上相同 in-node index 的 GPU，再用 NVLink 转发到具体专家；
- 这样每个 token 平均每个节点选 3.2 个专家；虽然 V3 实际只选 8 个路由专家，但通信成本允许把它扩展到最多 13 个（4 节点 × 3.2）；
- 只用 **20 个 SM**（H800 共 132 个）就能跑满 IB 和 NVLink 带宽；20 个 SM 分成 10 个通信通道，用 warp specialization 处理 IB 发送、IB→NVLink 转发、NVLink 接收等任务；
- 用定制 PTX 指令和自动调整的 chunk size，减少 L2 cache 占用和对其他 SM 的干扰。

内存方面还有三个技巧：

- **重计算 RMSNorm 和 MLA 上投影**：反向时重算，不持久化保存激活；
- **EMA 放 CPU**：参数指数移动平均存在 CPU 内存，每个 step 后异步更新，不占 GPU 显存；
- **共享嵌入和输出头**：DualPipe 把最浅层（含嵌入）和最深层的 PP rank 放在一起，MTP 模块和主模型可以物理共享嵌入/输出头的参数与梯度。

![DualPipe 与 FP8](images/fig03-pipeline.png)

*图 3：左边是 DualPipe 的双向流水调度，把 attention、dispatch、MLP、combine 与 PP 通信重新排列；右边是 FP8 混合精度的分层策略，GEMM 走 FP8，敏感算子保持 BF16/FP32。*

## 07 | FP8：第一次在 671B 上跑通

FP8 训练是 V3 的另一个核心贡献。论文的原话是“for the first time, validate its effectiveness on an extremely large-scale model”。这句话有两个限定：一是“FP8 混合精度”，不是所有算子都用 FP8；二是“extremely large-scale”，不是说此前没有人做过 FP8 训练。

V3 的混合精度框架是：

- **大部分 GEMM 用 FP8**：Linear 的 Fprop、Dgrad、Wgrad 三个 GEMM 都走 FP8，输出可以是 BF16 或 FP32；理论上比 BF16 快一倍；
- **敏感算子保持原精度**：嵌入、输出头、MoE 门控、归一化、注意力，仍然用 BF16 或 FP32；
- **高精度状态**：主权重、权重梯度用 FP32；AdamW 的一阶/二阶矩用 BF16，不观察到性能退化。

FP8 的难点是动态范围小，激活/权重/梯度里的 outlier 很容易让量化失真。V3 用了四个手段：

1. **细粒度量化**：激活按 1×128 的 tile 分组缩放（每个 token 每 128 个通道一个 scale）；权重按 128×128 的 block 分组缩放（每 128 个输入通道 × 128 个输出通道一个 scale）。这比 per-tensor 缩放更能容纳 outlier；
2. **提高累加精度**：Hopper 的 Tensor Core 在 FP8 GEMM 里只保留约 14 bit 的累加精度；V3 每累加 Nc = 128 个元素（4 个 WGMMA），就把部分结果搬到 CUDA Core 的 FP32 寄存器里做全精度累加。论文举了一个例子：两个随机矩阵 K = 4096 的 GEMM，如果不做这个提升，最大相对误差接近 2%；
3. **Mantissa over exponents**：所有张量都用 E4M3（4 bit 指数、3 bit 尾数），而不是 Fprop 用 E4M3、Dgrad/Wgrad 用 E5M2 的混合方案；论文说细粒度缩放让 E4M3 的动态范围够用；
4. **在线量化**：每个 1×128 激活 tile 或 128×128 权重 block 在线计算最大绝对值，直接得到 scale，不依赖历史迭代的延迟量化。

低精度存储和通信也做了配套：

- **优化器状态**：一阶/二阶矩用 BF16，主权重和梯度仍用 FP32；
- **激活缓存**：Linear 反向的激活用 FP8；注意力之后那个 Linear 的输入对精度敏感，单独用 E5M6，并且 scale 取 2 的整数次幂；MoE 里 SwiGLU 的输入缓存 FP8，反向重算输出；
- **通信**：MoE 上投影前的激活量化成 FP8 再 dispatch；下投影前的激活梯度也量化成 FP8；combine 仍用 BF16，保住关键路径的精度。

| 组件 | 精度 | 说明 |
|---|---|---|
| Linear 的三个 GEMM | FP8 | Fprop、Dgrad、Wgrad；输出 BF16/FP32 |
| 嵌入、输出头 | BF16/FP32 | 对精度敏感 |
| MoE 门控 | BF16/FP32 | 路由打分不能低精度 |
| 归一化、注意力 | BF16/FP32 | 稳定训练 |
| 主权重、权重梯度 | FP32 | 数值稳定 |
| AdamW 一阶/二阶矩 | BF16 | 不观察到性能退化 |
| 注意力后 Linear 的输入 | E5M6 | 单独的低精度格式，scale 为 2 的幂 |
| MoE dispatch 激活 | FP8 | 降低通信量 |
| MoE combine | BF16 | 关键路径保精度 |

论文在两个规模上验证了 FP8：约 16B/1.33T 和约 230B/0.9T，相对 loss 误差始终低于 **0.25%**，在训练随机性可接受的范围内。Appendix B.2 还给了一个反例：如果把 Dgrad 的激活梯度也按 128×128 block 做量化，16B 模型训练到约 300B token 时会发散；论文猜测原因是激活梯度在 token 之间高度不平衡，存在 token-correlated outlier，block-wise 量化管不住。所以 V3 对激活用 1×128 tile，对权重用 128×128 block，不是随便选的。

FP8 的工程边界也要看清：

- 这套 recipe 高度依赖 Hopper 的硬件特性：14 bit 累加、没有原生细粒度量化、Tensor Core 和 CUDA Core 之间的数据搬运；
- 论文在 §3.5.2 给硬件厂商提了四条建议：提高 Tensor Core 的 FP8 累加精度、原生支持 tile/block-wise 量化、支持在线量化（把 FP8 cast 和 TMA 融合）、支持转置 GEMM 的直接读取；
- 换句话说，V3 的 FP8 不是“换个 dtype”那么简单，它是一套算法-框架-硬件协同设计；换到别的 GPU，收益和稳定性都要重新验证。

## 08 | 部署：预填充 32 卡，解码 320 卡

V3 的推理部署把预填充（prefilling）和解码（decoding）分开，两段的并行策略不同。

**预填充阶段**：

- 最小部署单元：4 个节点、32 张 GPU；
- 注意力：TP4 + 序列并行（SP），再加 DP8；TP 只有 4，限制 TP 通信开销；
- MoE：EP32，保证每个专家处理足够大的 batch；
- 稠密 MLP：TP1，省 TP 通信；
- all-to-all：先 IB 跨节点，再 NVLink 节点内转发；
- **冗余专家**：把高负载专家复制一份，冗余部署；每 10 分钟根据在线统计调整一次；V3 在预填充阶段设了 32 个冗余专家，每张 GPU 除了原本的 8 个专家，再托管 1 个冗余专家；
- 同时处理两个计算量相近的 micro-batch，让一个 micro-batch 的 attention/MoE 与另一个的 dispatch/combine 重叠。

**解码阶段**：

- 最小部署单元：40 个节点、320 张 GPU；
- 注意力：TP4 + SP，加 DP80；
- MoE：EP320，每张 GPU 只托管 1 个专家；64 张 GPU 负责冗余专家和共享专家；
- **共享专家被当成路由专家**：每个 token 在解码时选 9 个专家（8 路由 + 1 共享），共享专家被视为“永远被选中的高负载专家”；
- all-to-all：dispatch/combine 用 IB 点对点直传，降低延迟；用 IBGDA 进一步压延迟；
- 解码阶段每个专家的 batch 通常不超过 256 个 token，瓶颈是显存访问而不是计算；MoE 只需要加载一个专家的参数，显存访问开销很小，所以可以只分一小部分 SM 给 dispatch+MoE+combine，把更多 SM 留给 attention；
- 也在探索两个 micro-batch 的重叠：一个的 attention 与另一个的 dispatch+MoE+combine 重叠。

这套部署的代价是**最小部署单元很大**：预填充 32 卡，解码 320 卡。论文在 §6 的局限里明确承认：“recommended deployment unit for DeepSeek-V3 is relatively large, which might pose a burden for small-sized teams.” 这是 671B 总参数的必然结果：权重在 FP8 下约 671GB，而 V3 的解码部署选择 EP320、每卡一个专家，所以最小单元是 320 卡。论文说端到端生成速度是 V2 的 2 倍以上，但仍有提升空间。

## 09 | 硬件建议：把通信从 SM 手里拿走

§3.5 是这篇报告里比较少见的一节：它直接给 AI 硬件厂商提建议。核心观点是：**当前 GPU 用 SM 做通信，是对计算资源的浪费。**

V3 在 H800 上分配了 20 个 SM（共 132 个）做 all-to-all，负责：

- IB 和 NVLink 域之间的数据转发；
- RDMA buffer 与输入/输出 buffer 之间的搬运；
- all-to-all combine 的 reduce；
- 跨 IB/NVLink 的细粒度内存布局管理。

这些任务占用了宝贵的 SM，而 Tensor Core 在通信时完全闲置。论文希望未来的硬件能把通信 offload 到 GPU 协处理器或网络协处理器（类似 NVIDIA SHARP），并且从计算单元的角度统一 IB（scale-out）和 NVLink（scale-up）网络，让计算单元用简单的 read/write/multicast/reduce 原语就能跨整个 IB-NVLink 域通信。

计算硬件方面，论文提了四条：

1. **更高的 FP8 GEMM 累加精度**：Hopper 的 Tensor Core 只保留 14 bit，V3 用 CUDA Core 的 FP32 累加来补，这只是妥协；未来芯片应该原生支持更高精度；
2. **原生 tile/block-wise 量化**：当前 GPU 只支持 per-tensor 量化；V3 每 128 个元素就要把部分结果从 Tensor Core 搬到 CUDA Core 做 scale 和累加，频繁的数据搬运限制了效率；未来 Tensor Core 应该能直接接收 scale，做 group scaling 的 MMA；
3. **在线量化**：当前要先从 HBM 读 128 个 BF16 激活，量化成 FP8 写回 HBM，再读出来做 MMA；未来应该把 FP8 cast 和 TMA 融合，在 global memory → shared memory 的传输中完成量化；
4. **转置 GEMM**：当前把转置和 GEMM 融合很麻烦；未来应该支持从 shared memory 直接转置读取，减少量化 workflow 的来回搬运。

这一节的价值不在于“建议是否会被采纳”，而在于它把 V3 的训练效率拆到了硬件层：**2.788M GPU 小时的背后，不只有算法，还有一套对 GPU 通信和数值格式的深度适配。**

## 10 | 预训练：14.8T token 与一套保守超参

**数据。** V3 的预训练语料 14.8T token，相比 V2 做了四处调整：

- 提高数学和编程样本的比例；
- 扩大语言覆盖，不再只关心中英文；
- 优化数据管线，在保持多样性的同时减少冗余；
- 采用 document packing 保证数据完整性，但**不做跨样本的 attention masking**。

最后一条值得注意：document packing 把多篇文档拼进一个序列，如果不做跨样本 mask，不同文档的 token 会互相可见。论文引用了 Ding et al. 的“fewer truncations”方法，认为这样能保持数据完整性；但这也意味着模型会在训练中看到跨文档的注意力，和推理时的单文档输入不完全一致。论文没有量化这个差异的影响。

V3 还用了 FIM（Fill-in-Middle）策略，比例 0.1，格式是 PSM：

- `<|fim_begin|> f_pre <|fim_hole|> f_suf <|fim_end|> f_middle <|eos_token|>`。

分词器是 128K 的 Byte-level BPE，预分词器和训练数据都针对多语言压缩效率做了调整；新分词器引入了“标点 + 换行”的组合 token，但这也带来了 token boundary bias：当多行 prompt 没有结尾换行时，模型可能被这个组合 token 影响，few-shot 评测尤其明显。V3 的缓解办法是训练时随机拆分一部分这种组合 token。

**超参。** V3 的超参表如下：

| 项目 | 设置 |
|---|---|
| 层数 / 隐藏维 | 61 / 7,168 |
| MLA | 128 头 × 128 维；d_c = 512；d_c' = 1,536；d_h^R = 64 |
| 稠密层 | 前 3 层 |
| MoE | 1 共享 + 256 路由；专家中间维 2,048；每 token 激活 8 个路由 |
| 路由 | sigmoid 打分；node-limited M = 4；不丢 token |
| MTP | D = 1；λ = 0.3（前 10T）、0.1（后 4.8T） |
| 优化器 | AdamW，β₁ = 0.9，β₂ = 0.95，weight decay 0.1 |
| 学习率 | 最大 2.2e-4；前 2K 步线性 warmup；恒定到 10T token；4.3T token 内余弦降到 2.2e-5 |
| 最后 500B token | 前 333B 保持 2.2e-5；后 167B 降到 7.3e-6 |
| batch | 前 469B token 从 3,072 逐步升到 15,360；之后保持 15,360 |
| 序列长度 | 4K |
| 训练 token | 14.8T |
| 梯度裁剪 | 1.0 |
| 负载均衡 | γ = 0.001（前 14.3T）、0（后 500B）；α = 0.0001 |

**稳定性。** 论文给了一个很硬的结论：整个训练过程没有遇到不可恢复的 loss spike，也没有回滚。对 14.8T token 的 MoE 训练，这句话本身就是重要信息；但论文没有给主训练的 loss 曲线、梯度范数、路由熵、专家利用率这些细节，读者无法判断这套配置对稳定性有多敏感。

## 11 | 长上下文：4K → 32K → 128K

V3 的预训练序列长度是 4K，长上下文是后训练扩出来的。做法和 V2 类似：

- 用 YaRN 做上下文扩展；
- 只作用在解耦的共享键 k_t^R 上；
- 两阶段，每阶段 1,000 步：先 4K → 32K，再 32K → 128K；
- YaRN 参数：scale s = 40，α = 1，β = 32；长度缩放因子 √t = 0.1 ln s + 1（注意 V2 是 0.0707 ln s + 1，V3 改成了 0.1）；
- 第一阶段序列长度 32K，batch 1,920；第二阶段 128K，batch 480；
- 两阶段学习率都是 7.3e-6，和预训练最后阶段一致。

论文用 NIAH（Needle In A Haystack）验证：在 2K 到 128K 的所有长度、不同文档深度上，V3 都能检索到“针”。Figure 8 是一张全绿的图，说明 128K 的检索能力成立。

Chat 阶段还有几个长上下文基准：

- **DROP**（3-shot F1）91.6，是所有对比模型里最高的；
- **LongBench v2** 48.7，略高于 GPT-4o 的 48.1；
- **FRAMES**（10 万 token 上下文问答）73.3，低于 GPT-4o 的 80.5，但高于其他模型。

边界也要说清楚：NIAH 只测“能不能在长文里找到一句话”，不测多跳推理、摘要、跨段落一致性；LongBench v2 和 FRAMES 是更好的补充，但论文没有给 128K 上的系统性压力测试（比如 RULER、Lost in the Middle）。所以“支持 128K”可以放心引用，“128K 上各项能力都好”则不能从这篇论文推出来。

## 12 | 基座评测：一张表里的四个对手

论文用内部评测框架，把 V3-Base 与 DeepSeek-V2-Base、Qwen2.5 72B Base、LLaMA-3.1 405B Base 放在同一套设置下比较。论文特别说明：由于评测框架在过去几个月有变化，V2-Base 的分数和之前报告略有差异；差距不超过 0.3 视为同档。

| 指标 | V2-Base | Qwen2.5 72B | LLaMA-3.1 405B | V3-Base |
|---|---|---|---|---|
| 架构 | MoE | 稠密 | 稠密 | MoE |
| 激活 / 总参数 | 21B / 236B | 72B / 72B | 405B / 405B | **37B / 671B** |
| Pile-test BPB | 0.606 | 0.638 | **0.542** | 0.548 |
| BBH | 78.8 | 79.8 | 82.9 | **87.5** |
| MMLU | 78.4 | 85.0 | 84.4 | **87.1** |
| MMLU-Redux | 75.6 | 83.2 | 81.3 | **86.2** |
| MMLU-Pro | 51.4 | 58.3 | 52.8 | **64.4** |
| DROP | 80.4 | 80.6 | 86.0 | **89.0** |
| ARC-Easy | 97.6 | 98.4 | 98.4 | **98.9** |
| ARC-Challenge | 92.2 | 94.5 | **95.3** | **95.3** |
| HellaSwag | 87.1 | 84.8 | **89.2** | 88.9 |
| PIQA | 83.9 | 82.6 | **85.9** | 84.7 |
| WinoGrande | 86.3 | 82.3 | **85.2** | 84.9 |
| RACE-Middle | 73.1 | 68.1 | **74.2** | 67.1 |
| RACE-High | 52.6 | 50.3 | **56.8** | 51.3 |
| TriviaQA | 80.0 | 71.9 | 82.7 | **82.9** |
| NQ | 38.6 | 33.2 | **41.5** | 40.0 |
| AGIEval | 57.5 | 75.8 | 60.6 | **79.6** |
| HumanEval | 43.3 | 53.0 | 54.9 | **65.2** |
| MBPP | 65.0 | 72.6 | 68.4 | **75.4** |
| LCB-Base | 11.6 | 12.9 | 15.5 | **19.4** |
| CRUX-I | 52.5 | 59.1 | 58.5 | **67.3** |
| CRUX-O | 49.8 | 59.9 | 59.9 | **69.8** |
| GSM8K | 81.6 | 88.3 | 83.5 | **89.3** |
| MATH | 43.4 | 54.4 | 49.0 | **61.6** |
| MGSM | 63.6 | 76.2 | 69.9 | **79.8** |
| CMath | 78.7 | 84.5 | 77.3 | **90.7** |
| CLUEWSC | 82.0 | 82.5 | **83.0** | 82.7 |
| C-Eval | 81.4 | 89.2 | 72.5 | **90.1** |
| CMMLU | 84.0 | **89.5** | 73.7 | 88.8 |
| CMRC | 77.4 | 75.8 | 76.0 | **76.3** |
| C3 | 77.4 | 76.7 | **79.7** | 78.6 |
| CCPM | **93.0** | 88.5 | 78.6 | 92.0 |
| MMMLU-non-English | 64.0 | 74.8 | 73.8 | **79.4** |

*V2-Base = DeepSeek-V2-Base；Qwen2.5 72B = Qwen2.5 72B Base；LLaMA-3.1 405B = LLaMA-3.1 405B Base；NQ = NaturalQuestions；LCB-Base = LiveCodeBench-Base；CRUX-I/O = CRUXEval-I/O。所有模型在内部框架同一设置下评测。*

这张表要分四组读。

**第一组：对 V2-Base。** V3 在大多数指标上领先：MMLU 87.1 对 78.4（+8.7），MMLU-Pro 64.4 对 51.4（+13.0），MATH 61.6 对 43.4（+18.2），HumanEval 65.2 对 43.3（+21.9），C-Eval 90.1 对 81.4（+8.7）。但并非全面领先：WinoGrande 84.9 对 86.3、RACE-Middle 67.1 对 73.1、RACE-High 51.3 对 52.6、CMRC 76.3 对 77.4、CCPM 92.0 对 93.0，V2 反而更高。这是“同门对比”：架构换代、参数放大、数据增加三件事一起发生，不能把提升单独归给某一个改动。

**第二组：对 Qwen2.5 72B。** V3 用一半的激活参数（37B 对 72B）在多数指标上领先：MMLU 87.1 对 85.0，MMLU-Pro 64.4 对 58.3，MATH 61.6 对 54.4，HumanEval 65.2 对 53.0，C-Eval 90.1 对 89.2。Qwen 在 CMMLU 上略高（89.5 对 88.8，差距 0.7），在 RACE-Middle 上也略高（68.1 对 67.1）；CMRC、C3 则是 V3 略高。Qwen2.5 是中文强模型，V3 在中文选择题上已经追平或反超，这是 V3 相对 V2 的一个明显进步。

**第三组：对 LLaMA-3.1 405B。** 这是最需要克制的一组。V3 用 37B 激活打 405B 稠密，在多数指标上领先：BBH 87.5 对 82.9，MMLU 87.1 对 84.4，MMLU-Pro 64.4 对 52.8，DROP 89.0 对 86.0，AGIEval 79.6 对 60.6，HumanEval 65.2 对 54.9，MATH 61.6 对 49.0。但 LLaMA 在英文语言理解上仍有一批格子领先：HellaSwag 89.2 对 88.9（差距 0.3，同档），PIQA 85.9 对 84.7，WinoGrande 85.2 对 84.9（同档），RACE-Middle 74.2 对 67.1（差 7.1），RACE-High 56.8 对 51.3（差 5.5），NaturalQuestions 41.5 对 40.0，C3 79.7 对 78.6，CLUEWSC 83.0 对 82.7（同档）。Pile BPB 也是 LLaMA 更好（0.542 对 0.548）。RACE 是差距最大的一组，论文没有解释原因；一个合理的猜测是 V3 的英文阅读数据配比不如 LLaMA，但论文没有给数据配比，不能当成结论。

**第四组：看绝对水平。** V3 的强项集中在代码、数学、多语言和中文：HumanEval 65.2、MATH 61.6、CMath 90.7、MMMLU 79.4、C-Eval 90.1。弱项集中在英文阅读理解（RACE）、部分英文常识（PIQA、HellaSwag 同档）、以及中文文化题（CCPM 92.0 低于 V2 的 93.0）。这和张表“最强开源基座”的整体定位不矛盾，但说明它不是每个格子都第一。

## 13 | 训练成本：2.788M GPU 小时怎么花

论文给了一张非常具体的成本表：

| 阶段 | H800 GPU 小时 | 美元（按 2 美元/GPU 小时） |
|---|---|---|
| 预训练 | 2,664K | $5.328M |
| 上下文扩展 | 119K | $0.238M |
| 后训练 | 5K | $0.01M |
| 合计 | **2,788K** | **$5.576M** |

*Table 1；论文假设 H800 的租用价格是 2 美元/GPU 小时。*

几个可以自己验算的关系：

- 14.8T token × 180K GPU 小时 / 1T token = 2.664M GPU 小时；
- 2.664M / 2,048 张 GPU ≈ 1,301 小时 ≈ 54 天，和论文“pre-training 在两个月内完成”对得上；
- 每 1T token 180K GPU 小时，在 2,048 张 GPU 上约 3.7 天；
- 2.788M × $2 = $5.576M。

这些数字的边界必须说清楚：

- **只算官方训练**：不含此前的架构、算法、数据研究和消融实验；论文原话是“excluding the costs associated with prior research and ablation experiments on architectures, algorithms, or data”；
- **只算 GPU 小时**：不含数据管线、人工标注、集群空闲、故障恢复、电力等；
- **2 美元/GPU 小时是假设**：真实租金随地区、合同、集群规模变化；
- **不是端到端 TCO**：557.6 万美元是“训练算力的租用等价”，不是“做出 V3 的全部成本”；
- **不能和 V2 直接相减**：V2 的 42.5% 是“每 T token 相对 DeepSeek 67B 的 GPU 小时节省”，V3 的 180K/T 是另一个模型、另一套数据、另一套并行策略下的数字。

一个有意思的对比：V2 每 T token 172.8K GPU 小时，V3 是 180K，只高了约 4%；但 V3 的总参数是 V2 的 2.84 倍，激活是 1.76 倍，训练 token 是 1.83 倍。**换句话说，V3 用几乎相同的每 token 训练成本，装下了近三倍的参数和近两倍的数据。** 这是 MLA + MoE + FP8 + DualPipe 协同设计的结果，也是这篇报告最想讲的“经济性”。

![成本账与成绩单](images/fig04-ledger.png)

*图 4：2.788M GPU 小时由预训练 2.664M、上下文扩展 119K、后训练 5K 组成；按 2 美元/GPU 小时约 557.6 万美元。旁边的成绩单说明这笔钱买到了什么，但两组数字不能互相换算。*

## 14 | SFT：150 万条与 R1 蒸馏

V3 的 SFT 数据是 150 万条，覆盖多个领域，每个领域用不同的数据构造方法。最重要的一块是**推理数据**，来自内部 DeepSeek-R1 模型。

R1 生成的数据准确率高，但有问题：过度思考（overthinking）、格式差、长度过长。V3 的目标是“既要 R1 的准确率，又要常规数据的清晰简洁”。做法是：

1. 先针对代码、数学、通用推理等领域，各训一个专家模型（SFT + RL）；
2. 用专家模型做数据生成器，为每个实例生成两种 SFT 样本：
   - `<problem, original response>`：问题和原始回答；
   - `<system prompt, problem, R1 response>`：系统提示 + 问题 + R1 回答；
3. 系统提示里加入引导模型“反思和验证”的指令；
4. RL 阶段用高温采样，让模型把 R1 的模式和原始数据的风格融合；几百步 RL 后，中间模型学会带上 R1 的推理模式；
5. RL 结束后做拒绝采样（rejection sampling），用专家模型生成最终的高质量 SFT 数据。

非推理数据（创意写作、角色扮演、简单问答）用 DeepSeek-V2.5 生成，再请人工标注者核对准确性。

SFT 设置：

- 在 V3-Base 上微调 2 个 epoch；
- 余弦学习率，从 5e-6 降到 1e-6；
- 每条序列由多个样本 pack 成，但用 sample masking 保证样本之间互相不可见。

R1 蒸馏的收益，论文用 V2.5 做了一个干净的消融：

| 模型 | LiveCodeBench-CoT Pass@1 | 平均长度 | MATH-500 Pass@1 | 平均长度 |
|---|---|---|---|---|
| DeepSeek-V2.5 baseline | 31.1 | 718 | 74.6 | 769 |
| DeepSeek-V2.5 + R1 Distill | **37.4** | 783 | **83.2** | 1,510 |

*Table 9；评测设置与 Chat 表一致。*

这张表说明两件事：

第一，**蒸馏确实涨点**：LiveCodeBench-CoT +6.3，MATH-500 +8.6。对非 o1-like 模型，这是很大的提升。

第二，**涨点是有代价的**：MATH-500 的平均长度从 769 涨到 1,510，几乎翻倍；LiveCodeBench 的长度只涨了 9%。论文说他们在“准确率和计算效率”之间做了权衡，为 V3 选了最优设置。这个细节很重要：**R1 蒸馏不是免费的午餐，它把“会做”换成了“想得更久”。** 对延迟敏感的产品，这个代价可能比分数更重要。

## 15 | RL：规则奖励、模型奖励与 GRPO

V3 的 RL 用两种奖励模型：

- **规则奖励（rule-based RM）**：能用手写规则验证的题，比如数学题要求把最终答案放在指定格式（如 boxed），LeetCode 题用编译器跑测试用例。规则奖励的可靠性高，不容易被模型“钻空子”；
- **模型奖励（model-based RM）**：没有确定答案的题，用奖励模型判断回答是否匹配预期；创意写作这类没有标准答案的题，奖励模型根据问题和回答给反馈。奖励模型从 V3 的 SFT checkpoint 初始化；为了降低 reward hacking，偏好数据不仅给最终奖励，还包含通向奖励的思维链（CoT）。

优化算法是 GRPO（Group Relative Policy Optimization），和 V2 一样：

- 对每个问题 q，从旧策略采样一组输出 {o_1, …, o_G}；
- 优势 A_i = (r_i − mean(r)) / std(r)，用组内奖励的均值和标准差做 baseline；
- 最大化 clipped ratio × A_i，再减去 KL(π_θ || π_ref) 的惩罚；
- 不需要和策略模型一样大的 critic，省显存和训练成本。

RL 的 prompt 覆盖代码、数学、写作、角色扮演、问答等多个领域。论文说这不仅让模型更符合人类偏好，也能提升基准成绩，尤其是在 SFT 数据有限的场景。

对于更通用的开放式场景，V3 还用了 **self-rewarding / constitutional AI** 的思路：用 V3 自己的投票评估结果作为反馈源，再辅以额外的 constitution 输入，让模型朝着 constitution 的方向优化。论文认为“LLM 作为反馈源，把非结构化信息转成奖励”是一个重要的范式。

边界：

- 论文没有给 GRPO 的 G、ε、β、KL 系数、batch size、训练步数；
- 奖励模型的规模、数据量、训练细节也没有展开；
- 规则奖励和模型奖励的配比、各领域的 prompt 数量没有给；
- self-rewarding 的效果只有定性描述和 RewardBench 的间接证据，没有单独的消融。

对想做 RL 的团队，这篇论文给的是方向，不是配方。

## 16 | Chat 评测：和 GPT-4o/Claude 的六个格子

Chat 版的对比对象包括 DeepSeek-V2-0506、DeepSeek-V2.5-0905、Qwen2.5 72B Instruct、LLaMA-3.1 405B Instruct、Claude-3.5-Sonnet-1022、GPT-4o-0513。所有模型输出限制在 8K token；样本少于 1,000 的基准用不同温度多次测试，取稳健结果。

| 指标 | V2 | V2.5 | Qwen 72B | LLaMA 405B | Claude | GPT-4o | V3 |
|---|---|---|---|---|---|---|---|
| MMLU | 78.2 | 80.6 | 85.3 | 88.6 | 88.3 | 87.2 | **88.5** |
| MMLU-Redux | 77.9 | 80.3 | 85.6 | 86.2 | 88.9 | 88.0 | **89.1** |
| MMLU-Pro | 58.5 | 66.2 | 71.6 | 73.3 | **78.0** | 72.6 | 75.9 |
| DROP | 83.0 | 87.8 | 76.7 | 88.7 | 88.3 | 83.7 | **91.6** |
| IF-Eval | 57.7 | 80.6 | 84.1 | 86.0 | **86.5** | 84.3 | 86.1 |
| GPQA-D | 35.3 | 41.3 | 49.0 | 51.1 | **65.0** | 49.9 | 59.1 |
| SimpleQA | 9.0 | 10.2 | 9.1 | 17.1 | 28.4 | **38.2** | 24.9 |
| FRAMES | 66.9 | 65.4 | 69.8 | 70.0 | 72.5 | **80.5** | 73.3 |
| LongBench v2 | 31.6 | 35.4 | 39.4 | 36.1 | 41.0 | 48.1 | **48.7** |
| HumanEval | 69.3 | 77.4 | 77.3 | 77.2 | 81.7 | 80.5 | **82.6** |
| LCB-CoT | 18.8 | 29.2 | 31.1 | 28.4 | 36.3 | 33.4 | **40.5** |
| LCB | 20.3 | 28.4 | 28.7 | 30.1 | 32.8 | 34.2 | **37.6** |
| Codeforces | 17.5 | 35.6 | 24.8 | 25.3 | 20.3 | 23.6 | **51.6** |
| SWE | - | 22.6 | 23.8 | 24.5 | **50.8** | 38.8 | 42.0 |
| Aider-Edit | 60.3 | 71.6 | 65.4 | 63.9 | **84.2** | 72.9 | 79.7 |
| Aider-Poly | - | 18.2 | 7.6 | 5.8 | 45.3 | 16.0 | **49.6** |
| AIME 2024 | 4.6 | 16.7 | 23.3 | 23.3 | 16.0 | 9.3 | **39.2** |
| MATH-500 | 56.3 | 74.7 | 80.0 | 73.8 | 78.3 | 74.6 | **90.2** |
| CNMO 2024 | 2.8 | 10.8 | 15.9 | 6.8 | 13.1 | 10.8 | **43.2** |
| CLUEWSC | 89.9 | 90.4 | **91.4** | 84.7 | 85.4 | 87.9 | 90.9 |
| C-Eval | 78.6 | 79.5 | 86.1 | 61.5 | 76.7 | 76.0 | **86.5** |
| C-SimpleQA | 48.5 | 54.1 | 48.4 | 50.4 | 51.3 | 59.3 | **64.8** |

*V2 = DeepSeek-V2-0506；V2.5 = DeepSeek-V2.5-0905；Qwen 72B = Qwen2.5 72B Instruct；LLaMA 405B = LLaMA-3.1 405B Instruct；Claude = Claude-3.5-Sonnet-1022；GPT-4o = GPT-4o-0513；LCB = LiveCodeBench；SWE = SWE-bench Verified；GPQA-D = GPQA-Diamond；HumanEval = HumanEval-Mul（8 种语言）；Aider-Poly = Aider-Polyglot。*

这张表可以按六组读。

**第一组：知识类（MMLU、MMLU-Redux、MMLU-Pro、GPQA）。** V3 的 MMLU 88.5，与 LLaMA-3.1 405B 的 88.6 同档（差 0.1）；MMLU-Redux 89.1 是所有模型里最高的；MMLU-Pro 75.9，低于 Claude 的 78.0，高于 GPT-4o 的 72.6；GPQA 59.1，低于 Claude 的 65.0，但高于 GPT-4o 的 49.9 和其他开源模型。结论是：**通用知识和考试型知识进入第一梯队，博士级科学题仍是 Claude 更强。**

**第二组：事实知识（SimpleQA、C-SimpleQA）。** 这是 V3 最明显的短板：SimpleQA 24.9，远低于 GPT-4o 的 38.2 和 Claude 的 28.4，只高于开源模型。论文自己的解释是：V3 把更多训练 token 分配给中文知识，所以英文事实知识落后，但中文事实知识（C-SimpleQA 64.8）反超所有模型，包括 GPT-4o 的 59.3。这是一个明确的取舍，不是“全面落后”。

**第三组：长上下文（DROP、FRAMES、LongBench v2）。** DROP 91.6 第一；LongBench v2 48.7 第一（GPT-4o 48.1）；FRAMES 73.3 第二（GPT-4o 80.5）。这说明 V3 的长上下文不是只会在 NIAH 里捞针，在真实的阅读理解、多文档问答上也有竞争力；但 FRAMES 这种 10 万 token 的复杂问答，GPT-4o 仍领先。

**第四组：代码（HumanEval-Mul、LiveCodeBench、Codeforces、SWE、Aider）。** 算法题 V3 全面领先：HumanEval-Mul 82.6、LiveCodeBench-CoT 40.5、LiveCodeBench 37.6、Codeforces 51.6（第二名 35.6，差距巨大）。工程题则是另一回事：SWE Verified 42.0，低于 Claude 的 50.8，高于 GPT-4o 的 38.8；Aider-Edit 79.7，低于 Claude 的 84.2；Aider-Polyglot 49.6，高于 Claude 的 45.3。结论是：**竞赛型代码 V3 最强，真实软件工程 Claude 仍最强。** 论文自己也是这么说的：“在工程任务上略低于 Claude-3.5-Sonnet，但显著超过其他模型。”

**第五组：数学（AIME、MATH-500、CNMO）。** V3 全面领先，而且幅度很大：AIME 39.2（第二名 23.3），MATH-500 90.2（第二名 80.0），CNMO 43.2（第二名 15.9）。论文把功劳归给 R1 蒸馏；从第 14 节的数据看，这个归因是合理的，但也要记住蒸馏带来的长度代价。

**第六组：中文（CLUEWSC、C-Eval、C-SimpleQA）。** C-Eval 86.5 第一，C-SimpleQA 64.8 第一，CLUEWSC 90.9 略低于 Qwen2.5 的 91.4（差 0.5）。中文事实知识是 V3 的强项，中文语言理解与 Qwen 同档。

把六组放在一起，V3 的画像很清楚：**它是“数学/代码竞赛 + 中文知识 + 长上下文阅读”最强的一档，通用知识进入第一梯队，但英文事实知识、博士级科学题、真实软件工程仍落后于最强的闭源模型。** 论文说“comparable to leading closed-source models”，这个说法在“多数标准基准”上成立；说“全面超过 GPT-4o/Claude”就不成立。

## 17 | 开放对话与奖励模型

**开放式对话。** 论文用 LLM-as-a-judge 评测，评委是 GPT-4-Turbo-1106：

| 模型 | Arena-Hard | AlpacaEval 2.0 |
|---|---|---|
| DeepSeek-V2.5-0905 | 76.2 | 50.5 |
| Qwen2.5-72B-Instruct | 81.2 | 49.1 |
| LLaMA-3.1 405B | 69.3 | 40.5 |
| GPT-4o-0513 | 80.4 | 51.1 |
| Claude-Sonnet-3.5-1022 | 85.2 | 52.0 |
| DeepSeek-V3 | **85.5** | **70.0** |

*Arena-Hard 是对 GPT-4-0314 的胜率；AlpacaEval 2.0 是 length-controlled win rate。*

V3 的 Arena-Hard 85.5，略高于 Claude 的 85.2，论文说它是第一个超过 85% 的开源模型；AlpacaEval 2.0 70.0，比 Claude 的 52.0 高 18 分，比 V2.5 的 50.5 高 19.5 分。这个提升幅度很大，论文说“surpasses DeepSeek-V2.5-0905 by a significant margin of 20%”。

边界：

- 评委是 GPT-4-Turbo-1106，评委本身有偏好；AlpacaEval 用了 length-controlled，但 Arena-Hard 没有；
- AlpacaEval 的 70.0 是“胜率”，不是“绝对质量”；它对写作、简单问答更敏感，对事实性、代码工程的区分度不如标准基准；
- 开放式评测和标准基准的结论不完全一致：V3 在 AlpacaEval 上大幅领先，但在 SimpleQA 上落后；这说明“人类偏好”和“事实正确”是两把尺子。

**奖励模型能力。** 论文还把 V3 当生成式奖励模型，在 RewardBench 上和 GPT-4o、Claude-3.5 比：

| 模型 | Chat | Chat-Hard | Safety | Reasoning | Average |
|---|---|---|---|---|---|
| GPT-4o-0513 | 96.6 | 70.4 | 86.7 | 84.9 | 84.7 |
| GPT-4o-0806 | 96.1 | 76.1 | 88.1 | 86.6 | 86.7 |
| Claude-3.5-Sonnet-1022 | 96.4 | 79.7 | **91.1** | **87.6** | **88.7** |
| DeepSeek-V3 | **96.9** | 79.8 | 87.0 | 84.3 | 87.0 |
| DeepSeek-V3 (maj@6) | **96.9** | **82.6** | 89.5 | 89.2 | **89.6** |

*Table 8；maj@6 是 6 次投票的结果。*

V3 的平均分 87.0，低于 Claude 的 88.7，高于 GPT-4o-0806 的 86.7；maj@6 89.6，超过 Claude。分项上，Chat 96.9 最高，Chat-Hard 79.8 略高于 Claude 的 79.7（基本打平），Safety 87.0 低于 Claude 的 91.1，Reasoning 84.3 低于 Claude 的 87.6 和 GPT-4o-0806 的 86.6。投票能明显提升 Chat-Hard 和 Reasoning，说明 V3 的判断能力有“多次采样后更好”的特征。

这也解释了 V3 的 self-rewarding：它用自己 + 投票做开放式问题的反馈，而不是完全依赖外部评委。这个做法在 RewardBench 上有支撑，但论文没有给 self-rewarding 的单独消融，不能把 RewardBench 的分数直接当成“self-rewarding 有效”的证据。

## 18 | 局限与没回答的问题

这篇报告的信息密度很高，但仍有几处需要读者自己补。

**第一，成本数字不是全成本。** 2.788M GPU 小时、557.6 万美元只算官方训练，不含此前研究、消融、数据管线、人工标注、集群空闲和故障。论文自己写得很清楚，但二次传播时经常被读成“做出 V3 只花 557.6 万美元”。这两个说法差得很远。

**第二，训练稳定性只有结论，没有过程。** 论文说“没有不可恢复的 loss spike，没有回滚”，这是很强的结论；但没有给主训练的 loss 曲线、梯度范数、路由熵、专家利用率、bias 的分布。对想复现 MoE 训练的团队，这些恰恰是最贵的部分。

**第三，负载均衡的消融规模有限。** aux-loss-free 只在 15.7B/1.33T 和 228.7B/578B 上做了对照，没有在 671B 终态上做 aux-loss vs aux-free 的消融；γ 的调度、α 的取值也没有敏感性分析。大模型 MMLU 低 1.1 分，说明“多数更好”不是“每个能力都更好”。

**第四，MTP 只验证了 D = 1。** 更深的 MTP 没有做消融；λ 的调度是经验性的；投机解码的 1.8× TPS 是平均主题的结果，没有给分主题分布和不同 batch 下的延迟曲线。

**第五，FP8 的 recipe 高度依赖 Hopper。** 14 bit 累加、没有原生细粒度量化、Tensor Core 与 CUDA Core 的数据搬运，这些都是 H800 的特性；换到别的 GPU，收益和稳定性都要重新验证。论文在 §3.5.2 给硬件厂商的建议，本身就说明当前硬件不够理想。

**第六，部署单元很大。** 预填充 32 卡、解码 320 卡；对小团队，这不是“下载就能跑”的模型。论文在 §6 承认了这一点，但没有给更小的部署方案（比如量化到 4-bit、CPU offload、专家裁剪）的系统评测。

**第七，评测以内部框架为主。** 所有模型在 HAI-LLM 的内部框架里评，prompt 格式、few-shot 设置、生成式评测的解析规则都会影响分数；开放式评测用 GPT-4-Turbo-1106 当评委；小样本基准多次采样。这些都不影响主结论，但影响单点分数的跨论文比较。

**第八，事实知识和软件工程是明确短板。** SimpleQA 24.9 对 GPT-4o 38.2、Claude 28.4；SWE Verified 42.0 对 Claude 50.8；Aider-Edit 79.7 对 Claude 84.2。论文自己归因于“更多 token 分配给中文知识”和“工程任务略低于 Claude”，这是诚实的，但也意味着 V3 不是“每个维度都最强”的模型。

**第九，RL 细节不足以复现。** G、ε、β、KL 系数、batch size、训练步数、奖励模型的规模和配比都没有给；self-rewarding 只有定性描述。对想做 RL 的团队，这篇论文给的是方向，不是配方。

**第十，多模态和语言覆盖有限。** V3 是纯文本模型，主要是中英文；论文没有多模态评测，也没有低资源语言的系统评测。多模态是未来工作，不是这篇的结论。

**第十一，长上下文只做到 128K。** 论文的 NIAH 全绿，LongBench v2 和 FRAMES 也有竞争力；但没有 1M 上下文、没有 RULER/Lost in the Middle 这类更细的压力测试。论文在 §6 把“无限上下文”列为未来方向，说明 128K 不是终点。

**第十二，架构仍然是 Transformer。** 论文在 §6 说未来要“break through the architectural limitations of Transformer”；这句话反过来读，就是 V3 本身仍在 Transformer 的框架内，MLA 和 MoE 是效率优化，不是架构范式替换。

## 19 | 后视镜与结论

V3 留给后来的东西，主要不是某个单点技巧，而是一套“把大 MoE 训得起”的工程配方：

- **aux-loss-free 负载均衡**：用 bias 做路由调度，把均衡约束从序列级放宽到 batch 级，让专家更专业化；这个思路后来被不少 MoE 工作借鉴；
- **MTP**：训练时多预测一个 token，推理时丢掉或用投机解码；它把“训练信号密度”和“推理加速”两件事接在了一起；
- **FP8 混合精度**：第一次在 671B 规模上验证 FP8 训练，给出细粒度量化、FP32 累加、E4M3、在线量化、低精度通信的完整 recipe；
- **DualPipe**：把 attention、dispatch、MLP、combine 和 PP 通信重新排列，用双向流水把 all-to-all 藏进计算；这套思路对任何跨节点 MoE 训练都有参考价值；
- **R1 蒸馏**：把长 CoT 模型的推理模式蒸馏进通用模型，用拒绝采样控制格式和长度；这条路线在 R1 报告里被进一步展开。

从 V2 到 V3，DeepSeek 的路线很清楚：**先解决注意力和 MoE 的结构问题（V2），再解决训练系统的效率问题（V3），最后用 RL 把推理能力推上去（R1）。** 三步不是孤立的：V2 的 MLA 让 V3 的 128K 上下文可行，V3 的 MoE 和 FP8 让大模型 RL 的算力账更容易算平，R1 的推理数据又反哺 V3 的后训练。

回到论文本身，V3 的贡献可以用一句话概括：**它在 671B 总参数、37B 激活的容量下，用 aux-loss-free、MTP、DualPipe 和 FP8 把训练成本压到 2.788M H800 GPU 小时，同时把基座和 Chat 的能力推到开源第一梯队。**

具体来说：

- **容量账**：671B 总参数、37B 激活、18.1× 杠杆；专家占 98%，MLA 占 1.7%；FP8 权重约 671GB；
- **缓存账**：MLA 每 token 每层 576 个元素，61 层 35,136 个；同配置 MHA 是 1,998,848 个，MLA 是 1.76%；128K 序列的 KV cache 从 MHA 的 524GB（FP16）降到 MLA 的 9.2GB（FP16）/4.6GB（FP8）；
- **训练账**：14.8T token，180K GPU 小时/T token，预训练 2.664M、上下文 119K、后训练 5K，合计 2.788M；按 2 美元/GPU 小时约 557.6 万美元；
- **效果账**：基座 MMLU 87.1、MATH 61.6、HumanEval 65.2；Chat MMLU 88.5、MATH-500 90.2、AIME 39.2、Codeforces 51.6；强在数学/代码竞赛、中文知识、长上下文阅读，弱在英文事实知识、GPQA、SWE/Aider-Edit。

它的局限同样清楚：成本口径不是全成本，训练稳定性缺过程数据，负载均衡和 MTP 的消融规模有限，FP8 依赖 Hopper，部署单元很大，评测以内部框架为主，RL 细节不足，事实知识和软件工程有明确短板。但这些局限没有推翻主结论，反而划出了后续工作的方向——更高的 FP8 累加精度、原生的细粒度量化、更统一的 IB/NVLink 通信、更长的上下文、更强的推理。

对做模型的人来说，这篇论文最实用的部分不是 88.5 的 MMLU，而是四张账：

- **参数账**：671B / 37B，18.1×；专家 98%，注意力 1.7%；
- **缓存账**：576 / 层 / token；128K 序列 9.2GB（FP16）；
- **训练账**：180K GPU 小时 / 1T token；2.788M 全流程；557.6 万美元（租用等价）；
- **工程账**：DualPipe 的 20 个 SM、M = 4 的节点限制、FP8 的 1×128 / 128×128 量化、Nc = 128 的累加提升。

这四张账比任何单点分数都更容易迁移到自己的训练和部署里。V3 的启示也在这里：**大模型的竞争不只是“谁参数多”，而是“谁能在给定预算下，把容量、训练成本、推理成本同时往前推”。**

## 参考文献

1. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
2. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., Polosukhin, I. Attention Is All You Need. NeurIPS, 2017.
3. Shazeer, N. Fast Transformer Decoding: One Write-Head Is All You Need. arXiv:1911.02150, 2019.
4. Ainslie, J., Lee-Thorp, J., de Jong, M., Zemlyanskiy, Y., Lebrón, F., Sanghai, S. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. arXiv:2305.13245, 2023.
5. Su, J., Ahmed, M., Lu, Y., Pan, S., Bo, W., Liu, Y. RoFormer: Enhanced Transformer with Rotary Position Embedding. Neurocomputing, 2024.
6. Peng, B., Quesnelle, J., Fan, H., Shippole, E. YaRN: Efficient Context Window Extension of Large Language Models. arXiv:2309.00071, 2023.
7. Dai, D., Deng, C., Zhao, C., et al. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066, 2024.
8. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
9. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
10. DeepSeek-AI. DeepSeek-Coder-V2: Breaking the Barrier of Closed-Source Models in Code Intelligence. arXiv:2406.11931, 2024.
11. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
12. Wang, L., Gao, H., Zhao, C., Sun, X., Dai, D. Auxiliary-Loss-Free Load Balancing Strategy for Mixture-of-Experts. arXiv:2408.15664, 2024.
13. Gloeckle, F., Idrissi, B. Y., Rozière, B., Lopez-Paz, D., Synnaeve, G. Better & Faster Large Language Models via Multi-Token Prediction. ICML, 2024.
14. Li, Y., Wei, F., Zhang, C., Zhang, H. EAGLE: Speculative Sampling Requires Rethinking Feature Uncertainty. ICML, 2024.
15. Leviathan, Y., Kalman, M., Matias, Y. Fast Inference from Transformers via Speculative Decoding. ICML, 2023.
16. Xia, H., Ge, T., Wang, P., Chen, S.-Q., Wei, F., Sui, Z. Speculative Decoding: Exploiting Speculative Execution for Accelerating Seq2Seq Generation. Findings of EMNLP, 2023.
17. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., Chen, Z. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR, 2021.
18. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961, 2021.
19. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q. V., Hinton, G. E., Dean, J. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR, 2017.
20. Du, N., Huang, Y., Dai, A. M., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML, 2022.
21. Rajbhandari, S., Rasley, J., Ruwase, O., He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC, 2020.
22. Qi, P., Wan, X., Huang, G., Lin, M. Zero Bubble Pipeline Parallelism. arXiv:2401.10241, 2024.
23. Harlap, A., Narayanan, D., Phanishayee, A., Seshadri, V., Devanur, N., Ganger, G., Gibbons, P. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. arXiv:1806.03377, 2018.
24. Li, S., Hoefler, T. Chimera: Efficiently Training Large-Scale Neural Networks with Bidirectional Pipelines. SC, 2021.
25. Kwon, W., Li, Z., Zhuang, S., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP, 2023.
26. Micikevicius, P., Stosic, D., Burgess, N., et al. FP8 Formats for Deep Learning. arXiv:2209.05433, 2022.
27. Rouhani, B. D., Zhao, R., More, A., et al. Microscaling Data Formats for Deep Learning. arXiv:2310.10537, 2023.
28. Dettmers, T., Lewis, M., Belkada, Y., Zettlemoyer, L. GPT3.int8(): 8-bit Matrix Multiplication for Transformers at Scale. NeurIPS, 2022.
29. Peng, H., Wu, K., Wei, Y., et al. FP8-LM: Training FP8 Large Language Models. arXiv:2310.18313, 2023.
30. Kalamkar, D., Mudigere, D., Mellempudi, N., et al. A Study of BFLOAT16 for Deep Learning Training. arXiv:1905.12322, 2019.
31. Narang, S., Diamos, G., Elsen, E., et al. Mixed Precision Training. ICLR, 2018.
32. Fishman, M., Chmiel, B., Banner, R., Soudry, D. Scaling FP8 Training to Trillion-Token LLMs. arXiv:2409.12517, 2024.
33. Sun, M., Chen, X., Kolter, J. Z., Liu, Z. Massive Activations in Large Language Models. arXiv:2402.17762, 2024.
34. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR, 2019.
35. Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., Zhang, M., Li, Y. K., Wu, Y., Guo, D. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
36. Bai, Y., Kadavath, S., Kundu, S., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
37. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
38. Dubois, Y., Galambosi, B., Liang, P., Hashimoto, T. B. Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators. arXiv:2404.04475, 2024.
39. Li, T., Chiang, W.-L., Frick, E., Dunlap, L., Wu, T., Zhu, B., Gonzalez, J. E., Stoica, I. From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline. arXiv:2406.11939, 2024.
40. Lambert, N., Pyatkin, V., Morrison, J., et al. RewardBench: Evaluating Reward Models for Language Modeling. arXiv:2403.13787, 2024.
41. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
42. Zhou, J., Lu, T., Mishra, S., Brahma, S., Basu, S., Luan, Y., Zhou, D., Hou, L. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
43. Krishna, S., Krishna, K., Mohananey, A., Schwarcz, S., Stambler, A., Upadhyay, S., Faruqui, M. Fact, Fetch, and Reason: A Unified Evaluation of Retrieval-Augmented Generation. arXiv:2409.12941, 2024.
44. Bai, J., Tu, S., Zhang, J., et al. LongBench v2: Towards Deeper Understanding and Reasoning on Realistic Long-Context Multitasks. arXiv:2412.15204, 2024.
45. Rein, D., Hou, B. L., Stickland, A. C., et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
46. OpenAI. Introducing SimpleQA. 2024.
47. He, Y., Li, S., Liu, J., et al. Chinese SimpleQA: A Chinese Factuality Evaluation for Large Language Models. arXiv:2411.07140, 2024.
48. Xia, C. S., Deng, Y., Dunn, S., Zhang, L. Agentless: Demystifying LLM-Based Software Engineering Agents. arXiv, 2024.
49. Jain, N., Han, K., Gu, A., et al. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. arXiv:2403.07974, 2024.
50. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
51. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
52. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
53. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
54. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., Steinhardt, J. Measuring Massive Multitask Language Understanding. ICLR, 2021.
55. Wang, Y., Ma, X., Zhang, G., et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. arXiv:2406.01574, 2024.
56. Gema, A. P., Leang, J. O. J., Hong, G., et al. Are We Done with MMLU? arXiv:2406.04127, 2024.
57. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. NeurIPS, 2023.
58. Li, H., Zhang, Y., Koto, F., Yang, Y., Zhao, H., Gong, Y., Duan, N., Baldwin, T. CMMLU: Measuring Massive Multitask Language Understanding in Chinese. arXiv:2306.09212, 2023.
59. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
60. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027, 2020.
61. AI@Meta. Llama 3.1 Model Card. 2024.
62. Qwen. Qwen2.5: A Party of Foundation Models. 2024.
63. OpenAI. Hello GPT-4o. 2024.
64. Anthropic. Claude 3.5 Sonnet. 2024.
65. Ding, H., Wang, Z., Paolini, G., Kumar, V., Deoras, A., Roth, D., Soatto, S. Fewer Truncations Improve Language Modeling. arXiv:2404.10830, 2024.
66. Shibata, Y., Kida, T., Fukamachi, S., Takeda, M., Shinohara, A., Shinohara, T., Arikawa, S. Byte Pair Encoding: A Text Compression Scheme That Accelerates Pattern Matching. 1999.
67. Graham, R. L., Bureddy, D., Lui, P., et al. Scalable Hierarchical Aggregation Protocol (SHArP): A Hardware Architecture for Efficient Data Reduction. COMHPC, 2016.
68. NVIDIA. TransformerEngine. 2024.
69. Thakkar, V., Ramani, P., Cecka, C., et al. CUTLASS. 2023.
