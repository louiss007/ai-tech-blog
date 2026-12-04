# PEFT 微调（六）：7B 模型实战、评估与避坑

> 先跑通，再放大，最后用评估决定配置
>
> 适合读者：准备跑第一个 LoRA/QLoRA 实验的工程师

前面讲了原理和选型。

这一篇落到实操：一个 7B 模型，从数据到部署，怎么跑、怎么评估、怎么排错。

## 01 | 先跑通一个 7B 实验

环境建议：

```bash
pip install transformers peft bitsandbytes
pip install accelerate trl datasets
```

版本不匹配是常见坑：transformers、peft、bitsandbytes、CUDA 要互相兼容。先用一个小模型跑通，再换 7B。

数据用 JSONL，每行一条：

```json
{"instruction": "把句子翻译成英文",
 "input": "今天天气很好",
 "output": "The weather is nice today."}
```

数据格式不对，后面的训练全白费。重点检查：字段名、chat template、特殊 token、答案截断。

对话数据可以用 messages 格式，但一定要套模型的 chat template。

指令微调只对 assistant 回复算 loss，用户输入 mask 掉。

LoRA 配置：

```python
config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    task_type="CAUSAL_LM",
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ],
)
```

如果模块名不对，先打印 `named_modules()`；如果显存不够，先减 r 和 target modules。

QLoRA 配置：

```python
bnb = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.bfloat16,
)
model = prepare_model_for_kbit_training(model)
```

QLoRA 还要加 `optim="paged_adamw_8bit"` 和 `gradient_checkpointing=True`，否则显存可能还是不够。

训练参数起点：

| 参数 | 建议 | 说明 |
|---|---|---|
| batch | 1–2 | 配合梯度累积 |
| 梯度累积 | 8–32 | 等效 batch 8–64 |
| 最大长度 | 1024–2048 | 按显存调整 |
| 学习率 | 1e-4–3e-4 | QLoRA 用 1e-4 |
| epoch | 1–3 | 小数据 2–3 |
| 梯度检查点 | 开启 | 用计算换显存 |

这些参数是起点，不是最优。先用小数据跑 50–100 步，确认 loss 下降、显存稳定，再放大。

![7B 实战：从数据到部署](images/fig15-practical-loop.png)

*图 1：先跑通，再放大，最后用评估决定配置。*

先跑 50–100 步，确认三件事：

- loss 在下降；
- 显存稳定；
- 吞吐没有异常掉速。

再跑完整训练。

## 02 | 评估不能只看 loss

Loss 只反映训练分布，不代表任务效果。

至少评估六层：

| 层次 | 评什么 | 方法 |
|---|---|---|
| 训练损失 | 收敛/过拟合 | train vs val |
| 任务指标 | 准确率/F1 | 任务评测集 |
| 生成质量 | 格式/事实性 | 人工抽检 |
| 回归能力 | 通用/安全 | 回归测试集 |
| 鲁棒性 | 换 prompt/长度 | 扰动测试 |
| 成本 | 延迟/吞吐/显存 | 压测 |

评估集要覆盖真实流量，不要只覆盖训练分布。LoRA 很容易在训练集上表现很好，换一个 prompt 就崩。

![评估不能只看 loss](images/fig16-evaluation.png)

*图 2：六个层次，少一层都可能翻车。*

几个实践建议：

- 固定评测集和评测脚本；
- 至少 2–3 个随机种子；
- 做消融：秩、模块、学习率、数据量；
- 保留基线：基座、上一版适配器；
- 看长尾，不只看平均；
- 线上 A/B，离线指标和真实反馈经常不一致。

统计显著性也要看。小评测集上的 1–2 个百分点差异，可能只是随机波动。至少跑 2–3 个种子，报告均值和方差。

用 LLM-as-judge 要注意偏差：长度偏好、格式偏好、位置偏好。

要用人工标注校准，不要用同一个模型既生成又评审。

## 03 | 常见问题排查

