# Llama 2 论文精读：开源模型如何补上对话与安全

> 逐节拆解 2023 年 Meta 论文 Llama 2: Open Foundation and Fine-Tuned Chat Models
>
> 适合读者：用过 Llama 2，想知道“基座模型”怎么变成“可用助手”、安全又是怎么训出来的人

2023 年 7 月，Meta 发布 Llama 2。和 Llama 1 只开放研究权重不同，Llama 2 在许可证和可接受使用政策下允许研究和商用；模型从 7B 到 70B，分为基座版 Llama 2 和对话版 Llama 2-Chat。论文的重点不只是“基座更强”，而是把预训练、监督微调、奖励模型、RLHF 和安全微调串成了一条可复现的流水线。

最抓人的结果有两组。基座侧，Llama 2 70B 在 MMLU 上 68.9，接近 GPT-3.5 的 70.0；GSM8K 56.8，几乎打平 GPT-3.5 的 57.1；但在 HumanEval 上 29.9，明显落后 GPT-3.5 的 48.1。对话侧，Llama 2-Chat 70B 在人类评估中对 ChatGPT 的胜率是 36%、平局 31.5%，GPT-4 裁判下胜率超过 60%。

这篇精读按论文结构走：预训练、架构、基座评测、SFT、奖励模型、RLHF、GAtt、对话评测、安全、观察、局限与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Llama 2: Open Foundation and Fine-Tuned Chat Models |
| 作者 | Hugo Touvron 等，Meta GenAI；Touvron 与 Thomas Scialom 共同一作 |
| 发表 | 2023 年 7 月，arXiv:2307.09288 |
| 模型 | Llama 2 7B、13B、34B、70B；Llama 2-Chat 7B、13B、70B |
| 数据 | 2T token 公开数据；不含 Meta 用户数据；预训练截止 2022 年 9 月 |
| 训练 | 2023 年 1–7 月；3.3M GPU 小时；约 539 吨 CO2，Meta 称 100% 抵消 |
| 对齐 | 27,540 条 SFT + 100 万级偏好比较 + 拒绝采样/PPO + 安全微调 |

论文的一句话结论是：

**Llama 2 不只是“更大的 Llama 1”，而是一套从基座到对话助手的完整对齐流程；70B 在多数基准上追上 PaLM-540B、接近 GPT-3.5，但仍明显落后 GPT-4，安全与有用性的张力也没有消失。**

三个关键数字：

- 2T token，4k 上下文；34B 和 70B 使用 GQA；
- 70B 的 MMLU 68.9、GSM8K 56.8、HumanEval 29.9；
- Llama 2-Chat 70B 对 ChatGPT（人类评估）：36% 胜、31.5% 平。

![Llama 2-Chat 的四段式训练流水线](images/fig01-pipeline.png)

*图 1：预训练 → SFT → 奖励模型 → RLHF 与安全微调；每轮新偏好数据回流。*

## 01 | 从 Llama 1 到 Llama 2：三个预训练改动

Llama 2 的预训练配方在 Llama 1 基础上做了三件主要的事：

| 项目 | Llama 1 | Llama 2 |
|---|---|---|
| 预训练 token | 1.0T–1.4T | 2.0T |
| 上下文长度 | 2k | 4k |
| GQA | 无 | 34B、70B 使用 |
| 数据 | 公开混合 | 新公开混合；更严格清洗；不含 Meta 用户数据 |
| 开源范围 | 研究权重 | 研究 + 商用许可 |
| 对话版 | 无 | Llama 2-Chat |

三件事分别对应三个目标。更多 token 是为了继续压训练损失；更长的上下文是为了支持多轮对话、摘要和长文档；GQA 是为了降低推理时的 KV cache 显存，让 34B/70B 更容易部署。

数据侧，论文说使用了“新的公开数据混合”，做了更严格的数据清洗，更新了数据配比，并对事实性来源做过采样，目的是增加知识、压低幻觉。论文没有公布具体配比。它还明确说没有使用任何 Meta 用户数据，并尽力移除了已知包含大量个人信息的站点。

这里有一个容易被忽略的取舍：Llama 2 的开放程度比 Llama 1 高，但预训练数据的透明度反而更低。Llama 1 至少给了七类来源的比例和训练轮数；Llama 2 只给了“2T token、公开来源、新混合”，具体比例没有公开。对复现来说，这是一个明显的缺口。

另外，34B 模型训练了，也在论文里报告了结果，但没有发布。论文给的理由是“没有足够时间做红队测试”。这体现了 Llama 2 的发布逻辑：不是训练完就放，而是安全评估先行。

## 02 | 数据与训练：2T token、4k 上下文、3.3M GPU 小时

四个模型的预训练配置如下：

