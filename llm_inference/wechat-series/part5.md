# 模型推理与推理加速（五）：加速技术全景，从量化到 FlashAttention

> 先分清每种技术在哪一层解决问题，再谈组合
>
> 适合读者：正在做推理选型、压测和成本优化的同学

推理加速的技术名词很多：量化、剪枝、蒸馏、FlashAttention、PagedAttention、连续批处理、投机解码、张量并行……

如果把它们当成一堆“加速开关”，很容易选错。

更有效的方式是先分层：每一类技术解决的是计算、显存、带宽、调度还是服务问题。

这一篇先给全景表，再重点讲两个最常用的技术：量化和 FlashAttention。

## 01 | 一张分类表

| 类别 | 代表技术 | 解决什么 |
| --- | --- | --- |
| 模型压缩 | 量化、剪枝、蒸馏 | 降参数、降精度、降计算 |
| 算子优化 | FlashAttention、融合算子 | 降显存读写和 kernel 开销 |
| 内存管理 | PagedAttention、Prefix Cache | 降碎片、提并发、复用前缀 |
| 并行 | TP、PP、DP、EP | 单卡放不下或吞吐不够 |
| 解码加速 | 投机解码、Medusa | 降低串行解码步数 |
| 服务调度 | 连续批处理、分块 Prefill | 提高 GPU 利用率和稳定性 |
| 硬件部署 | FP8、NPU、边缘推理 | 用更低成本或更低延迟运行 |

这些技术有耦合，不能孤立看。

比如 PagedAttention 需要自定义注意力 kernel；量化后的权重需要对应的 GEMM kernel，否则反量化开销会吃掉收益；投机解码需要调度器支持一次验证多个 Token，和逐 Token 调度存在冲突。

## 02 | 量化是什么

量化是把 FP32、FP16、BF16 用更低比特表示，比如 FP8、INT8、INT4。

核心是仿射映射：

```text
x_q = round(x / scale) + zero_point
x_deq = (x_q - zero_point) × scale
```

`scale` 是缩放因子，`zero_point` 是零点偏移。

收益来自三个层面：

1. 显存占用下降：FP16 到 INT8 减半，到 INT4 降到 1/4；
2. 显存带宽下降：Decode 读取量减少；
3. 低精度算力：FP8/INT8 的 Tensor Core 吞吐通常是 FP16 的 2 倍。

代价是数值精度损失。

量化误差会累积，可能表现为输出质量下降、长文本退化、JSON 格式不稳定、拒答行为改变。

## 03 | 量化谁：权重、激活还是 KV

| 对象 | 做法 | 主要风险 |
| --- | --- | --- |
| 只量化权重 | 激活保持 FP16/BF16 | 反量化开销，Prefill 不受益 |
| 权重加激活 | W8A8，低精度矩阵乘 | 激活离群值导致掉点 |
| KV Cache | K/V 用 FP8/INT8 | 长上下文精度风险 |
| 混合精度 | 敏感层保持高精度 | 配置复杂，需要逐层分析 |

实践中最常见的是 weight-only INT4/INT8，部署简单，Decode 收益大；以及 FP8 W8A8，在新一代 GPU 上收益全面。

KV 量化通常作为长上下文场景的补充手段。

## 04 | 常见精度怎么选

| 格式 | 相对显存 | 适用场景 |
| --- | --- | --- |
| FP32 | 1.0 | 精度基准，一般不用于推理 |
| FP16 | 0.5 | 推理基线，老硬件支持好 |
| BF16 | 0.5 | 训练和推理主流，范围大 |
| FP8 | 0.25 | H100 及更新硬件，权重和激活 |
| INT8 | 0.25 | W8A8，硬件支持广 |
| INT4 | 0.125 | 权重量化，显存受限场景 |

几个细节。

FP16 动态范围窄，大模型激活容易溢出，所以训练和不少推理场景更常用 BF16。

FP8 的关键是缩放策略：per-tensor 简单但精度差，per-channel 或 per-token 更准但开销大，块级缩放是折中。

INT4 通常只用于权重，激活仍保持 FP16/BF16，因为激活离群值对 4bit 太敏感。

![精度光谱](images/fig09-precision-spectrum.png)

*图 9：精度格式的光谱，越往右越省显存，也越需要质量回归。*

## 05 | PTQ 还是 QAT

**PTQ，训练后量化。** 训练完成后，用少量校准数据确定 scale。成本低，几分钟到几小时，主流工具链都支持。

**QAT，量化感知训练。** 在训练或微调中模拟量化误差。效果通常更好，尤其是 4bit 以下，但需要完整训练资源和量化训练框架。

