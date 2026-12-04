# PEFT 微调（三）：LoRA 工程落地与数据策略

> 配置只是开始，数据、合并和部署才是坑
>
> 适合读者：准备把 LoRA 跑上生产环境的工程师

## 01 | 一个最小的 LoRA 层

先看 LoRA 到底改了什么。

```python
class LoRALinear(nn.Module):
    def __init__(self, base, r=8, alpha=16):
        super().__init__()
        self.base = base
        for p in base.parameters():
            p.requires_grad = False
        self.scaling = alpha / r
        self.A = nn.Parameter(
            torch.empty(r, base.in_features)
        )
        self.B = nn.Parameter(
            torch.zeros(base.out_features, r)
        )
        nn.init.kaiming_uniform_(
            self.A, a=math.sqrt(5)
        )

    def forward(self, x):
        out = self.base(x)
        lora = x @ self.A.T @ self.B.T
        return out + self.scaling * lora
```

几个要点：

- A 的形状是 r × in_features；
- B 的形状是 out_features × r；
- B 零初始化，训练开始时输出不变；
- 合并时把 scaling × B @ A 加回原权重。

真实实现还要处理 bias、dtype、量化和多适配器，PEFT 已经封装好了。

这段代码省略了设备和异常处理，但已经把 LoRA 的核心讲清楚了：一条冻结的原路径，加一条低秩旁路。

![LoRA 工程流水线](images/fig07-engineering-pipeline.png)

*图 1：配置只是开始，数据、合并和评估决定成败。*

## 02 | PEFT 配置

```python
from peft import LoraConfig, get_peft_model

config = LoraConfig(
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
model = get_peft_model(model, config)
model.print_trainable_parameters()
```

`print_trainable_parameters()` 会告诉你实际可训练参数。

7B 模型、全线性层、r=16，大约是 4000 万参数，占 0.6%。

如果模块名不对，先打印：

```python
for name, module in model.named_modules():
    if isinstance(module, torch.nn.Linear):
        print(name)
```

不同模型命名不同：LLaMA 是 `q_proj`，GPT-2 是 `c_attn`，BERT 是 `query`。

如果显存不够，先减 r、减 target modules、减序列长度，再考虑 QLoRA。不要一上来就把所有层都加上。

## 03 | 训练参数怎么设

一个 7B 单卡 24GB 的起点：

| 参数 | 建议 | 说明 |
|---|---|---|
| 精度 | BF16 | Ampere 以上优先 |
| batch | 1–2 | 配合梯度累积 |
| 梯度累积 | 8–32 | 等效 batch 8–64 |
| 最大长度 | 1024–2048 | 按显存调整 |
| 学习率 | 1e-4–3e-4 | LoRA 常用区间 |
| epoch | 1–3 | 小数据 2–3 |
| 梯度检查点 | 开启 | 用计算换显存 |

这些参数不是最优，只是起点。真正的配置要靠验证集和任务指标决定。

一个简化的训练配置：

```python
args = TrainingArguments(
    output_dir="out",
    per_device_train_batch_size=1,
    gradient_accumulation_steps=16,
    learning_rate=2e-4,
    num_train_epochs=2,
    bf16=True,
    gradient_checkpointing=True,
)
```

QLoRA 的学习率可以再低一点，1e-4 左右。

训练轮数不要贪多。LoRA 参数少，但在小数据上仍然会过拟合。

## 04 | 保存、加载、合并

保存适配器：

```python
model.save_pretrained("adapter")
```

只保存 LoRA 权重和配置，通常几十 MB。

加载：

```python
from peft import PeftModel

model = PeftModel.from_pretrained(
    base, "adapter"
)
```

合并：

```python
merged = model.merge_and_unload()
merged.save_pretrained("merged")
```

合并前要做三件事：

1. 在验证集上对比合并前后输出；
2. 确认合并精度和推理精度一致；
3. 4-bit 基座先加载 16-bit 副本再合并。

合并不是必须的。如果服务多个任务，保留适配器更灵活；如果只服务一个任务，合并后部署更简单。