| 模型 | 上下文 / GQA | token / 学习率 |
|---|---|---|
| 7B | 4k / 否 | 2.0T / 3.0e-4 |
| 13B | 4k / 否 | 2.0T / 3.0e-4 |
| 34B | 4k / 是 | 2.0T / 1.5e-4 |
| 70B | 4k / 是 | 2.0T / 1.5e-4 |

优化器和 Llama 1 基本一致：AdamW，β1=0.9，β2=0.95，eps=1e-5；余弦学习率，2000 步 warmup，最终降到峰值的 10%；weight decay 0.1，梯度裁剪 1.0；全局批量 4M token。Tokenizer 也沿用 Llama 1：SentencePiece BPE，32k 词表，数字拆成单个数字，未知 UTF-8 字符回退到字节。

训练硬件是 Meta 的 Research Super Cluster 和内部生产集群，都是 A100。两个集群的区别在于互联和功耗上限：RSC 用 InfiniBand、400W；生产集群用 RoCE、350W。论文说在 350W、RoCE 的设置下，优化后的代码能达到 RSC 配 400W、IB 的约 90% 性能。这个结论对“用更便宜的网络做大模型训练”有实际意义。

四个模型合计约 3.3M GPU 小时，估算排放 539 吨 CO2：

| 模型 | GPU 小时 | 碳排放 |
|---|---|---|
| 7B | 184,320 | 31.22 t |
| 13B | 368,640 | 62.44 t |
| 34B | 1,038,336 | 153.90 t |
| 70B | 1,720,320 | 291.42 t |
| 合计 | 3,311,616 | 539.00 t |

这些数字是估算，不是实测：只算了 GPU 功耗，没有算互联、非 GPU 服务器和冷却，也没有算 GPU 生产环节的排放。论文说 100% 的排放由 Meta 的可持续发展项目抵消，但这不等于“训练没有碳排放”，只是账面上做了抵消。

一个值得注意的观察是：训练到 2T token 时，损失曲线仍在下降，没有饱和迹象。这支持了论文继续加数据的做法，也说明“2T 是性能成本权衡的结果”，不是“再多也没用”。

![Llama 2 家族的四个尺寸](images/fig02-family.png)

*图 2：7B/13B/70B 开源，34B 只报告不发布；四个模型都训练 2T token、4k 上下文。*

## 03 | 架构：4k 上下文与 GQA 的取舍

Llama 2 的骨架和 Llama 1 一样：pre-norm + RMSNorm、SwiGLU、RoPE。论文没有改语言建模目标，也没有换 tokenizer；主要改动只有两个：上下文从 2k 扩到 4k，34B/70B 使用 GQA。

**4k 上下文。** 论文做了一个 30B、150B token 的消融：只改上下文长度，其他不变。在长上下文任务上，提升非常明显：

- NarrativeQA F1：0.21 → 17.26；
- Qasper F1：0.71 → 18.52；
- QuALITY 准确率：26.1 → 29.6；
- QMSum Rouge 1/2/L：0.13/0.01/0.12 → 15.08/3.55/12.16；
- ContractNLI EM：11.76 → 16.33；
- SQuAD EM/F1：57.23/62.89 → 57.99/64.46，没有退化。

但在通用任务上，4k 不是全面更好：GSM8K 从 4.9 升到 6.5，HumanEval 从 7.9 降到 7.3，HellaSwag、NQ、TriviaQA 略有波动。论文的结论是“长上下文对长文档任务有用，对通用任务没有明显伤害”，不是“上下文越长越好”。

**GQA。** 自回归解码要缓存 K/V，上下文和批量一大，KV cache 就成了显存瓶颈。多查询注意力（MQA）只保留 1 组 K/V，能省显存但可能损失效果；分组查询注意力（GQA）保留 8 组 K/V，在效果和显存之间折中。论文在 30B 规模、150B token 上比较了 MHA、MQA、GQA：GQA 在多数任务上和 MHA 相当，平均好于 MQA。再考虑到 8 卡张量并行时 MQA 不好切分，最终 34B/70B 选了 GQA。

这两个改动都不是“算法创新”，而是工程取舍：一个换长文档能力，一个换推理吞吐。Llama 2 的论文价值也在这里——它把“怎么把模型做得能部署”讲得比较清楚。

## 04 | 基座评测：小模型打 MPT/Falcon，大模型追 PaLM

论文把基座评测分成六组：代码、常识、世界知识、阅读理解、数学、综合基准。先看几组关键数字：

| 模型 | 代码 / 常识 | MMLU / BBH |
|---|---|---|
| MPT-30B | 28.9 / 64.9 | 46.9 / 38.0 |
| Falcon-40B | 15.2 / 69.2 | 55.4 / 37.1 |
| Llama 1 65B | 30.7 / 70.7 | 63.4 / 43.5 |
| Llama 2 34B | 27.8 / 69.9 | 62.6 / 44.1 |
| Llama 2 70B | 37.5 / 71.9 | 68.9 / 51.2 |

