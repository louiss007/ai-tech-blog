# PEFT 微调（四）：QLoRA 如何把 65B 塞进 48GB

> 4-bit 基座、双重量化、分页优化器：省下的不只是显存
>
> 适合读者：显卡不够、又想把大模型跑起来的工程师

LoRA 把可训练参数压到 0.6%，但基座还是 14GB（7B，BF16）。

65B 模型，BF16 基座约 130GB，单卡根本放不下。

QLoRA 的思路很直接：

**既然基座冻结，为什么不把它压到 4-bit？**

## 01 | 三件套

QLoRA 由三部分组成：

| 组件 | 作用 | 关键点 |
|---|---|---|
| NF4 | 把基座压到 4-bit | 面向正态分布 |
| 双重量化 | 压缩量化常数 | 省 0.373 bit/参数 |
| 分页优化器 | 显存尖峰兜底 | 换出到 CPU |

这三件事解决的是不同问题：NF4 降权重，双重量化降常数，分页优化器兜底显存尖峰。少一个，QLoRA 的显存账本就不成立。

![QLoRA 的三件套](images/fig09-qlora-stack.png)

*图 1：NF4 + 双重量化 + 分页优化器。*

## 02 | NF4：为权重分布定制的 4-bit

传统 INT4 把数值均匀切成 16 档。

但预训练权重近似服从零均值正态分布：大部分值集中在 0 附近，极端值很少。

均匀量化会把大量桶浪费在尾部，0 附近的分辨率不够。

NF4 用分位数量化：

1. 假设权重服从标准正态分布；
2. 按累计分布把概率质量等分成 16 份；
3. 取分位点作为量化值；
4. 每 64 个参数一块，做 absmax 归一化。

NF4 的关键不是“4-bit”本身，而是“把有限的 16 个桶放在概率质量高的地方”。这比均匀量化更适合权重分布。

简化过程：

```text
absmax = max(|x|)
x_norm = x / absmax
q = 最近的分位点
x_dequant = q * absmax
```

这样每个桶包含的概率质量接近，在 4-bit 下保留更多有效信息。

实际实现是分块的：每 64 个参数一块，各自算 absmax。这样离群值不会影响整个张量。

![NF4 与 INT4 的分桶方式](images/fig10-nf4-vs-int4.png)

*图 2：INT4 等宽分桶，NF4 等概率分桶。*

## 03 | 双重量化：省的是常数

分块量化要为每块存一个缩放常数。

如果常数用 32-bit，每 64 个参数多 4 字节，折合 0.5 bit/参数。

65B 模型，这相当于约 4GB。

QLoRA 把这些常数再量化一次：

- 第一层：每 64 个权重一个 absmax；
- 第二层：每 256 个 absmax 一块，用 8-bit。

额外开销从 0.5 bit/参数降到约 0.127 bit/参数。

节省约 0.373 bit/参数，65B 约省 3GB。

数字不大，但在 48GB 卡上，往往是“能不能跑起来”的关键。

可以把双重量化理解成“量化量化器”：权重已经压到 4-bit，但保存缩放常数还要花空间，于是把常数也压一次。

## 04 | 分页优化器

即使权重压到 4-bit，训练中仍可能出现显存尖峰。

长序列、梯度检查点、batch 抖动，都可能导致瞬时 OOM。

分页优化器基于 NVIDIA 统一内存：

- 显存不足时，把优化器状态换出到 CPU；
- 显存恢复后再换入。

它不会让训练变快，但能显著降低“差一点就 OOM”的失败率。

注意，它依赖 CUDA 和统一内存支持，不是所有平台都能用。

它不是训练加速技术，而是稳定性技术。显存够的时候，不需要它；显存刚好卡在边界时，它很有用。

## 05 | 显存账本与配置

数量级对比：

| 模型 | BF16 基座 | 4-bit 基座 |
|---|---|---|
| 7B | 约 14GB | 约 3.5GB |
| 13B | 约 26GB | 约 6.5GB |
| 65B | 约 130GB | 约 32.5GB |

注意，这是权重显存，不含激活值。7B 在 8–12GB 显存可起步，指的是 batch=1、序列适中、开梯度检查点的情况。

如果显存刚好够 BF16 LoRA，优先 BF16；QLoRA 更适合“显存不够”，而不是“想更快”。

![4-bit 基座把门槛打下来](images/fig11-qlora-memory.png)

*图 3：65B 的权重从 130GB 降到 32.5GB。*

加载 4-bit 基座：

```python
bnb = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
)
```

`bnb_4bit_compute_dtype` 建议用 BF16。FP16 在部分数值范围容易溢出，老卡再考虑 FP16 + 损失缩放。

挂 LoRA 前先调用：

```python
model = prepare_model_for_kbit_training(model)
```

训练参数建议：

- 优化器：`paged_adamw_8bit`；
- 梯度检查点：开启；
- 学习率：1e-4 左右；
- batch：1，配合梯度累积。

QLoRA 的训练速度通常比 BF16 LoRA 慢 20%–40%。如果显存够，BF16 LoRA 往往更划算；QLoRA 的价值是把“跑不起来”变成“能跑”。

可以用一个小实验对比：同样数据、同样步数，分别跑 BF16 LoRA 和 QLoRA，记录显存峰值、tokens/s 和最终指标。

## 06 | 部署与局限

QLoRA 训练完，部署有三条路：

| 路径 | 优点 | 缺点 |
|---|---|---|
| 4-bit 基座 + 适配器 | 显存最省 | 推理有反量化开销 |
| 合并到 BF16 | 推理零额外开销 | 显存占用高 |
| 合并后再量化 | 平衡 | 多一次量化误差 |

推荐流程是：训练用 QLoRA，导出适配器，在 BF16 基座上合并并验证，再按部署显存决定是否量化。

如果只是离线批量推理，合并后导出最省心；如果是在线多租户，保留适配器更灵活。

注意：

- 不要在 4-bit 权重上直接合并；
- 合并前后要做输出对比；
- 多适配器可以保留 4-bit 基座；
- 推理引擎支持不同，先小流量验证。

QLoRA 的局限：

- 训练更慢，反量化有开销；
- 量化误差在敏感任务上可能放大；
- 分页优化器有平台限制；
- 激活值仍然存在，长上下文要单独算账。

一个常见误区是“QLoRA 一定比 LoRA 省”。省的是基座权重，训练更慢，量化有误差；显存够时，BF16 LoRA 通常更快、更稳。

下一篇，横向对比 Adapter、Prefix、Prompt、IA3、BitFit、DoRA。

*下一篇：Adapter、Prefix、DoRA 怎么选？*

## 参考文献

1. Dettmers, T., et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS 2023. arXiv:2305.14314.
2. Dettmers, T., et al. LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale. NeurIPS 2022. arXiv:2208.07339.
3. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
4. Biderman, D., et al. LoRA Learns Less and Forgets Less. TMLR 2024. arXiv:2405.09673.
