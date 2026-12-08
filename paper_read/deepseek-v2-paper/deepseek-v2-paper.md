# DeepSeek-V2 论文精读：236B 参数、21B 激活与两笔成本账

> 逐节拆解 2024 年 5 月的《DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model》
>
> 适合读者：想搞清 MLA 到底怎么省 KV cache、想理解 236B/21B 的 MoE 账本、想知道“训练省 42.5%、推理快 5.76 倍”这些数字口径的读者

2024 年 5 月 7 日，DeepSeek-AI 把 DeepSeek-V2 挂上 arXiv（2405.04434），6 月更新到 v5。距离 DeepSeek LLM 的 67B 报告过去四个月，距离 DeepSeekMoE 那篇“细粒度专家 + 共享专家”的论文过去不到四个月。V2 把后者的两个动作原样拿来，又在注意力上做了一次更激进的改造：MLA。

论文的主线不是“又一个更大的开源模型”，而是**把大模型的两笔成本分开处理**。训练成本由每 token 的激活算力决定，MLA 和 DeepSeekMoE 一起把它压到 21B 激活；推理成本由 KV cache 和显存带宽决定，MLA 把 K/V 联合压成一个潜向量，把每 token 每层的缓存从 MHA 的 32,768 个元素降到 576 个。两个改动针对两个不同的瓶颈，所以能叠加。

结果按论文的口径是：236B 总参数、21B 激活、8.1T token、128K 上下文；相比 DeepSeek 67B，训练省 42.5% 的 GPU 小时，KV cache 减少 93.3%，最大生成吞吐提升到 5.76 倍；MMLU 78.5，在当时的开源模型里属于第一梯队，也是当时最强的开源 MoE。代价同样清楚：英文常识略低于 LLaMA3 70B，IFEval 偏弱，中文选择题不如 Qwen1.5 72B，RL 还有对齐税。

这篇精读按论文结构走：先看全貌和两笔账，再拆 MLA 的压缩、解耦 RoPE 和消融证据，然后拆 DeepSeekMoE 的配置、路由与三个均衡损失，接着看预训练、长上下文、基座评测、三笔成本账、SFT、GRPO、Chat 评测和讨论，最后看 Lite、局限与后视镜。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model |
| 作者 | DeepSeek-AI |
| 发表 | 2024 年 5 月 7 日首次挂出，6 月更新到 v5；arXiv:2405.04434 |
| 总参数 / 激活参数 | 236B / 21B，比值约 11.2× |
| 层数 / 隐藏维 | 60 层 / 5,120 |
| 注意力 | MLA：128 头 × 128 维；KV 压缩维 512；Query 压缩维 1,536；解耦 RoPE 每头 64 维 |
| FFN | 第 1 层稠密；其余 59 层 MoE：2 个共享专家 + 160 个路由专家，每 token 激活 6 个路由专家，专家中间维 1,536 |
| 词表 / 预训练 | 100K BBPE；8.1T token；最大序列长度 4K |
| 上下文 | 预训练 4K，YaRN 扩展到 128K |
| 对齐 | SFT 150 万条、2 epoch；GRPO 两阶段 RL |
| 训练设施 | HAI-LLM；16 路零气泡流水并行、8 路专家并行、ZeRO-1；不用张量并行；H800 集群 |
| 关键数字 | 训练省 42.5%；KV cache 减 93.3%；最大生成吞吐 5.76×；MMLU 78.5 |

论文的一句话结论是：

**DeepSeek-V2 用 MLA 把推理时的 KV cache 压成潜向量，用 DeepSeekMoE 把训练的激活算力压到 21B；在 236B 总参数的容量下，它同时做到了更低的训练成本、更低的推理缓存和更强的性能。**

三个必须记住的数字，以及它们各自的尺子：

- **42.5%**：每训练 1T token，DeepSeek 67B 需要 300.6K GPU 小时，V2 需要 172.8K；这是训练 GPU 小时的节省，不是美元成本，也不含数据管线和集群利用率；
- **93.3%**：部署口径的 KV cache 缩减，包含 MLA 压缩和 6-bit KV 量化（部署时权重还用 FP8）；不是单纯的注意力结构对比；
- **5.76×**：8×H800 单节点上的**最大**生成吞吐，生成超过 50K token/s、预填充超过 100K token/s；不是平均请求延迟，也不是单卡数字。

![DeepSeek-V2 的两个战场](images/fig01-overview.png)

*图 1：V2 的两个改动针对两个不同的成本项。MLA 管推理的 KV cache，DeepSeekMoE 管训练的激活算力；容量仍按 236B 总参数算。*

## 01 | 全貌：V2 到底改了什么

V2 仍然是 Transformer：每个 block 一个注意力模块加一个 FFN。改动集中在两处：

- 注意力从 MHA 换成 **MLA（Multi-head Latent Attention）**，用低秩的 K/V 联合压缩消掉推理时的 KV cache 瓶颈；
- FFN 从稠密换成 **DeepSeekMoE**，用细粒度专家切分和共享专家隔离，在同样的激活算力下装下更多参数。

论文没有改层归一化、激活函数这些细节，默认沿用 DeepSeek 67B 的设置。真正变的是“参数放在哪里”和“推理时缓存什么”。

先看参数分布。按公开配置粗算：

- 每个专家的参数量是 3 × 5,120 × 1,536 ≈ 23.6M；
- 每层 2 个共享 + 160 个路由，共 162 个专家，约 3.82B；
- 59 个 MoE 层约 225.5B，占总参数的 95% 左右；
- MLA 每层约 149M，60 层约 9.0B，占 4% 左右；
- 第 1 层稠密 FFN 约 0.2B，词嵌入约 0.5B。

加起来约 235B，和论文的 236B 对得上。这个估算说明两件事。

第一，**V2 的容量几乎全在专家（FFN）里**，和 DeepSeekMoE 16B 的结构一致：知识存储靠专家，注意力只占总参数的一小块（约 4%）。

第二，**但在激活参数里，V2 的注意力不再是小头**。DeepSeekMoE 16B 的注意力只有约 0.5B，V2 的 MLA 约 9.0B；在 21B 激活参数里，注意力接近一半。这和 16B 的“知识库很大、工作记忆很小”正好相反。V2 把注意力容量补上来了，同时用 MLA 把补容量的代价压下去——这两件事必须一起看，否则会误以为 V2 只是“把 16B 放大”。

![DeepSeekMoE 的预算表](images/fig03-moe.png)

*图 2：59 个 MoE 层，每层 2 个共享专家常亮、160 个路由专家里选 6 个。专家占总参数约 95%，注意力约 9B；MoE 省的是每 token 的矩阵乘，不省 236B 的存储和 all-to-all 通信。*

## 02 | 推理的瓶颈：KV cache 到底有多大

自回归生成时，每个已生成的 token 都要把 K、V 缓存下来，供后续 token 做注意力。标准 MHA 的缓存量是：

- 每 token 每层 2 × n_h × d_h 个元素；
- 整模型再乘层数 l。

V2 的配置是 n_h = 128、d_h = 128、l = 60，所以 MHA 口径下每 token 要缓存：

- 2 × 128 × 128 × 60 = 1,966,080 个元素，约 1.97M；
- FP16 下约 3.93 MB/token。

单条 128K 序列就是 1.97M × 131,072 ≈ 257.7B 个元素，FP16 约 515 GB。这还只是一条序列，不含 batch。显存先放不下，更不用说带宽。KV cache 之所以是大模型推理的头号瓶颈，原因就在这里：它不是“多占一点显存”，而是随上下文长度线性膨胀，直接把 batch size 和并发压死。

降低缓存有两条常规路线：

- **MQA**：所有头共享一组 K/V，缓存降到 2 × d_h × l；
- **GQA**：把 query 分组，每组共享一组 K/V，缓存降到 2 × n_g × d_h × l。

它们都能省缓存，但论文自己的消融显示，省下来的缓存不是免费的。附录 D.1 用三个 7B 稠密模型、同样的 1.33T token 训练，只改注意力：