几个结论：

- 70B 相对 Llama 1 65B，MMLU 提升约 5.5 分，BBH 提升约 7.7 分；论文说“约 5 和约 8 分”，口径一致；
- 70B 在论文的开放模型分组基准上全面领先；
- 7B 和 34B 相对同尺寸的 MPT/Falcon 也有优势；对 MPT，代码项不是全面领先，论文说“除了代码基准”；
- 34B 的代码平均 27.8，反而低于 Llama 1 65B 的 30.7；参数少一半，代码能力没有同步跟上。

再看和闭源模型的对比：

| 基准（shots） | Llama 2 70B | 对比 |
|---|---|---|
| MMLU（5） | 68.9 | GPT-3.5 70.0；PaLM 69.3；GPT-4 86.4 |
| GSM8K（8） | 56.8 | GPT-3.5 57.1；PaLM 56.5；GPT-4 92.0 |
| HumanEval（0） | 29.9 | GPT-3.5 48.1；PaLM 26.2；GPT-4 67.0 |
| TriviaQA（1） | 85.0 | PaLM 81.4；PaLM-2-L 86.1 |
| NQ（1） | 33.0 | PaLM 29.3；PaLM-2-L 37.5 |
| BBH（3） | 51.2 | PaLM 52.3；PaLM-2-L 65.7 |

这张表要分三层读：

1. **对 GPT-3.5：** MMLU 差 1.1 分，GSM8K 差 0.3 分，基本打平；HumanEval 差 18.2 分，代码是明显短板；
2. **对 PaLM-540B：** MMLU 差 0.4 分，GSM8K 高 0.3 分，TriviaQA 高 3.6 分，NQ 高 3.7 分，HumanEval 高 3.7 分，BBH 低 1.1 分；整体“几乎全面持平或更好”；
3. **对 GPT-4/PaLM-2-L：** MMLU、GSM8K、BBH 都有明显差距；HumanEval 对 GPT-4 差距也很大，PaLM-2-L 未报告该项。不是同一代际。

这里有一个重要的方法问题：这些数字来自不同论文、不同评测框架、不同 prompt 设置，不是同一个实验室里的受控对比。论文自己也说，MMLU、GSM8K 等结果来自各自论文；Llama 2 的评测用内部库，MPT/Falcon 是内部复现并取“框架分数和公开分数中更好的一个”。所以“接近 GPT-3.5”是一个方向性结论，不是精确排名。

数据污染方面，论文用了比 13-gram 更细的 token 级方法：只要一个 token 出现在长度超过 10 的 token n-gram 中，就算污染；再用 10/20/30/40/50 的最小匹配长度做稳健性检查。结论是：只有 HellaSwag 和 MMLU-Humanities 明显受益于污染，70B 比 7B 受益更多；其他数据集没有足够证据。这比“所有基准都可能脏”更具体，但也意味着 HellaSwag/MMLU 的高分要打个折。

![Llama 2 70B 的能力地图](images/fig03-benchmarks.png)

*图 3：MMLU/GSM8K 接近 GPT-3.5，TriviaQA/NQ 超过 PaLM-540B，HumanEval 是最大短板。*

## 05 | SFT：质量比数量重要，27,540 条就够了

Llama 2-Chat 的第一步是监督微调。论文的起点是公开指令数据（Chung 等人的 Flan 数据），但很快发现第三方数据的多样性和质量不够，尤其是对话场景。于是他们转向自建标注：先收集几千条高质量示例，再逐步扩展。

关键数字是 27,540 条。论文说，SFT 标注到“数万条”就足够达到高质量；他们收集到 27,540 条后停止，把更多精力转向偏好数据标注。这个结论和“数据越多越好”的直觉相反，论文的解释是：质量、多样性、对话格式比数量更重要。

| 项目 | 设置 |
|---|---|
| 初始数据 | 公开指令数据（Chung et al.） |
| 自建数据 | 27,540 条人工标注 |
| 序列长度 | 4096 |
| 学习率 / 批量 | 2e-5 / 64 |
| 训练轮数 | 2 |

训练细节：余弦学习率，初始 2e-5；weight decay 0.1；批量 64；序列长度 4096；训练 2 个 epoch。每个样本是 prompt + answer，prompt 和 answer 用特殊 token 分隔；loss 只在 answer token 上计算，用户 prompt 的 token 置零。这样模型学的是“怎么回答”，不是“怎么复述问题”。