## 05 | 多适配器与部署

PEFT 支持在同一个基座上挂多个适配器：

```python
model.load_adapter("a", adapter_name="a")
model.load_adapter("b", adapter_name="b")
model.set_adapter("a")
```

也可以加权合并：

```python
model.add_weighted_adapter(
    adapters=["a", "b"],
    weights=[0.6, 0.4],
    adapter_name="merged",
)
```

但加权合并不是万能的。两个适配器可能修改同一组参数，方向相反时互相抵消。

合并后一定要重新评估。

多适配器服务的关键不是“能不能挂”，而是“怎么路由、怎么缓存、怎么隔离”。任务一多，适配器管理本身就会变成一个小型服务。

部署有三种形态：

| 形态 | 优点 | 缺点 |
|---|---|---|
| 合并部署 | 延迟最低 | 每任务一份权重 |
| 适配器热插拔 | 存储省、切换灵活 | 有加载开销 |
| 多 LoRA 批处理 | 吞吐高、适合多租户 | 需要专用引擎 |

![三种部署形态](images/fig08-deployment.png)

*图 2：合并、热插拔、多 LoRA 批处理，各有各的代价。*

一个经验：任务数少、QPS 高，选合并部署；任务数多、QPS 中等，选多 LoRA 批处理；任务数多、QPS 低，选热插拔。

部署形态不是越新越好。很多团队一开始就上多 LoRA 批处理，结果发现任务数只有三个，合并部署更简单、更稳。

## 06 | 数据与训练策略

PEFT 的效果上限，很大程度上由数据决定。

数据量经验：

| 目标 | 数据量 | 说明 |
|---|---|---|
| 风格/格式 | 500–5,000 | 少量高质量即可 |
| 领域术语 | 5,000–50,000 | 覆盖边界 |
| 复杂指令 | 10,000–100,000 | 要多样性 |
| 新知识 | 50,000 以上 | 可能需全量 |

数据量不是越多越好。1 万条高质量数据，往往比 10 万条噪声数据更有效。先保证格式、答案和覆盖，再考虑扩量。

数据质量重点：

- 去重：训练集内部、训练集与评测集；
- 过滤：截断、格式错、答案不完整；
- 一致：风格、格式、术语统一；
- 覆盖：长尾、否定、多轮、工具调用；
- 合规：隐私、版权、安全。

一个简单的检查方法：随机抽 100 条，打印完整 prompt 和 label。看三件事：chat template 对不对、用户输入有没有被 mask、答案有没有被截断。

指令微调只对 assistant 回复算 loss，用户输入要 mask 掉。

否则模型会学“复述问题”，而不是“回答问题”。

Packing 可以提高吞吐，但要用 attention mask 或位置 id 重置，避免跨样本注意力。

如果数据里有多轮对话，注意只保留当前轮之前的上下文，不要把未来轮次泄漏进 prompt。

纯领域数据容易遗忘通用能力。可以混入 5%–20% 的通用指令数据，比例在回归集上评估。

最后，训练策略：

- 先小数据、小秩跑通，再放大；
- 用验证集早停；
- 学习率预热 3%–5%；
- 固定种子，至少跑 2–3 个；
- 记录配置、数据版本、评测口径。

训练日志至少记录 loss、学习率、梯度范数、显存峰值和吞吐。只看 loss，很容易错过显存换页或吞吐掉速。

下一篇，讲 QLoRA：4-bit 基座怎么把 65B 塞进 48GB。

*下一篇：QLoRA 如何把 65B 塞进 48GB*

## 参考文献

1. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
2. Dettmers, T., et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS 2023. arXiv:2305.14314.
3. Hayou, S., et al. LoRA+: Efficient Low Rank Adaptation of Large Models. arXiv:2402.12354, 2024.
4. Sheng, Y., et al. S-LoRA: Serving Thousands of Concurrent LoRA Adapters. MLSys 2024. arXiv:2311.03285.
5. Chen, L., et al. Punica: Multi-Tenant LoRA Serving. MLSys 2024. arXiv:2310.18547.