工程上优先 PTQ：先做 FP8 或 INT8，做业务评测；质量不达标，再考虑 QAT 或混合精度。

QAT 只在“量化收益必须拿到、PTQ 质量不够”时才值得投入。

## 06 | 常见量化方法

| 方法 | 核心思路 | 适用 |
| --- | --- | --- |
| GPTQ | 逐层最小化量化误差 | 4bit 权重 |
| AWQ | 保护激活幅值大的显著通道 | 4bit 权重 |
| SmoothQuant | 把激活离群值迁移到权重 | INT8 全量化 |
| LLM.int8 | 离群值 FP16，其余 INT8 | 显存受限 |
| GGUF | 面向 CPU 和端侧的块量化 | 本地部署 |
| FP8 | 利用新硬件 FP8 算力 | 数据中心推理 |

没有“最好”的方法，只有和硬件、引擎、任务匹配的方法。

选型时先确认推理引擎支持哪种格式、对应 kernel 是否成熟，再看精度。

## 07 | 量化评估：不能只看困惑度

量化上线前必须做业务级回归。

- 领域语料的困惑度变化；
- 业务评测集准确率；
- 长上下文召回和位置鲁棒性；
- 指令遵循和人工偏好；
- JSON、工具调用的解析成功率；
- 拒答率、越狱防护、敏感内容；
- 多语言和代码能力；
- 真实流量下的延迟、吞吐、显存。

一个常被忽略的点：量化对“能力”和“行为”的影响可能不对称。

模型可能仍然答对问题，但变得更啰嗦、更少拒答、更容易输出格式错误的 JSON。这些在困惑度上看不出来，却会直接影响产品。

## 08 | FlashAttention：注意力为什么慢

标准注意力：

```text
S = Q K^T / sqrt(d)
P = softmax(S)
O = P V
```

中间矩阵 S 和 P 都是 N×N。

问题有两个：

- 显存占用 O(N²)；
- HBM 读写 O(N²)。标准实现要把 S 写入显存，读出来做 softmax，再写回，再读出来做 PV。

序列越长，物化注意力矩阵的成本越高。

## 09 | FlashAttention 怎么优化

核心是三件事：分块、在线 softmax、不物化中间矩阵。

做法是：

1. 把 Q 分成能放进片上缓存的小块；
2. 对每个 Q 块，遍历所有 K/V 块；
3. 用在线 softmax 维护当前最大值和归一化因子；
4. 直接累加 P V 到输出，不把完整 P 写回显存。

效果：

- 显存从 O(N²) 降到 O(N)；
- HBM 访问大幅减少；
- 结果是精确注意力，不是近似；
- 长序列 Prefill 通常有数倍加速。

FlashAttention-2 减少了非矩阵乘 FLOPs，优化了工作划分；FlashAttention-3 面向 Hopper，利用异步流水和 FP8。

![FlashAttention 的分块](images/fig10-flashattention.png)

*图 10：FlashAttention 用分块和在线 softmax，避免物化 N×N 矩阵。*

## 10 | FlashAttention 的边界

它不是万能的。

- 依赖硬件和 kernel 实现，不同 head_dim、数据类型、mask 组合支持不同；
- 对短序列 Decode 收益有限，因为 Decode 的瓶颈是权重和 KV 读取，不是注意力矩阵物化；
- 和 RoPE、GQA、分页 KV、滑动窗口组合时，实现复杂；
- 不同 kernel 的归约顺序可能带来微小数值差异。

一个实用判断：TTFT 高且上下文长，优先查 FlashAttention；TPOT 高且上下文不长，它大概率不是答案。

## 11 | 小结

量化解决“读得太多”，FlashAttention 解决“注意力读写太多”。

前者主要帮 Decode 降带宽、帮长上下文省显存；后者主要帮长 Prefill 降 IO。

下一篇讲服务层的三个关键机制：连续批处理、分页 KV 和投机解码。它们决定高并发下的吞吐和延迟上限。

*下一篇：高吞吐服务，连续批处理、分页 KV 与投机解码*

## 参考文献

1. Jacob, B., et al. Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference. CVPR 2018.
2. Frantar, E., et al. GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers. ICLR 2023.
3. Lin, J., et al. AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration. MLSys 2024.
4. Xiao, G., et al. SmoothQuant: Accurate and Efficient Post-Training Quantization for Large Language Models. ICML 2023.
5. Dettmers, T., et al. LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale. NeurIPS 2022.
6. Micikevicius, P., et al. FP8 Formats for Deep Learning. arXiv:2209.05433, 2022.
7. Dao, T., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS 2022.
8. Dao, T. FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning. arXiv:2307.08691, 2023.
9. Shah, J., et al. FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision. arXiv:2407.08608, 2024.