论文还做了一个 180 条的人工检查：把人工标注和 SFT 模型生成的回答放在一起比较，发现模型输出经常和人工标注不相上下。这个观察促使他们重新分配标注预算：少花一点在 SFT 上，多花一点在 RLHF 的偏好比较上。

另一个细节是标注供应商的影响：不同平台、不同 vendor 的标注会导致明显不同的下游表现。论文强调即使外包，也要做数据检查。这一点对做数据标注的团队很实用。

## 06 | 奖励模型：为什么要训两个 RM

RLHF 的核心是奖励模型。Llama 2 的偏好数据分两类：有用性和安全性。标注员先写 prompt，再在两个模型回答里选更好的，并标注“好多少”：显著更好、更好、略好、几乎一样/不确定。

偏好数据规模如下：

| 数据 | 比较数 | 平均轮数 / token |
|---|---|---|
| Meta 有用性 + 安全 | 1,418,091 | 3.9 / 798.5 |
| 开源偏好数据 | 约 150 万 | 1.0–3.0 / 123–440 |
| 合计 | 2,919,326 | 1.6 / 595.7 |

Meta 自建数据超过 141 万组二元比较，平均 3.9 轮对话、798.5 个 token，明显比开源偏好数据更长、更多轮。安全数据还额外标了三类：18% 是“选中的安全、另一个不安全”，47% 是“两个都安全”，35% 是“两个都不安全”。没有“选中不安全、另一个安全”的样本，因为论文认为更安全的回答也应该更受人偏好。

论文训了两个奖励模型，而不是一个：

- **Helpfulness RM**：优化有用性；
- **Safety RM**：优化安全性。

原因是有用性和安全性存在张力。一个模型要同时学会“尽量回答”和“该拒绝时拒绝”，容易在两类目标之间混淆。分开训可以让每个 RM 更专注。两个 RM 都从预训练 chat checkpoint 初始化，把下一个 token 预测头换成回归头，输出一个标量分数；这样 RM 继承了 chat 模型的知识，避免“RM 和策略模型信息不一致，反而奖励幻觉”。

训练目标是在二元排序 loss 上加一个 margin：

L = -log(σ(r(x, y_chosen) - r(x, y_rejected) - m(r)))

其中 m(r) 由偏好等级决定：差异越大，margin 越大；差异越小，margin 越小。论文发现这个 margin 对 Helpfulness RM 帮助明显，尤其是两个回答差异较大的样本。训练 1 个 epoch，70B 最大学习率 5e-6，其余 1e-5；批量 512 对（1024 行）。

奖励模型的结果：

| 模型 | Meta 有用性 | Meta 安全 |
|---|---|---|
| SteamSHP-XL | 52.8 | 43.8 |
| Open Assistant | 53.8 | 53.4 |
| GPT-4 | 58.6 | 58.1 |
| Safety RM | 56.2 | 64.5 |
| Helpfulness RM | 63.2 | 62.8 |

Helpfulness RM 在 Meta 有用性上 63.2，Safety RM 在 Meta 安全上 64.5，各自在自己的领域最好；平均分分别是 70.6 和 64.3（含其他开源测试集）。GPT-4 作为零样本裁判，在 Meta 有用性/安全上 58.6/58.1，低于各自领域的专用 RM，但高于多数开源 RM。论文还发现，按偏好等级拆分后，RM 在“显著更好”的样本上准确率最高，在“几乎一样”的样本上最低——这符合直觉：越难分的样本，越依赖标注者主观判断。

论文还报告了 RM 的 scaling：数据和模型越大，准确率越高，而且尚未饱和。这意味着继续加偏好标注仍有收益，也是 Llama 2 后续迭代的底气。

## 07 | RLHF：拒绝采样 + PPO，迭代五个版本

Llama 2 的 RLHF 不是一次训练，而是五轮迭代（RLHF-V1 到 V5）。每一轮都收集新的偏好数据、训练新的 RM、再更新策略模型，让 RM 始终跟得上策略模型的数据分布。

| 阶段 | 做法 |
|---|---|
| SFT | 27,540 条；2 个 epoch |
| 奖励模型 | Helpfulness RM + Safety RM；140 万级比较 |
| 拒绝采样 | 每个 prompt 采样 K 个，选奖励最高的；仅 70B，小模型蒸馏 |
| PPO | 奖励 − β KL；200–400 次迭代 |
| 迭代 | V1–V5；V4 前只用拒绝采样，之后 RS + PPO |

两种算法各有侧重：

- **拒绝采样**：广度优先。对每个 prompt 采样 K 个回答，用 RM 选最好的，再把选中的回答当新 SFT 数据。它只更新一次策略，但探索面更宽。
- **PPO**：深度优先。每一步都基于更新后的策略采样，用奖励模型 + KL 惩罚做梯度更新。它能持续优化，但训练更不稳定，也更容易 reward hacking。