| 现象 | 原因 | 处理 |
|---|---|---|
| Loss 不降 | lr 太低、模块错 | 提 lr、查模块名 |
| Loss 震荡 | lr 太高、数据噪声 | 降 lr、清洗数据 |
| OOM | 序列长、batch 大 | 减长度、开 checkpoint |
| 适配器无效 | 未激活、合并失败 | 查 set_adapter |
| 过拟合 | 数据少、epoch 多 | 早停、降秩、加 dropout |
| 合并后变差 | 精度不一致 | BF16 合并、对比输出 |
| QLoRA 太慢 | 反量化、换页 | 换 BF16、减序列 |

排查时先做最小复现：一条样本、batch=1、短序列，确认能过拟合。如果一条样本都过拟合不了，问题通常在数据或 loss mask。

排查顺序：先看数据，再看配置，最后看代码。

大多数“模型不学”的问题，最后都发现是数据格式或 loss mask 错了。

## 04 | 五个常见误区

**误区一：LoRA 一定和全量一样好。**

不一定。任务越偏离预训练分布，差距越大。

**误区二：参数少就等于显存少。**

基座和激活值仍然占大头。长上下文下，激活值可能远超 LoRA 参数。

**误区三：秩越大越好。**

大秩增加参数量和过拟合风险，收益递减。用评估决定。

**误区四：PEFT 不会遗忘。**

冻结基座降低遗忘，但不等于零遗忘。多任务顺序训练仍要回归评估。

**误区五：适配器可以随便下载。**

适配器是权重制品，有后门、许可和数据泄露风险。生产环境要扫描、隔离、评估。

这五个误区有一个共同点：把“参数效率”误当成“效果免费”。PEFT 交换的是容量、显存和工程复杂度，不是魔法。

## 05 | 趋势与总结

几个趋势：

- PEFT 从单任务工具，变成模型服务基础设施；
- 多 LoRA 批处理、适配器路由、热更新会成为标配；
- 自适应秩、结构化适配继续演进；
- 量化与 PEFT 深度融合；
- 多模态、Agent 场景会更多使用 LoRA；
- 适配器格式、许可、安全扫描会逐步标准化。

对工程团队来说，下一步不是“选哪个方法”，而是“怎么把适配器管起来”：版本、路由、缓存、灰度、回滚、安全扫描。

如果只记住五句话：

1. 全量微调贵在训练状态和存储，不只是权重。
2. LoRA 用低秩分解把更新压成两个小矩阵，合并后推理零延迟。
3. QLoRA 把基座压到 4-bit，65B 可以跑单张 48GB。
4. 不同 PEFT 方法交换的是不同东西，没有全能方法。
5. 选型看场景，评估决定配置。

PEFT 的意义，不只是省显存。

它把微调从“每个任务复制一个模型”，变成“共享基座 + 增量适配器”的可运营模式。

理解每种方法的假设和边界，才能在实际项目里做出正确的交换。

如果只能做一件事，先把评估闭环搭起来。没有评估，秩、alpha、数据量都只能靠猜。

*系列完*

## 参考文献

1. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
2. Dettmers, T., et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS 2023. arXiv:2305.14314.
3. Biderman, D., et al. LoRA Learns Less and Forgets Less. TMLR 2024. arXiv:2405.09673.
4. Liu, S.-Y., et al. DoRA: Weight-Decomposed Low-Rank Adaptation. ICML 2024. arXiv:2402.09353.
5. Sheng, Y., et al. S-LoRA: Serving Thousands of Concurrent LoRA Adapters. MLSys 2024. arXiv:2311.03285.
6. Chen, L., et al. Punica: Multi-Tenant LoRA Serving. MLSys 2024. arXiv:2310.18547.
7. Yadav, P., et al. TIES-Merging: Resolving Interference When Merging Models. NeurIPS 2023. arXiv:2306.01708.
8. Zhao, Z., et al. Merging LoRAs like Playing LEGO. ICLR 2025. arXiv:2409.16167.