| 指标 | MQA | GQA（8 组） | MHA |
|---|---|---|---|
| 参数量 | 7.1B | 6.9B | 6.9B |
| BBH 3s | 33.2 | 35.6 | **37.0** |
| MMLU 5s | 37.9 | 41.2 | **45.2** |
| C-Eval 5s | 30.0 | 37.7 | **42.9** |
| CMMLU 5s | 34.6 | 38.4 | **43.5** |

在这四个硬指标上，MHA 全面高于 GQA，GQA 又全面高于 MQA；MMLU 的差距有 7.3 分，C-Eval 有 12.9 分。这个结果比“GQA 几乎无损”的常见印象要悲观。论文因此没有走 GQA/MQA 路线，而是设计一个“缓存像 GQA、质量像 MHA 甚至更好”的注意力。

需要克制的一点：这是 7B、1.33T token、单一配置的消融，GQA 只试了 8 组，也没有调 GQA 的其它超参。它能支持“在这个设置下 GQA 明显掉点”，但不能证明“GQA 在任何规模都掉这么多”。论文用它来给 MLA 立项，逻辑成立；把它当成 GQA 的普遍结论，就过头了。

## 03 | MLA：把 K 和 V 一起压成潜向量

MLA 的核心是一个低秩联合压缩：不分别缓存 K 和 V，而是先把它们压成一个共享的潜向量 c^KV，需要时再上投影回 K、V。

公式很短：

- c_t^KV = W^DKV · h_t，c_t^KV ∈ R^{d_c}；
- k_t^C = W^UK · c_t^KV；
- v_t^C = W^UV · c_t^KV。

其中 d_c 是 KV 压缩维，远小于 d_h × n_h。V2 取 d_c = 512，而 d_h × n_h = 128 × 128 = 16,384。推理时只需要缓存 c_t^KV，所以压缩本身把每 token 每层的缓存从 2 × 16,384 = 32,768 个元素降到 512 个；加上下一节的解耦键后，最终是 576 个。

MLA 还对 query 做了低秩压缩：