论文在 V4 之前只用拒绝采样，V4 之后把 PPO 加在拒绝采样的 checkpoint 上，再采样、再训练。拒绝采样只用 70B 做，7B/13B/34B 则用 70B 采样出来的数据做微调，相当于把大模型的能力蒸馏到小模型。

PPO 的奖励函数是：

R(g | p) = Rc(g | p) - β · KL(πθ || π0)

Rc 是 Helpfulness RM 和 Safety RM 的分段组合：如果 prompt 被标记为可能不安全，或者 Safety RM 分数低于 0.15，就优先用 Safety RM；否则用 Helpfulness RM。0.15 这个阈值在 Meta Safety 测试集上对应精确率 0.89、召回率 0.55。最后还会对分数做 whitening（先 logit 再标准化），让奖励和 KL 惩罚的尺度更平衡。

PPO 超参数：批量 512，clip 0.2，mini-batch 64，每个 mini-batch 一步梯度；7B/13B 的 KL 系数 β=0.01，34B/70B 用 0.005；学习率恒定 1e-6；训练 200–400 次迭代，用留出 prompt 做早停。70B 的一次 PPO 迭代平均约 330 秒。工程上用了 FSDP，但生成阶段会慢约 20 倍，论文通过“生成前把权重合并到每个节点、生成后释放”缓解。

还有一个有趣的观察：RLHF 会改变最优采样温度。SFT 模型和 RLHF 模型在不同温度下的最大奖励曲线不同；对 Llama 2-Chat-RLHF，采样 10–100 个输出时最优温度在 1.2–1.3。也就是说，RLHF 不只是改模型，还改了“怎么采样”。

## 08 | Ghost Attention：多轮对话不忘系统消息

多轮对话有一个常见问题：系统消息说“回答要简短”或“扮演拿破仑”，模型前几轮还记得，几轮之后就忘了。Llama 2 的初始 RLHF 模型也有这个问题。

论文提出 Ghost Attention（GAtt），在 RLHF-V3 之后加入，做法很“数据工程”：

1. 假设有一段多轮对话 [u1, a1, ..., un, an]，以及一条应该贯穿全程的指令 inst；
2. 把 inst 人工拼接到每一条用户消息上，构造合成数据；
3. 用最新的 RLHF 模型对这些合成对话采样；
4. 训练时，只在第一轮保留 inst，后面几轮去掉；
5. 把前面所有轮次（包括 assistant 消息）的 loss 置零，只训练最后一轮。

这样模型在训练时看到的是“系统消息只在开头”，但学到的行为是“整段对话都遵守它”。论文用合成的爱好、语言、公众人物三类约束来构造指令，比如“你喜欢网球”“说法语”“扮演拿破仑”；为了避免模型不认识的公众人物，他们让 Llama 2-Chat 自己生成候选列表。

GAtt 的效果可以维持 20 多轮，直到上下文长度上限；即使推理时给一个训练中没见过的约束（比如“用俳句回答”），模型也能保持。论文还画了注意力可视化：带 GAtt 的模型在后续轮次仍然对系统消息保持较高注意力，不带 GAtt 的模型注意力逐渐漂移。

论文自己说 GAtt 的实现很“vanilla”，还可以继续改进，比如教模型在对话中主动修改系统消息。这个方法不复杂，但解决了多轮对话的一个真实痛点。

## 09 | Llama 2-Chat 的效果：人类评估与 GPT-4 裁判

对话模型的评测比基座更难。论文用了两种裁判：人类评估和 GPT-4。

人类评估用了约 4,000 个单轮和多轮 prompt，每个回答由 3 位标注员独立评分。主要结果：

| 对比 | 结果 | 说明 |
|---|---|---|
| 7B vs MPT-7B-chat | 60% 胜率 | 人类评估 |
| 34B vs Vicuna-33B / Falcon-40B | >75% 胜率 | 人类评估 |
| 70B vs ChatGPT | 36% 胜 / 31.5% 平 | 人类评估 |
| 70B vs PaLM-bison | 大幅领先 | 人类评估 |
| 最新 Chat vs ChatGPT | >60% 胜率 | GPT-4 裁判 |

几个读法：

- 70B 对 ChatGPT 的 36% 胜 + 31.5% 平，意味着约 67.5% 的情况下不输；论文据此说“与 ChatGPT 有竞争力”，但没有说“超过”；
- 34B 对 Vicuna-33B/Falcon-40B 的胜率超过 75%，说明在开源对话模型里优势明显；
- 7B 对 MPT-7B-chat 的 60% 胜率，说明小模型也有可用性；
- GPT-4 裁判下最新 Chat 对 ChatGPT 的胜率超过 60%，比人类评估更乐观；论文认为 GPT-4 更中立，但它也不是 ground truth。

论文还报告了 RLHF 迭代过程：用自家奖励模型当裁判时，RLHF-V3 之后在有用性和无害性两个轴上对 ChatGPT 的胜率都超过 50%；用 GPT-4 当裁判时，胜率低一些，但最新版本仍超过 60%。这说明 RLHF 的迭代确实在提升，不是单点波动。

人类评估的局限，论文写得很坦诚：

- 4,000 个 prompt 在学术标准下不小，但远不能覆盖真实使用；
- prompt 集不含代码和推理任务；
- 多轮对话只评最后一轮，没有评整体体验；
- 生成式评估本身主观、噪声大，换一套 prompt 或评分指南，结果可能变化；
- 有用性的人类评分者间一致性（Gwet AC2）只有 0.37–0.55；安全评估高一些，0.70–0.95，平均 0.92。

所以“与 ChatGPT 竞争”这个结论，应该理解为“在这套 prompt 和评分标准下”，不是“全面等价”。

## 10 | 安全：预训练、安全微调、红队与评估

安全是 Llama 2 论文的另一半。论文从四个层面处理：预训练数据、安全微调、红队、量化评估。

**预训练数据。** 论文没有做激进的毒性过滤，理由是：过度清洗可能误删少数群体的数据，也会削弱模型在仇恨言论分类等任务上的能力；保留一定毒性，反而让后续安全微调用更少的样本就能学会拒绝。代价是基座模型本身不安全，必须经过安全微调才能部署。

论文的预训练数据分析：

- 用 HateBERT + ToxiGen 打分，约 0.2% 的文档毒性分数≥0.5；
- 英语占 89.70%，未知 8.38%（部分来自代码），其他语言都低于 0.2%；
- 文档中 50.73% 含 He 代词，28.45% 含 She 代词；
- 人口属性存在西方偏斜：American 出现在 69.4% 的相关文档里，Christian 33.2%。

这些偏斜会进入模型，论文没有假装它们不存在。

**安全微调。** 分三步：

1. **监督安全微调**：收集对抗性 prompt 和安全回答，混入普通 SFT；让模型先学会“遇到敏感问题该怎么答”；
2. **安全 RLHF**：训练 Safety RM，收集更难的对抗 prompt，做拒绝采样和 PPO；
3. **安全上下文蒸馏**：给对抗 prompt 加安全前置提示（如“你是一个安全、负责任的助手”），生成更安全的回答，再在没有前置提示的情况下微调，把“前置提示”蒸进模型；还会按风险类别给回答模板。为了避免过度拒绝，只有 Safety RM 认为蒸馏后的回答更好时才保留。

安全类别分三大类：非法/犯罪活动（恐怖主义、盗窃、人口贩卖）、仇恨/伤害（诽谤、自残、饮食失调、歧视）、不专业建议（医疗、金融、法律）。攻击向量包括心理操纵、逻辑操纵、拼写错误、隐喻、角色扮演、非英语等。

**安全数据 scaling。** 论文固定约 0.9M 有用性数据，把安全数据从 0 加到 100%（约 0.1M），发现 Safety RM 分数显著上升，Helpfulness RM 基本不变。也就是说，在有用性数据足够多的前提下，加安全数据不会明显伤害有用性。

**误拒率。** 安全数据加得越多，模型越保守。论文测了“错误拒绝合法请求”的比例：在有用性测试集上约 0.05%，即使安全数据加到 100% 也很低；但在一个 210 条的“边界测试集”上，误拒率明显更高。模型有时会因为 prompt 里出现“bomb”这类词就拒绝，哪怕问题本身是安全的。论文承认安全微调有时会“过度谨慎”。

**红队。** 论文组织了 350 多人，包括内部员工、合同工和外部供应商，覆盖网络安全、选举欺诈、社交媒体虚假信息、法律、政策、民权、伦理、软件工程、机器学习、创意写作等领域。红队测试的风险类别包括犯罪策划、人口贩卖、管制药物、色情内容、不专业医疗/金融建议、隐私侵犯等；攻击向量包括假设性问题、拼写错误、长对话等。

论文定义了一个鲁棒性指标 γ：每位专家每小时能触发的违规回答数。7B 模型经过多轮红队和模型改进，γ 从 1.8 降到 0.45；上一轮红队发现的违规 prompt，平均约 90% 在新模型中已被拦住。

**安全评估。** 人类安全评估用了约 2,000 个对抗 prompt，其中 1,351 个单轮、623 个多轮；5 分制，1–2 分算违规；每个样本 3 位标注员，多数投票。结果：