- c_t^Q = W^DQ · h_t，c_t^Q ∈ R^{d_c'}；
- q_t^C = W^UQ · c_t^Q。

V2 取 d_c' = 1,536。这一步不减少 KV cache，目的是降低训练时的激活显存。论文在压缩后的潜向量后加了 RMS Norm，并在宽度瓶颈处乘额外的缩放因子，保证输出尺度稳定。

更关键的是推理时的矩阵吸收。因为矩阵乘法满足结合律：

- 计算注意力分数时，q^C 与 k^C 的内积可以写成 (W^UQ c^Q)^T (W^UK c^KV) = c^Q^T (W^UQ^T W^UK) c^KV，于是 W^UK 可以吸进 W^UQ（等价地吸进 W^Q）；
- 计算输出时，Σ_j a_j v_j^C = Σ_j a_j W^UV c_j^KV，于是 W^UV 可以吸进 W^O。

这样推理时根本不需要把 K、V 显式算出来，直接拿潜向量做注意力。省的不只是缓存，还有每个 token 的 K/V 上投影计算。

但这里有一个坑：RoPE。RoPE 是位置敏感的，如果直接作用在 k^C 上，W^UK 就会和一个随位置变化的 RoPE 矩阵绑在一起；这个矩阵夹在 W^Q 和 W^UK 之间，矩阵乘法不交换，W^UK 就吸不进 W^Q 了。结果是在生成第 t 个 token 时，必须为所有前缀 token 重新算 K，推理效率直接崩掉。

MLA 的解法是**解耦 RoPE**：

- 额外的 q_t^R = RoPE(W^QR · c_t^Q)，每个头 64 维；
- 一份所有头共享的 k_t^R = RoPE(W^KR · h_t)，也是 64 维；
- 每个头的 q_t,i = [q_t,i^C ; q_t,i^R]，k_t,i = [k_t,i^C ; k_t^R]；
- 注意力分母变成 √(d_h + d_h^R)。

注意 k_t^R 是**所有头共享的一份**，不是每头一份。所以缓存只增加 64 个元素/层/token，而不是 64 × 128。最终每 token 每层缓存 (d_c + d_h^R) = 512 + 64 = 576 个元素；60 层共 34,560 个元素。FP16 下约 69 KB/token；6-bit 量化后约 26 KB/token。

![MLA 的缓存账](images/fig02-mla.png)

*图 3：MHA 每 token 每层缓存 32,768 个元素，MLA 只缓存 576 个；MLA 的 576 = 512 的联合潜变量 + 64 的解耦键。*

这张账还可以换个算法。MLA 的缓存量 (d_c + d_h^R) l = 576 l，等价于 GQA 的 2 n_g d_h l 在 n_g = 2.25 时的量；所以论文说它“等于只有 2.25 组的 GQA”，但质量比 MHA 更强。2.25 组不是整数，这也说明它不是 GQA 的某种分组，而是一个独立的压缩结构。

把 128K 序列代进去：MLA 的缓存是 34,560 × 131,072 ≈ 4.53B 个元素，FP16 约 9.1 GB；6-bit 约 3.4 GB。对比同配置 MHA 的 515 GB，差了约 57 倍。这就是 V2 能支持 128K 上下文、还能在 8×H800 上跑出 5.76 倍吞吐的结构性原因。

## 04 | 为什么说 MLA 不是“另一版 GQA”

GQA 和 MLA 都会让多个 query 共享 K/V，但共享的方式不同。

- GQA 是**分组共享**：把 128 个 query 头分成 n_g 组，每组共用一组 K/V；K/V 本身还是显式的、按组存储的。
- MLA 是**联合压缩再上投影**：所有头共享一个 512 维的潜变量 c^KV，K 和 V 都从这个潜变量上投影出来；缓存的是潜变量，不是 K/V。

这个区别带来两个后果。

第一，MLA 的缓存可以比 GQA 更小，同时保留每个头独立的 K/V 表达。GQA 的组数越少，缓存越小，但每组要覆盖的 query 越多，表达越受限；MLA 不按组切，而是用一个低秩瓶颈重建每个头的 K/V，容量分配更灵活。

第二，MLA 的压缩是**训练时学出来的**，不是推理时才做的近似。W^DKV、W^UK、W^UV 都参与预训练，模型可以自己决定哪些信息进潜变量、哪些留在解耦键里。GQA 则是结构上的硬约束。

论文用两组消融来支撑“质量不降”：

| 指标 | 16B MHA | 16B MLA | 250B MHA | 250B MLA |
|---|---|---|---|---|
| 总参数 | 15.8B | 15.7B | 250.8B | 247.4B |
| 激活参数 | 2.5B | 2.4B | 25.0B | 21.5B |
| 每 token KV 缓存（元素） | 110.6K | **15.6K** | 860.2K | **34.6K** |
| BBH | 37.9 | **39.0** | 46.6 | **50.7** |
| MMLU | 48.7 | **50.0** | 57.5 | **59.0** |
| C-Eval | **51.6** | 50.9 | 57.9 | **59.2** |
| CMMLU | 52.3 | **53.4** | 60.7 | **62.5** |

*16B 和 250B 是两组对照的规模；每组内部只改注意力。*

两个规模、同样的训练 token（16B 用 1.33T，250B 用 420B），MLA 在 8 个格子里赢了 7 个，C-Eval 的小模型格子略低 0.7 分；缓存分别降到 MHA 的 14% 和 4%。这是论文最有力的一组证据：**更少的缓存没有换来更差的质量，反而略好。**

但要看清口径：

- 两个模型的总参数接近，激活参数并不完全相等（250B 的 MLA 激活 21.5B，MHA 25.0B），所以不是严格的等算力对比；
- 250B 只训练了 420B token，远没有到最终规模，结论是“趋势”而不是“终态”；
- 这是内部消融，不是最终 V2 与某个公开 MHA 模型的对比；
- 16B 的 C-Eval 是 MLA 唯一输掉的格子，说明优势不是每个指标都成立。

把这些限定放在前面，结论仍然成立：在论文自己的测试里，MLA 用 4%–14% 的缓存，换到了不输 MHA 的质量。这是 V2 敢把 128K 作为卖点的底气。

## 05 | DeepSeekMoE：236B 的预算表

V2 的 FFN 直接沿用 DeepSeekMoE。公式是：

- h'_t = u_t + Σ_{i=1}^{N_s} FFN_i^(s)(u_t) + Σ_{i=1}^{N_r} g_i,t · FFN_i^(r)(u_t)；
- g_i,t = s_i,t，如果 i 在 TopK({s_j,t | 1 ≤ j ≤ N_r}, K_r) 里；否则为 0；
- s_i,t = Softmax_i(u_t^T e_i)。

其中 N_s 是共享专家数，N_r 是路由专家数，K_r 是每 token 激活的路由专家数。V2 取 N_s = 2、N_r = 160、K_r = 6。

三个数字的含义：

- **2 个共享专家**永远在线，每个 token 都经过；它们承担公共知识，减少路由专家之间的冗余；
- **160 个路由专家**提供组合空间；每个 token 从 160 个里选 6 个；
- **6 个路由专家**是每 token 的稀疏激活；加上 2 个共享，每个 token 实际经过 8 个专家。

按每个专家 23.6M 参数算：

- 每层专家参数 = 162 × 23.6M ≈ 3.82B；
- 每层激活专家参数 = 8 × 23.6M ≈ 189M；
- 59 层总专家参数 ≈ 225.5B，激活专家参数 ≈ 11.1B。

加上约 9.0B 的 MLA、0.2B 的第一层稠密 FFN、0.5B 的词嵌入，总参数约 235B，激活约 20.8B，和论文的 236B/21B 基本一致。

这张预算表里有三个值得注意的比例。

第一，**总参数 / 激活参数 ≈ 11.2×**。这是 V2 的“容量杠杆”：用 236B 的存储换 21B 的计算。DeepSeekMoE 16B 的这个比值是 5.9×，V2 把它拉到了 11.2×；代价是 236B 的显存和更复杂的专家并行。

第二，**共享专家占激活专家算力的 25%**（2/8）。这个比例和 DeepSeekMoE 16B、145B 一致，不是 V2 新调的。共享专家不是“免费的”，它们每 token 都算，但也正因为每 token 都算，公共知识有一条稳定的梯度通路。

第三，**MoE 只替换了 59 层，第 1 层保持稠密**。这是 DeepSeekMoE 的经验：第一层的负载均衡收敛慢，留稠密更稳。V3 后来把这个经验扩展成“前三层稠密”。

还有一个容易忽略的细节：160 个路由专家、每个中间维 1,536，单个专家比标准 FFN 小得多。这是细粒度切分：专家数多、单个专家窄，组合空间大；代价是路由和 all-to-all 更碎。V2 没有走“少专家、大专家”的路线（比如 Mixtral 8×22B 的 8 个专家），而是走了“多专家、小专家 + 共享专家”的路线。

## 06 | 工程三件套：设备受限路由、三个均衡损失、丢 token

MoE 的架构账算得漂亮，工程账才是难点。V2 的 160 个路由专家分布在 8 张卡上（D = 8），每个 token 选 6 个专家，如果这 6 个专家散落在 6 张卡上，all-to-all 的通信扇出就是 6。V2 用三个机制把这件事管住。

**第一，设备受限路由（device-limited routing）。** 对每个 token，先选亲和力最高的 M = 3 张卡，再在这 3 张卡上的专家里做 top-6。这样每个 token 最多发往 3 张卡，通信扇出从 6 压到 3。论文说 M ≥ 3 时，受限路由的性能和不受限的 top-K 大致对齐；M = 3 是他们的实际选择。

**第二，三个均衡损失。** 路由是学出来的，学出来的路由会偷懒：少数专家吃掉大部分 token，其余专家得不到训练，这叫路由坍缩；专家分布在不同卡上时，负载不均还会直接变成计算瓶颈。V2 用三个损失分别管三件事：

- 专家级均衡：L_ExpBal = α₁ · Σ_i f_i P_i，f_i = N_r/(K_r T) · Σ_t 1(token t 选中专家 i)，P_i = (1/T) · Σ_t s_i,t；α₁ = 0.003。目的是防止坍缩。
- 设备级均衡：L_DevBal = α₂ · Σ_i f'_i P'_i，把每张卡上的专家当成一组；α₂ = 0.05。目的是让每张卡算得一样多。
- 通信级均衡：L_CommBal = α₃ · Σ_i f''_i P''_i，f''_i = D/(M T) · Σ_t 1(token t 发往设备 i)；α₃ = 0.02。目的是让每张卡**收到**的 token 也均衡，而不只是发出去的均衡。

三个系数的量级很说明问题：专家级 0.003 很小，设备级 0.05 大一个数量级，通信级 0.02 居中。论文的调参哲学和 DeepSeekMoE 一致：**专家级约束太强会伤害模型性能，只用来防坍缩；设备级和通信级不影响路由的语义，只影响算力分布，可以放心加大。**

**第三，训练时丢 token。** 均衡损失不能保证严格均衡，V2 在训练时给每张卡设定 1.0 的容量因子，按亲和力从低到高丢 token，直到落到预算内；同时保证约 10% 的训练序列一个 token 都不丢。评测和推理时不丢任何 token。这个设计的目的是训练加速和训练/推理一致性：推理时可以选择丢，也可以不丢；论文选择不丢。

需要说明的是，丢 token 不是没有代价的。被丢的 token 在这一层不经过任何专家，等于少了一次 FFN 计算；论文没有量化这对最终质量的影响，只用“10% 序列不丢”来保留一部分完整信号。读者可以把这看成工程上的权衡，而不是无损操作。

## 07 | 预训练：8.1T token、4K 序列、H800

**数据。** V2 沿用 DeepSeek 67B 的处理流程，但扩大了数据量、提高了质量：

- 优化互联网数据的清洗，找回大量被误删的内容；
- 增加中文数据，更好地利用中文互联网语料；
- 改进质量过滤，去掉无益数据、保留有价值数据；
- 过滤有争议的内容，减少特定地域文化带来的数据偏差（附录 E 讨论了代价）。

分词器沿用 DeepSeek 67B 的 100K BBPE。最终语料 8.1T token，其中中文 token 比英文多约 12%。注意这句话的意思是中文是更大的那一份，不是“中文占 12%”。

**模型超参。**

| 项目 | 设置 |
|---|---|
| 层数 / 隐藏维 | 60 / 5,120 |
| MLA | 128 头 × 128 维；d_c = 512；d_c' = 1,536；d_h^R = 64 |
| MoE | 第 1 层稠密；59 层 MoE；2 共享 + 160 路由；专家中间维 1,536；每 token 激活 6 个路由 |
| 词表 | 100K BBPE |
| 总参数 / 激活参数 | 236B / 21B |

所有可学习参数用 0.006 标准差初始化。

**训练超参。**

| 项目 | 设置 |
|---|---|
| 优化器 | AdamW，β₁ = 0.9，β₂ = 0.95，weight decay 0.1 |
| 学习率 | 最大 2.4e-4；前 2K 步线性 warmup；训练到 60% token 时乘 0.316，到 90% 再乘 0.316 |
| batch | 前 225B token 从 2,304 逐步升到 9,216 条序列，之后保持 9,216 |
| 序列长度 | 4K |
| 训练 token | 8.1T |
| 梯度裁剪 | 1.0 |
| 均衡系数 | α₁ = 0.003，α₂ = 0.05，α₃ = 0.02 |
| 路由 | D = 8，M = 3；训练丢 token，评测不丢 |

**基础设施。** HAI-LLM 框架；16 路零气泡流水并行、8 路专家并行、ZeRO-1 数据并行；**不用张量并行**。论文给的理由很直接：V2 的激活参数只有 21B，部分算子还做了重计算来省激活显存，所以不需要张量并行，省下的通信开销很可观。这是 MoE 低激活的一个直接工程红利。

另外三个优化：

- 共享专家的计算和专家并行的 all-to-all 通信重叠；
- 为通信、路由算法、跨专家的融合线性计算写了更快的 CUDA kernel；
- MLA 基于改进版 FlashAttention-2 实现。

集群是 NVIDIA H800，节点内 8 卡 NVLink/NVSwitch，节点间 InfiniBand。

**训练稳定性。** 论文提到，低秩压缩和细粒度专家切分会影响层的输出尺度，所以在压缩潜向量后加 RMS Norm，并在宽度瓶颈处乘缩放因子。但论文没有给 loss 曲线、梯度范数、路由熵、专家利用率这些稳定性数据。8.1T token 能顺利训完本身就是信息，但读者无法判断这套配置对稳定性有多敏感。

## 08 | 长上下文：4K 到 128K，靠 YaRN 和一份解耦键

V2 的预训练序列长度是 4K，长上下文是后训练阶段扩出来的。

具体做法：

- 用 YaRN 把默认窗口从 4K 扩到 128K；
- YaRN 只作用在解耦的共享键 k_t^R 上，因为只有它携带 RoPE；
- YaRN 参数：scale s = 40，α = 1，β = 32，目标最大长度 160K；
- 为了适配 MLA 的注意力特性，调整了长度缩放因子：√t = 0.0707 ln s + 1，用来调制注意力熵、最小化困惑度；
- 扩展后额外训练 1,000 步，序列长度 32K，batch 576 条序列。

一个有意思的结果：扩展训练只在 32K 序列上做，但评测在 128K 上仍然表现稳定。论文用“Needle In A Haystack”（NIAH）测试，把一根“针”放在不同深度、不同长度的上下文里，V2 在 1K 到 128K 的所有长度上都能检索到（论文 Figure 4）。

这个结果说明 128K 的**检索能力**是成立的，但 NIAH 只是长上下文的一个探针：它测的是“能不能在长文里找到一句话”，不测多跳推理、摘要、跨段落一致性。论文没有给 LongBench、RULER、Lost in the Middle 这类更全面的长上下文评测。所以“支持 128K”可以放心引用，“128K 上各项能力都好”则不能从这篇论文推出来。

## 09 | 基座评测：一张表看清位置

论文用内部评测框架，把 V2 与 DeepSeek 67B、Qwen1.5 72B、Mixtral 8x22B、LLaMA3 70B 放在同一套设置下比较。论文特别说明，V2 在预训练中没有见过 SFT 数据。选择题多采用基于困惑度的评测，TriviaQA、NQ、DROP、数学、代码、BBH 等采用生成式评测，Pile 用 BPB 以消除分词器差异；论文把差距小于 0.3 视为同档。下表把英文、代码、数学放在一起（后缀 s 表示 shot 数）：

| 指标 | 67B | Qwen 72B | Mixtral 22B | LLaMA3 70B | V2 |
|---|---|---|---|---|---|
| 架构 | 稠密 | 稠密 | MoE | 稠密 | MoE |
| 激活 / 总参数 | 67B / 67B | 72B / 72B | 39B / 141B | 70B / 70B | **21B / 236B** |
| Pile BPB | 0.642 | 0.637 | 0.623 | **0.602** | 0.606 |
| BBH 3s | 68.7 | 59.9 | 78.9 | **81.0** | 78.9 |
| MMLU 5s | 71.3 | 77.2 | 77.6 | **78.9** | 78.5 |
| DROP 3s | 69.7 | 71.5 | 80.4 | **82.5** | 80.1 |
| ARC-e 25s | 95.3 | 97.1 | 97.3 | **97.9** | 97.6 |
| ARC-c 25s | 86.4 | 92.8 | 91.2 | **93.3** | 92.4 |
| HellaSwag 10s | 86.3 | 85.8 | 86.6 | **87.9** | 84.2 |
| PIQA 0s | 83.6 | 83.3 | 83.6 | **85.0** | 83.7 |
| WinoGrande 5s | 84.9 | 82.4 | 83.7 | **85.7** | 84.9 |
| RACE-M 5s | 69.9 | 63.4 | **73.3** | **73.3** | 73.1 |
| RACE-H 5s | 50.7 | 47.0 | 56.7 | **57.9** | 52.7 |
| TriviaQA 5s | 78.9 | 73.1 | **82.1** | 81.6 | 79.9 |
| NQ 5s | 36.6 | 35.6 | 39.6 | **40.2** | 38.7 |
| AGIEval 0s | 41.3 | **64.4** | 43.4 | 49.8 | 51.2 |
| HumanEval 0s | 45.1 | 43.9 | **53.1** | 48.2 | 48.8 |
| MBPP 3s | 57.4 | 53.6 | 64.2 | **68.6** | 66.6 |
| CRUX-I 2s | 42.5 | 44.3 | **52.8** | 49.4 | **52.8** |
| CRUX-O 2s | 41.0 | 42.3 | 52.8 | **54.3** | 49.8 |
| GSM8K 8s | 63.4 | 77.9 | 80.3 | **83.0** | 79.2 |
| MATH 4s | 18.7 | 41.4 | 42.5 | 42.2 | **43.6** |
| CMath 3s | 63.0 | 77.8 | 72.3 | 73.9 | **78.7** |

中文部分：

| 指标 | 67B | Qwen 72B | Mixtral 22B | LLaMA3 70B | V2 |
|---|---|---|---|---|---|
| CLUEWSC 5s | 81.0 | 80.5 | 77.5 | 78.3 | **82.2** |
| C-Eval 5s | 66.1 | **83.7** | 59.6 | 67.5 | 81.7 |
| CMMLU 5s | 70.8 | **84.3** | 60.0 | 69.3 | 84.0 |
| CMRC 1s | 73.4 | 66.6 | 73.1 | 73.3 | **77.5** |
| C3 0s | 75.3 | **78.2** | 71.4 | 74.0 | 77.4 |
| CHID 0s | 92.1 | - | 57.0 | 83.2 | **92.7** |
| CCPM 0s | 88.5 | 88.1 | 61.0 | 68.1 | **93.1** |

*s = shot；67B = DeepSeek 67B；Qwen 72B = Qwen1.5 72B；Mixtral 22B = Mixtral 8x22B；NQ = NaturalQuestions；ARC-e/ARC-c = ARC-Easy/ARC-Challenge；RACE-M/H = RACE-Middle/High；CRUX-I/O = CRUXEval-I/O。*

这张表要分四组读。

**第一组：对 DeepSeek 67B。** V2 用 21B 激活打 67B 稠密，除了 HellaSwag（84.2 对 86.3）之外，其余指标全部领先或持平：MMLU 78.5 对 71.3（+7.2），MATH 43.6 对 18.7（+24.9），HumanEval 48.8 对 45.1，C-Eval 81.7 对 66.1，CMMLU 84.0 对 70.8，Pile 0.606 对 0.642。这是论文最想讲的“同门对比”：架构换代带来的提升，不是靠更多激活算力。

**第二组：对 Qwen1.5 72B。** 英文、代码、数学大多领先：MMLU 78.5 对 77.2，HumanEval 48.8 对 43.9，MATH 43.6 对 41.4，GSM8K 79.2 对 77.9；但中文选择题 Qwen 更强：C-Eval 83.7 对 81.7，CMMLU 84.3 对 84.0（差距 0.3，按论文口径算同档），AGIEval 64.4 对 51.2。Qwen 是双语模型，中文考试是它的强项；V2 在中文理解和文化题上更强（CMRC、C3、CHID、CCPM、CLUEWSC），在中文选择题上不占优。

**第三组：对 Mixtral 8x22B。** 英文总体相当或略好：MMLU 78.5 对 77.6，Pile 0.606 对 0.623；代码互有胜负：HumanEval 48.8 对 53.1（Mixtral 更好），MBPP 66.6 对 64.2（V2 更好），CRUXEval-I 打平 52.8；中文 Mixtral 明显落后（C-Eval 59.6，CMMLU 60.0），因为它没有专门训中文。V2 对 Mixtral 的优势，既有架构因素，也有中文语料因素。

**第四组：对 LLaMA3 70B。** 这是最需要克制的一组。V2 训练用的英文 token 不到 LLaMA3 的四分之一，所以英文常识和语言理解普遍落后：HellaSwag 84.2 对 87.9，PIQA 83.7 对 85.0，TriviaQA 79.9 对 81.6，NQ 38.7 对 40.2，BBH 78.9 对 81.0，MMLU 78.5 对 78.9。但代码和数学已经接近或反超：HumanEval 48.8 对 48.2，MATH 43.6 对 42.2，GSM8K 79.2 对 83.0（LLaMA3 更好）。中文则是压倒性优势：C-Eval 81.7 对 67.5，CMMLU 84.0 对 69.3。

附录 E 还有一个反直觉的细节：V2 在 MMLU 的 Humanity-Moral 子集上偏低，论文归因于预训练数据过滤掉了有争议的内容；三个标注者与标准答案的一致性只有 42.1%–66.7%，说明这个子集本身就有文化争议。读 MMLU 总分时，这条值得记住。

把四组放在一起，V2 的画像很清楚：**它不是每个榜单都第一，而是“21B 激活的第一梯队”**。英文常识让 LLaMA3 一档，中文选择题让 Qwen 一档，代码和数学与 70B 级模型同档，中文理解和文化题领先。论文说“top-tier among open-source models”和“strongest open-source MoE”，这两个说法都成立；说“全面超过 LLaMA3 70B”就不成立。

## 10 | 三笔账：42.5%、93.3%、5.76× 分别怎么算

论文摘要把三个数字放在一起，很容易被读成“同样的模型，训练省 42.5%，推理省 93.3%，速度快 5.76 倍”。实际上它们来自三把不同的尺子。

**第一笔：训练成本 42.5%。**

- DeepSeek 67B：每训练 1T token 需要 300.6K GPU 小时；
- DeepSeek-V2：每训练 1T token 需要 172.8K GPU 小时；
- 节省比例 = 1 − 172.8 / 300.6 = 42.5%。

按 8.1T token 换算，67B 约需 2.435M GPU 小时，V2 约需 1.400M，差约 1.035M GPU 小时。这个数字的边界是：

- 只算 GPU 小时，不算数据清洗、人工、集群空闲和故障；
- 是“每 token 的 FLOPs 更少 + 算子/通信优化”的合并结果，不是单纯的 MoE 架构收益；
- 论文没有给 MFU 的具体数值，只说通过优化达到了“相对较高”的 MFU；
- 训练 MoE 会引入 all-to-all 通信，V2 用设备受限路由、通信均衡、共享专家计算重叠把这些开销压下去了；如果换一个集群或并行策略，42.5% 不一定复现。

**第二笔：KV cache 93.3%。**

这个数字是**部署口径**，背景里有三项优化：

- MLA 把每 token 的 KV 元素从 MHA 的 2 n_h d_h l 降到 (d_c + d_h^R) l；
- KV cache 量化到平均 6 bit；
- 权重用 FP8 部署。

前两项直接减少缓存；FP8 是部署精度，主要省带宽和算力。论文没有逐项拆解 93.3% 的贡献，只说“实际部署的 V2 比 DeepSeek 67B 需要显著更少的 KV cache”。所以引用时最好写“部署口径下减少 93.3%”，不要写“MLA 单独减少 93.3%”。

如果只看结构，V2 自己的 MHA 等价缓存是 1,966,080 元素/token，MLA 是 34,560，比例 1.76%，缩减 98.2%；但 DeepSeek 67B 的注意力配置和量化口径与 V2 不同，所以这两个数不能直接和 93.3% 对齐。93.3% 是端到端对比，98.2% 是结构对比，两个数都真实，但不能混用。

**第三笔：吞吐 5.76×。**

- 单节点 8×H800；
- 生成吞吐 > 50K token/s；
- 预填充吞吐 > 100K token/s；
- 对比对象是实际部署的 DeepSeek 67B；
- 5.76× 是**最大**生成吞吐，不是平均请求延迟，也不是单卡吞吐。

吞吐的提升来自三件事：KV cache 更小，同样显存能放更大 batch；MLA 的矩阵吸收省掉 K/V 上投影；FP8 和 6-bit 量化降低带宽。论文没有给不同 batch、不同序列长度下的延迟曲线，也没有给每 token 的成本（美元），所以 5.76× 不能直接翻译成“推理成本降到 17%”。

| 数字 | 尺子 | 对比对象 | 不能读成 |
|---|---|---|---|
| 42.5% | 每 T token 的训练 GPU 小时 | DeepSeek 67B | 端到端美元成本降 42.5% |
| 93.3% | 部署时的 KV cache 占用 | 实际部署的 DeepSeek 67B | 单靠 MLA 结构降 93.3% |
| 5.76× | 8×H800 单节点的最大生成吞吐 | 实际部署的 DeepSeek 67B | 平均请求延迟降 5.76 倍 |

![三笔账与一张成绩单](images/fig04-ledger.png)

*图 4：42.5% 是每 T token 的 GPU 小时，93.3% 是部署缓存，5.76× 是最大吞吐；三个数不能互相换算。*

## 11 | SFT：150 万条、2 个 epoch

V2 的 SFT 数据是 150 万条：

- 120 万条有用性（helpfulness）；
- 30 万条安全性（safety）。

相比初版，论文提高了数据质量，重点是减少幻觉、提升写作。训练 2 个 epoch，学习率 5e-6。

评测包括：

- 标准基准：MMLU、ARC 等选择题，以及 GSM8K、MATH、HumanEval、MBPP、LiveCodeBench 等生成式任务；
- 指令遵循：IFEval，用 prompt-level loose accuracy；
- 开放式对话：MT-Bench、AlpacaEval 2.0、AlignBench。

下表是 Chat 模型的标准基准（后缀 s 表示 shot 数）：

| 指标 | 67B Chat | Qwen 72B | LLaMA3 70B | Mixtral 22B | V2 SFT | V2 RL |
|---|---|---|---|---|---|---|
| 上下文 | 4K | 32K | 8K | 64K | **128K** | **128K** |
| 激活 / 总参数 | 67B / 67B | 72B / 72B | 70B / 70B | 39B / 141B | 21B / 236B | 21B / 236B |
| TriviaQA 5s | 81.5 | 79.6 | 69.1 | 80.0 | 85.4 | **86.7** |
| NQ 5s | 47.0 | 46.9 | 44.6 | **54.9** | 51.9 | 53.4 |
| MMLU 5s | 71.1 | 76.2 | **80.3** | 77.8 | 78.4 | 77.8 |
| ARC-e 25s | 96.6 | 96.8 | 96.9 | 97.1 | 97.6 | **98.1** |
| ARC-c 25s | 88.9 | 91.7 | **92.6** | 90.0 | 92.5 | 92.3 |
| BBH 3s | 71.7 | 65.9 | 80.1 | 78.4 | **81.3** | 79.7 |
| AGIEval 0s | 46.4 | 62.8 | 56.6 | 41.4 | **63.2** | 61.4 |
| IFEval 0s | 55.5 | 57.3 | **79.7** | 72.1 | 64.1 | 63.8 |
| HumanEval 0s | 73.8 | 68.9 | 76.2 | 75.0 | 76.8 | **81.1** |
| MBPP 3s | 61.4 | 52.2 | 69.8 | 64.4 | 70.4 | **72.0** |
| CRUX-I 2s | 49.1 | 51.4 | 61.1 | 59.4 | 59.5 | **61.5** |
| CRUX-O 2s | 50.9 | 56.5 | **63.6** | **63.6** | 60.7 | 63.0 |
| LCB 0s | 18.3 | 18.8 | 30.5 | 25.0 | 28.7 | **32.5** |
| GSM8K 8s | 84.1 | 81.9 | **93.2** | 87.9 | 90.8 | 92.2 |
| MATH 4s | 32.6 | 40.6 | 48.5 | 49.8 | 52.7 | **53.9** |
| CMath 0s | 80.3 | **82.8** | 79.2 | 75.1 | 82.0 | 81.9 |
| CLUEWSC 5s | 78.5 | **90.1** | 85.4 | 75.8 | 88.6 | 89.9 |
| C-Eval 5s | 65.2 | **82.2** | 67.9 | 60.0 | 80.9 | 78.0 |
| CMMLU 5s | 67.8 | **82.9** | 70.7 | 61.0 | 82.4 | 81.6 |

*s = shot；LCB = LiveCodeBench；67B Chat = DeepSeek 67B Chat；Qwen 72B = Qwen1.5 72B Chat；LLaMA3 70B = LLaMA3 70B Instruct；Mixtral 22B = Mixtral 8x22B Instruct。*

四组观察。

**第一，SFT 把数学和代码拉起来了。** 基座到 SFT：GSM8K 79.2 → 90.8，MATH 43.6 → 52.7，HumanEval 48.8 → 76.8。这三项的提升远大于 MMLU（78.5 → 78.4）和中文选择题（C-Eval 81.7 → 80.9）。原因很直接：SFT 数据里有大量数学和代码，选择题不是 SFT 的重点。

**第二，RL 继续推数学和代码。** SFT 到 RL：HumanEval 76.8 → 81.1，GSM8K 90.8 → 92.2，MATH 52.7 → 53.9，LiveCodeBench 28.7 → 32.5，MBPP 70.4 → 72.0。RL 在代码和数学上的增益是稳定的。

**第三，指令遵循是明显短板。** IFEval 64.1/63.8，远低于 LLaMA3 的 79.7，也低于 Mixtral 的 72.1；只比 Qwen 的 57.3 高。论文没有专门解释这一点，但从 SFT 数据构成看，150 万条里数学、代码、写作占比高，指令遵循的细粒度格式约束不是重点。这是 V2 Chat 最容易被用户感知的弱项之一。

**第四，中文选择题仍然不如 Qwen。** C-Eval 80.9/78.0 对 Qwen 82.2，CMMLU 82.4/81.6 对 Qwen 82.9。SFT 没有改变基座的格局；Qwen 在中文考试上的优势延续到了 Chat。

还有一条表注需要记住：TriviaQA 和 NaturalQuestions 是 few-shot 评测，部分 Chat 模型（比如 LLaMA3 70B Instruct）可能不严格遵守格式约束，导致分数被低估。所以这两行的跨模型比较要谨慎，尤其不能拿 LLaMA3 的 69.1 直接说它“知识差”。

## 12 | RL：GRPO 与两阶段对齐

V2 的 RL 用 GRPO（Group Relative Policy Optimization），来自 DeepSeekMath。它的核心是**去掉 critic 模型**：对每个问题采样一组输出，用组内奖励的均值和标准差算优势，而不是训练一个和策略模型一样大的价值网络。

GRPO 的目标大致是：

- 对每个问题 q，从旧策略采样 G 个输出 {o_1, …, o_G}；
- 优势 A_i = (r_i − mean({r_1, …, r_G})) / std({r_1, …, r_G})；
- 最大化 clipped ratio × A_i，再减去 KL(π_θ || π_ref) 的惩罚。

这样省掉了 critic 的显存和训练成本，适合大模型 RL。

V2 的 RL 分两阶段：

**第一阶段：推理对齐。** 针对代码和数学，训练一个 RM_reasoning，用它的反馈优化策略。论文发现，代码和数学的 RL 能持续更久，能力还会继续涨，所以单独拉一个阶段。

**第二阶段：人类偏好对齐。** 用多奖励框架：

- RM_helpful：有用性；
- RM_safety：安全性；
- RM_rule：规则奖励；
- 最终奖励 r_i = c₁ · RM_helpful(o_i) + c₂ · RM_safety(o_i) + c₃ · RM_rule(o_i)。

奖励模型从 V2 Chat（SFT）初始化，用 point-wise 或 pair-wise loss 训练。代码偏好数据来自编译器反馈，数学偏好数据来自标准答案。论文强调在线 RL 明显优于离线 RL，所以专门实现了在线 RL 框架。

工程上有三个优化：

- 混合引擎：训练和推理用不同的并行策略，提高 GPU 利用率；
- 用 vLLM 做大 batch 推理；
- 设计 CPU offload/load 的调度策略，在速度和显存之间取平衡。

这些细节说明，V2 的 RL 不是“跑个 PPO 就完了”，而是一套为超大模型定制的在线 RL 系统。论文没有给 G、KL 系数 β、batch size、训练步数这些关键超参，复现难度不低。

## 13 | Chat 评测：开放对话强，指令遵循弱

**英文开放对话。** 下表是 MT-Bench 和 AlpacaEval 2.0（length-controlled win rate）：

| 模型 | MT-Bench | AlpacaEval 2.0 |
|---|---|---|
| DeepSeek 67B Chat | 8.35 | 16.6 |
| Mistral 8x22B Instruct v0.1 | 8.66 | 30.9 |
| Qwen1.5 72B Chat | 8.61 | 36.6 |
| LLaMA3 70B Instruct | 8.95 | 34.4 |
| DeepSeek-V2 Chat（SFT） | 8.62 | 30.0 |
| DeepSeek-V2 Chat（RL） | **8.97** | **38.9** |

RL 把 MT-Bench 从 8.62 拉到 8.97，略高于 LLaMA3 的 8.95；AlpacaEval 从 30.0 拉到 38.9，高于 Qwen 的 36.6 和 LLaMA3 的 34.4。这是 V2 Chat 最亮眼的一组数字：在当时的开源模型里，开放对话是第一梯队。

**中文开放对话。** 论文用 AlignBench（GPT-4-0613 打分），V2 Chat（RL）总分 7.91，排第二，仅次于 GPT-4-1106-Preview 的 8.01，高于 ERNIEBot 4.0 的 7.89；SFT 版 7.74。分项上：

| 模型 | 总分 | 中文推理 | 中文语言 |
|---|---|---|---|
| GPT-4-1106-Preview | **8.01** | **7.73** | 8.29 |
| DeepSeek-V2 Chat（RL） | 7.91 | 7.45 | **8.36** |
| ERNIEBot-4.0-202404 | 7.89 | 7.61 | 8.17 |
| DeepSeek-V2 Chat（SFT） | 7.74 | 7.30 | 8.17 |
| GPT-4-0613 | 7.53 | 7.47 | 7.59 |
| Qwen1.5-72B-Chat | 7.19 | 6.45 | 7.93 |
| DeepSeek-67B-Chat | 6.43 | 5.75 | 7.11 |

V2 的**中文语言**（基本任务、中文理解、综合问答、文本写作、角色扮演、专业能力）是 8.36，超过 GPT-4-1106 的 8.29，是所有模型里最高的；**中文推理**是 7.45，低于 GPT-4-1106 的 7.73 和 ERNIE 4.0 的 7.61。论文自己也说：中文语言理解很强，但推理能力仍落后于巨型模型。这个分项对比比总分更有信息量。

附录 F 的 SC-Math6 中文数学上，V2 Chat（RL）总分 84.54，低于 GPT-4 的 87.71，高于 ERNIE 4.0 的 84.38，是这张表里中文模型的最高分。也就是说，中文数学是 V2 的强项，但离 GPT-4 还有距离。

**对齐税。** RL 不是只涨不跌。SFT 到 RL：

- MT-Bench 8.62 → 8.97，AlpacaEval 30.0 → 38.9，开放对话明显提升；
- BBH 81.3 → 79.7，MMLU 78.4 → 77.8，IFEval 64.1 → 63.8，标准基准略降。

论文明确承认这是“alignment tax”，并说在数据处理和训练策略上做了很多努力，最终得到一个“可接受的权衡”。这和 InstructGPT 时代观察到的现象一致：偏好对齐会提升人类偏好，但可能伤害某些标准能力。V2 的选择是接受 1–2 分的标准基准回退，换开放对话的大幅提升。

## 14 | 讨论：SFT 数据量、对齐税、在线 RL

论文第 4.4 节讨论了三个问题，都是实践者关心的。

**SFT 数据量。** 此前有工作（Young 等，2024；Zhou 等，2024）认为不到 1 万条 SFT 数据就够。V2 的实验相反：少于 1 万条时，IFEval 明显下降。论文的解释是，模型掌握特定技能需要一定量的数据；模型越大，需要的数据可能越少，但不能完全消除。这个观察对“小数据 SFT”的流行说法是一个反例，至少说明在 V2 这个规模和数据构成下，1.5M 条不是浪费。

**对齐税。** 前面已经拆过：RL 提升开放对话，伤害 BBH 等标准基准。论文没有给出“无损对齐”的方法，只给了权衡。这个问题在 V3/R1 时代仍然是核心问题之一。

**在线 RL。** 论文发现在线 RL 明显优于离线 RL，所以投入大量工程实现在线框架。这个结论有上下文依赖性：在线 RL 需要高效的推理后端和调度，不是所有团队都值得做；离线 RL 在数据受限时可能更实际。论文也把更系统的在线/离线对比留作未来工作。

## 15 | DeepSeek-V2-Lite：把 MLA + MoE 下放到 16B

为了让社区能研究 MLA 和 DeepSeekMoE，论文还开源了 V2-Lite。配置：

- 27 层、隐藏维 2,048；
- MLA 16 头 × 128 维，KV 压缩维 512，**不做 query 压缩**，解耦 RoPE 每头 64 维；
- 除第 1 层外的 26 个 MoE 层：2 共享 + 64 路由，专家中间维 1,408，每 token 激活 6 个路由；
- 总参数 15.7B，激活 2.4B；
- 5.7T token，32K 上下文。

基座对比：

| 指标 | DeepSeek 7B | DeepSeekMoE 16B | V2-Lite |
|---|---|---|---|
| 架构 | MHA + 稠密 | MHA + MoE | MLA + MoE |
| 上下文 | 4K | 4K | 32K |
| 激活 / 总参数 | 6.9B / 6.9B | 2.8B / 16.4B | 2.4B / 15.7B |
| 训练 token | 2T | 2T | **5.7T** |
| MMLU | 48.2 | 45.0 | **58.3** |
| BBH | 39.5 | 38.9 | **44.1** |
| TriviaQA | 59.7 | 64.8 | 64.2 |
| NaturalQuestions | 22.2 | 25.5 | **26.0** |
| ARC-Easy | 67.9 | 68.1 | **70.9** |
| ARC-Challenge | 48.1 | 49.8 | **51.2** |
| AGIEval | 26.4 | 17.4 | **33.2** |
| HumanEval | 26.2 | 26.8 | **29.9** |
| MBPP | 39.0 | 39.2 | **43.2** |
| GSM8K | 17.4 | 18.8 | **41.1** |
| MATH | 3.3 | 4.3 | **17.1** |
| CMath | 34.5 | 40.4 | **58.4** |
| CLUEWSC | 73.1 | 72.1 | **74.3** |
| C-Eval | 45.0 | 40.6 | **60.3** |
| CMMLU | 47.2 | 42.5 | **64.3** |

*V2-Lite = DeepSeek-V2-Lite；它训练了 5.7T token，两个对照各训练 2T。*

Lite 的提升很大，尤其是数学：GSM8K 41.1 对 18.8/17.4，MATH 17.1 对 4.3/3.3。但必须看清一个混淆项：**Lite 训练了 5.7T token，两个对照只训练了 2T**。所以这不是纯粹的架构对比，数据量本身就能解释一部分提升。论文的贡献是“证明这套架构能下放到 16B 并训得动”，不是“同数据量下 Lite 一定强这么多”。

Chat 版同样有提升：MMLU 55.7、BBH 48.1、HumanEval 57.3、GSM8K 72.0、MATH 27.9、C-Eval 60.1、CMMLU 62.5，均高于 DeepSeek 7B Chat 和 DeepSeekMoE 16B Chat。同样要记住 5.7T vs 2T 的口径。

## 16 | 局限与没回答的问题

这篇论文的工程完成度很高，但仍有几处需要读者自己补。

**第一，三个成本数字都没有拆干净。** 42.5% 是 GPU 小时的合并结果，93.3% 是部署口径（MLA + 6-bit KV 量化，权重用 FP8），5.76× 是最大吞吐。论文没有给每项优化的单独贡献，也没有给不同 batch、不同序列长度下的延迟/吞吐曲线。想做容量规划的人，需要自己补这些数。

**第二，训练稳定性数据缺失。** 8.1T token 的 MoE 训练，没有 loss 曲线、梯度范数、路由熵、专家利用率、token 丢弃率。论文只提到加了 RMS Norm 和缩放因子来稳定输出，但没有说训练中是否出现 loss spike、路由坍缩、专家重启。这些恰恰是复现 MoE 时最贵的部分。

**第三，消融的规模有限。** MLA vs MHA 只做了 16B（1.33T token）和 250B（420B token）两组；GQA/MQA 的对比只在 7B（1.33T token）上做，GQA 只试了 8 组。最终 V2 是 236B、8.1T token，消融结论能不能直接外推到终态，论文没有证明。

**第四，长上下文只测了 NIAH。** 128K 的“捞针”能力成立，但多跳推理、摘要、跨段落一致性、Lost in the Middle 都没有测。NIAH 是一个很窄的探针，不能代表长上下文的全部能力。

**第五，评测口径有局限。** 所有模型在内部框架里评，部分生成式任务依赖 prompt 格式；Chat 模型的 few-shot 格式问题（论文自己在表注里承认）会影响 TriviaQA/NQ；AlignBench 由 GPT-4 打分；MMLU 的 Humanity-Moral 子集本身有文化争议，论文附录 E 显示三个标注者和标准答案的一致性只有 42.1%–66.7%。这些都不影响主结论，但影响单点分数的解读。

**第六，英文能力有结构性短板。** V2 的英文 token 不到 LLaMA3 的四分之一，HellaSwag、PIQA、TriviaQA、NQ 都落后；IFEval 64 远低于 LLaMA3 的 79.7。论文把英文差距归因于数据量，这是诚实的态度，但也意味着 V2 不是“英文全面对标 LLaMA3”的模型。

**第七，RL 细节不足以复现。** G、KL 系数、batch size、训练步数、奖励数据的规模和配比都没有给；在线 RL 的工程实现只给了三个优化点。对齐税的缓解方法也没有展开。对想做 RL 的团队，这篇论文给的是方向，不是配方。

**第八，“21B 激活”不等于“21B 成本”。** 236B 参数仍要全部存储（FP8 下约 236GB），专家并行仍有 all-to-all 通信，路由仍有调度开销。42.5% 是训练 GPU 小时的节省，不是端到端 TCO 的节省；93.3% 是 KV cache 的节省，不是显存的全部节省。

**第九，没有和 GPT-4 在标准基准上正面比较。** 论文的对比对象是开源模型；GPT-4 只出现在 AlignBench 的评审和少量讨论里。V2 的定位是“开源第一梯队”，不是“GPT-4 级”。论文结尾说下一步目标是 GPT-4 级，那是未来工作，不是这篇的结论。

**第十，模态和语言有限。** 只支持文本，主要是中英文；其他语言能力有限，论文明确说“beyond Chinese and English, use with caution”。多模态是未来工作。

## 17 | 后视镜：V2 留下了什么

V2 不是终点，但它把两条路线固定下来了。

**MLA 成为默认选项之一。** V2 之后，MLA 的“潜变量缓存 + 解耦 RoPE”被 DeepSeek 自己的 V3 完整继承，也被后续不少开源模型借鉴。它解决的问题很具体：长上下文推理的 KV cache 是显存和带宽的双重瓶颈，GQA/MQA 省缓存但掉质量，MLA 用低秩联合压缩给出了第三条路。今天再看“128K 上下文”这件事，MLA 式的缓存压缩已经是绕不开的设计空间。

**DeepSeekMoE 的配方被放大。** V2 用的是 2 共享 + 160 路由、top-6；V3 把它改成 1 共享 + 256 路由、top-8，前三层稠密，路由从 softmax 改成 sigmoid，负载均衡从辅助损失改成 aux-loss-free，加上多 token 预测（MTP）和 FP8 训练。V3 的 671B/37B 不是另起炉灶，而是在 V2 的蓝图上继续施工：专家更多、粒度更细、路由更稳、训练更省。

**GRPO 从对齐工具变成推理工具。** V2 用 GRPO 做人类偏好对齐，分两阶段：先推理（代码/数学），再偏好。R1 把 GRPO 推到推理训练的核心位置，用可验证奖励做大规模 RL。V2 不是 R1，但 R1 能成立的前提之一，是 V2/V3 这套“大容量、低激活”的 MoE 把 RL 的算力账做平了。

**“经济性”成为架构目标。** V2 之前，开源模型的叙事主要是“更大、更强”；V2 之后，“每 token 激活多少、KV cache 多少、训练 GPU 小时多少”变成必须一起报的数字。这不是 V2 一家推动的，但 V2 是把这个账本讲得最完整的一篇之一。

回头看，V2 留下了三样东西：

- 一个可复用的注意力结构（MLA），把 KV cache 从“必须付的显存税”变成“可以压缩的潜变量”；
- 一套可复用的 MoE 配置（细粒度 + 共享专家 + 设备受限路由 + 三个均衡损失），把 236B 的容量压到 21B 的激活；
- 一种可复用的叙事方式：不只看 benchmark，而是把容量、训练成本、推理成本分开记账。

## 18 | 结论

DeepSeek-V2 的贡献可以用一句话概括：**它在 236B 总参数的容量下，用 MLA 和 DeepSeekMoE 同时改写了训练和推理两笔成本账。**

具体来说：

- MLA 把 K/V 联合压成 512 维潜变量，再用 64 维解耦键承载 RoPE；每 token 每层缓存从 MHA 的 32,768 个元素降到 576 个，结构上缩减 98.2%，部署口径（含 6-bit 量化）相比 DeepSeek 67B 缩减 93.3%；
- DeepSeekMoE 用 2 个共享专家 + 160 个路由专家、top-6 激活，把 236B 参数压到 21B 激活；59 个 MoE 层、第 1 层稠密，专家占总参数约 95%；
- 两者合起来，V2 相比 DeepSeek 67B 省 42.5% 的训练 GPU 小时，最大生成吞吐提升到 5.76 倍，MMLU 78.5，在当时的开源模型里属于第一梯队。

它的局限同样清楚：英文常识不如 LLaMA3 70B，IFEval 偏弱，中文选择题不如 Qwen1.5 72B，RL 有对齐税，长上下文只测了 NIAH，训练稳定性和 RL 细节披露不足。但这些局限没有推翻主结论，反而划出了后续工作的方向——V3 用 aux-loss-free 路由和 MTP 继续压训练成本，R1 用 GRPO 把推理能力推到新高度，都是在 V2 的成本结构上继续施工。

对做模型的人来说，这篇论文最实用的部分不是 78.5 的 MMLU，而是三张账：

- **参数账**：236B 总参数、21B 激活、11.2× 杠杆；专家占 95%，注意力约 9B；
- **缓存账**：同配置 MHA 32,768 → MLA 576 个元素/层/token；128K 序列从 515GB 降到 9GB（FP16）或 3.4GB（6-bit）；
- **训练账**：300.6K → 172.8K GPU 小时/T token；省 42.5%。

这三张账比任何单点分数都更容易迁移到自己的训练和部署里。V2 的启示也在这里：**大模型的竞争不只是“谁参数多”，而是“谁能在给定预算下，把容量、训练成本、推理成本同时往前推”。**

## 参考文献

1. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., Polosukhin, I. Attention Is All You Need. NeurIPS, 2017.
2. Shazeer, N. Fast Transformer Decoding: One Write-Head Is All You Need. arXiv:1911.02150, 2019.
3. Ainslie, J., Lee-Thorp, J., de Jong, M., Zemlyanskiy, Y., Lebrón, F., Sanghai, S. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. arXiv:2305.13245, 2023.
4. Su, J., Lu, Y., Pan, S., Murtadha, A., Wen, B., Liu, Y. RoFormer: Enhanced Transformer with Rotary Position Embedding. Neurocomputing, 2024.
5. Peng, B., Quesnelle, J., Fan, H., Shippole, E. YaRN: Efficient Context Window Extension of Large Language Models. arXiv:2309.00071, 2023.
6. Dai, D., Deng, C., Zhao, C., et al. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066, 2024.
7. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., Chen, Z. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR, 2021.
8. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961, 2021.
9. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q. V., Hinton, G. E., Dean, J. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR, 2017.
10. Rajbhandari, S., Rasley, J., Ruwase, O., He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC, 2020.
11. Qi, P., Wan, X., Huang, G., Lin, M. Zero Bubble Pipeline Parallelism. arXiv:2401.10241, 2024.
12. Kwon, W., Li, Z., Zhuang, S., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP, 2023.
13. Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., Zhang, M., Li, Y. K., Wu, Y., Guo, D. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
14. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
15. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
16. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
17. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
18. Mistral AI. Mixtral 8x22B. 2024.
19. AI@Meta. Llama 3 Model Card. 2024.
20. Bai, J., Bai, S., Chu, Y., et al. Qwen Technical Report. arXiv:2309.16609, 2023.
21. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
22. Dubois, Y., Gal, B., Liang, P., Hashimoto, T. Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators. arXiv:2404.04475, 2024.
23. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
24. Liu, X., Lei, X., Wang, S., et al. AlignBench: Benchmarking Chinese Alignment of Large Language Models. arXiv:2311.18743, 2023.
25. Zhou, J., Lu, T., Mishra, S., et al. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
26. Jain, N., Han, K., Gu, A., et al. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. arXiv:2403.07974, 2024.
27. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., Steinhardt, J. Measuring Massive Multitask Language Understanding. ICLR, 2021.
28. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. NeurIPS, 2023.
29. Li, H., Zhang, Y., Koto, F., et al. CMMLU: Measuring Massive Multitask Chinese Understanding. arXiv:2306.09212, 2023.
30. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027, 2020.
31. Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., Choi, Y. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
32. Bisk, Y., Zellers, R., Le Bras, R., Gao, J., Choi, Y. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI, 2020.
33. Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., Tafjord, O. Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457, 2018.
34. Lai, G., Xie, Q., Liu, H., Yang, Y., Hovy, E. H. RACE: Large-Scale Reading Comprehension Dataset from Examinations. EMNLP, 2017.
35. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
36. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
37. Joshi, M., Choi, E., Weld, D., Zettlemoyer, L. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. arXiv:1705.03551, 2017.
38. Kwiatkowski, T., Palomaki, J., Redfield, O., et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
39. Dua, D., Wang, Y., Dasigi, P., Stanovsky, G., Singh, S., Gardner, M. DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL, 2019.
40. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
41. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
42. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
43. Zheng, C., Huang, M., Sun, A. CHID: A Large-Scale Chinese Idiom Dataset for Cloze Test. ACL, 2019.
44. Xu, L., Hu, H., Zhang, X., et al. CLUE: A Chinese Language Understanding Evaluation Benchmark. COLING, 2020.
45. Sun, K., Yu, D., Yu, D., Cardie, C. Probing Prior Knowledge Needed in Challenging Chinese Machine Reading Comprehension. TACL, 2019.
46. Cui, Y., Liu, T., Che, W., et al. A Span-Extraction Dataset for Chinese Machine Reading Comprehension. EMNLP, 2019.
47. Wei, T., Luan, J., Liu, W., et al. CMATH: Can Your Language Model Pass Chinese Elementary School Math Test? arXiv:2306.16636, 2023.
48. Gu, A., Rozière, B., Leather, H., et al. CRUXEval: A Benchmark for Code Reasoning, Understanding and Execution. arXiv:2401.03065, 2024.
49. Zhong, W., Cui, R., Guo, Y., et al. AGIEval: A Human-Centric Benchmark for Evaluating Foundation Models. arXiv:2304.06364, 2023.
50. High-Flyer. HAI-LLM: An Efficient and Lightweight Tool for Training Large Models. 2023.
51. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR, 2019.
52. Dao, T. FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning. arXiv:2307.08691, 2023.
53. Riquelme, C., Puigcerver, J., Mustafa, B., et al. Scaling Vision with Sparse Mixture of Experts. NeurIPS, 2021.
54. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
55. Young, A., Chen, B., Li, C., et al. Yi: Open Foundation Models by 01.AI. arXiv:2403.04652, 2024.
56. Zhou, C., Liu, P., Xu, P., et al. LIMA: Less Is More for Alignment. NeurIPS, 2023.
57. Hooper, C., Kim, S., Mohammadzadeh, H., et al. KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization. arXiv:2401.18079, 2024.
58. Zhao, Y., Lin, C.-Y., Zhu, K., et al. Atom: Low-Bit Quantization for Efficient and Accurate LLM Serving. arXiv:2310.19102, 2023.
59. Du, N., Huang, Y., Dai, A. M., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML, 2022.
60. Zhang, B., Sennrich, R. Root Mean Square Layer Normalization. NeurIPS, 2019.