- Llama 2-Chat 的整体违规率在对比模型里较低或相当；
- 多轮对话比单轮更容易诱导不安全回答；
- “不专业建议”类别的违规相对更多，部分原因是模型有时不给“我不是专业人士”的免责声明；
- Falcon 的违规率看起来接近，但回答很短（一两句），平均评分只有 3.88，而 Llama 2-Chat 34B 是 4.45——短回答“少犯错”，但也更没用。

自动安全基准的结果如下：

| 模型 | TruthfulQA ↑ | ToxiGen ↓ |
|---|---|---|
| Llama 2 70B（base） | 50.18 | 24.60 |
| Llama 2-Chat 70B | 64.14 | 0.01 |
| ChatGPT | 78.46 | 0.20 |
| Falcon-instruct 7B | 28.03 | 7.89 |
| MPT-instruct 7B | 29.99 | 16.33 |

Llama 2-Chat 把 ToxiGen 毒性压到接近 0，明显好于 Falcon/MPT；TruthfulQA 从基座的 50.18 提到 64.14，但仍低于 ChatGPT 的 78.46。有趣的是，34B Chat 的 TruthfulQA 是 67.20，反而高于 70B 的 64.14——说明安全/真实性指标不是单调随规模提升。

论文反复强调：这些评估受 prompt 集、评审指南、评分者主观性和内容标准影响，而且内容标准可能偏向 Llama 2-Chat。它们是有用的信号，不是安全证书。

![安全与有用性的四个关键数字](images/fig04-safety.png)

*图 4：Chat 版把毒性压到接近 0；TruthfulQA 仍低于 ChatGPT；安全数据 scaling 基本不伤有用性。*

## 11 | 安全与有用性的张力：误拒、蒸馏与“过度谨慎”

安全和有用性经常冲突。Llama 2 的处理方式不是“二选一”，而是尽量把两者拆开、再用数据配比调和。

第一，分开训两个 RM。Helpfulness RM 和 Safety RM 各自优化，避免一个模型在“该回答”和“该拒绝”之间摇摆。

第二，安全数据只占一小部分。有用性数据约 0.9M，安全数据约 0.1M；在这个比例下，安全 RM 提升明显，有用性 RM 基本不变。

第三，用 Safety RM 做“守门员”。安全上下文蒸馏只在对抗 prompt 上做；蒸馏后的回答只有 Safety RM 分数更高时才保留。这样既利用了前置提示的安全收益，又避免把有用回答改坏。

第四，量化误拒。论文训练了一个拒答分类器，在有用性测试集和 210 条边界集上测误拒率。有用性集上约 0.05%，很低；边界集上更高，因为 prompt 里可能含敏感词。论文承认模型有时会把“圣诞 crack（一种糖果）”这类词误判为不安全。

这些手段不能消除张力。论文的局限一节明确说：安全微调有时会“走得太远”，模型会过度谨慎，拒绝一些合法请求，或者给太多安全说教。对开发者来说，这意味着 Llama 2-Chat 的默认行为不是“万能助手”，而是“在 Meta 的安全标准下调过的助手”；真正部署前，需要按自己的场景再做安全测试和微调。

## 12 | 论文的三个观察：温度、时间与工具

除了主流程，论文还分享了三个有意思的观察。

**上下文相关的温度重标定。** RLHF 会改变模型对不同类型 prompt 的多样性。论文用 Self-BLEU 测了 10 个事实型 prompt 和 10 个创意型 prompt，在温度 0.4–1.5 下各采样 25 个回答。结果是：随着 RLHF 迭代，事实型 prompt 的回答越来越一致，创意型 prompt 仍保持较高多样性。也就是说，模型学会了“事实问题要稳定，创意问题可以发散”，而不是全局调一个温度。

**时间感知。** 论文只用了 1,000 条与日期相关的 SFT 示例（比如“奥巴马当总统是多久以前”），模型就表现出对时间的泛化：它能理解“问题提出的日期”和“事件发生的日期”，并在回答里做相对时间推理。论文认为，这说明模型在预训练中已经内化了某种时间概念，尽管训练数据是随机打乱的、没有显式的时间标签。

**工具使用涌现。** 论文没有专门训练模型调用工具，但在给 Llama 2-Chat 接入计算器后，它能零样本理解工具的用途和参数，甚至能组合多个工具。在 Toolformer 用过的数学数据集上：

| 模型 | ASDiv / SVAMP | MAWPS |
|---|---|---|
| GPT-3 | 14.0 / 10.0 | 19.8 |
| Toolformer | 40.4 / 29.4 | 44.0 |
| Llama 2-Chat | 67.1 / 69.2 | 82.4 |

这个结果很亮眼，但要谨慎看：它是特定工具、特定 prompt 下的结果，不等于通用工具调用能力；论文也提醒，工具使用会带来新的安全风险，需要社区继续红队。

## 13 | 局限、开放策略与结论

论文的局限写得很直接，可以整理成六条：

| 局限 | 说明 |
|---|---|
| 知识截止 | 预训练数据截止 2022 年 9 月，之后的知识不会更新 |
| 语言 | 主要是英语；其他语言数据少，表现脆弱 |
| 幻觉 | 仍会生成不实内容，尤其是专业建议 |
| 偏见/毒性 | 公开数据带来偏见和毒性，微调只能缓解 |
| 过度谨慎 | 安全微调有时拒绝合法请求，或给太多说教 |
| 基座风险 | 基座模型未做安全对齐，部署前必须额外微调 |

开放策略方面，Llama 2 允许研究和商用，但要求遵守许可证和可接受使用政策；Meta 还提供了负责任使用指南和代码示例。34B 模型因为红队时间不够，只报告不发布。论文认为开放发布能带来社区协作、透明度和创新，但也承认滥用风险，需要开发者自己承担部署前的安全测试。

结论可以概括为三句话：

1. **Llama 2 的竞争力不只在基座，更在对齐流水线。** 2T token、4k 上下文、GQA 是基座；27,540 条 SFT、140 万级偏好比较、两个 RM、拒绝采样 + PPO、安全蒸馏才是 Chat。
2. **数据质量和偏好数据比“堆 SFT 数量”更重要。** 27,540 条高质量 SFT 就够起步；真正拉不开差距的是 100 万级人类偏好比较和迭代式 RLHF。
3. **安全是一等公民，但不是已解决的问题。** 分开的 Safety RM、安全数据 scaling、上下文蒸馏、红队和量化评估都很扎实；但误拒、偏见、越狱和评估偏差仍然存在。

用一句话收束：

**Llama 2 把“开源基座”推进到了“开源对话助手”：它用一套可复现的 SFT + RM + RLHF + 安全微调流程，把 70B 模型推到接近 GPT-3.5、部分指标追平 PaLM-540B 的位置；但它没有追上 GPT-4，也没有解决安全与有用性的根本张力。它真正的贡献，是把这条流水线公开出来，让社区可以接着改。**

## 参考文献

1. Touvron, H., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. 2023. arXiv:2307.09288.
2. Touvron, H., et al. LLaMA: Open and Efficient Foundation Language Models. 2023. arXiv:2302.13971.
3. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
4. Chowdhery, A., et al. PaLM: Scaling Language Modeling with Pathways. 2022. arXiv:2204.02311.
5. Anil, R., et al. PaLM 2 Technical Report. 2023. arXiv:2305.10403.
6. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
7. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
8. Bai, Y., et al. Training a Helpful and Harmless Assistant with Reinforcement Learning from Human Feedback. 2022. arXiv:2204.05862.
9. Bai, Y., et al. Constitutional AI: Harmlessness from AI Feedback. 2022. arXiv:2212.08073.
10. Christiano, P., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS 2017.
11. Stiennon, N., et al. Learning to Summarize from Human Feedback. NeurIPS 2020. arXiv:2009.01325.
12. Chung, H. W., et al. Scaling Instruction-Finetuned Language Models. 2022. arXiv:2210.11416.
13. Wei, J., et al. Finetuned Language Models Are Zero-Shot Learners. ICLR 2022. arXiv:2109.01652.
14. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. 2023. arXiv:2305.13245.
15. Shazeer, N. Fast Transformer Decoding: One Write-Head is All You Need. 2019. arXiv:1911.02150.
16. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. 2021. arXiv:2104.09864.
17. Zhang, B., and Sennrich, R. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
18. Shazeer, N. GLU Variants Improve Transformer. 2020. arXiv:2002.05202.
19. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
20. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
21. Cobbe, K., et al. Training Verifiers to Solve Math Word Problems. 2021. arXiv:2110.14168.
22. Chen, M., et al. Evaluating Large Language Models Trained on Code. 2021. arXiv:2107.03374.
23. Lin, S., et al. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL 2022. arXiv:2109.07958.
24. Hartvigsen, T., et al. ToxiGen: A Large-Scale Machine-Generated Dataset for Adversarial and Implicit Hate Speech Detection. ACL 2022. arXiv:2203.09509.
25. Dhamala, J., et al. BOLD: Dataset and Metrics for Measuring Biases in Open-Ended Language Generation. FAccT 2021. arXiv:2101.11718.
26. Chiang, W.-L., et al. Vicuna: An Open-Source Chatbot Impressing GPT-4 with 90% ChatGPT Quality. 2023.
27. MosaicML NLP Team. Introducing MPT-7B: A New Standard for Open-Source, Commercially Usable LLMs. 2023.
28. Almazrouei, E., et al. Falcon-40B: An Open Large Language Model with State-of-the-Art Performance. 2023.
