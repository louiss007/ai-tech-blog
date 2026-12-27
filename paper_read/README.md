# 论文精读

单篇论文的精读与公众号改写。每篇一个目录，正文、配图、构建脚本放在一起。

| 论文 | 目录 | 主题 |
|---|---|---|
| LoRA: Low-Rank Adaptation of Large Language Models | [`lora-paper/`](lora-paper/) | 低秩适配的假设、证据与边界 |
| Prefix-Tuning: Optimizing Continuous Prompts for Generation | [`prefix-tuning-paper/`](prefix-tuning-paper/) | 连续前缀的表达力、证据与边界 |
| GPT Understands, Too (P-Tuning) | [`p-tuning-paper/`](p-tuning-paper/) | 离散 + 连续 prompt、稳定性与 NLU 边界 |
| P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks | [`p-tuning-v2-paper/`](p-tuning-v2-paper/) | deep prompt、0.1%–3%、跨规模与序列标注 |
| The Power of Scale for Parameter-Efficient Prompt Tuning | [`prompt-tuning-paper/`](prompt-tuning-paper/) | 软提示、规模与 0.00368% 的边界 |
| Parameter-Efficient Transfer Learning for NLP | [`adapter-paper/`](adapter-paper/) | 冻结基座 + 每层小模块的起点 |
| Attention Is All You Need | [`transformer-paper/`](transformer-paper/) | 只用注意力重写序列建模 |
| Self-Attention with Relative Position Representations | [`self-attn-relative-position-paper/`](self-attn-relative-position-paper/) | 把相对位置加进注意力的 Key / Value |
| Improving Language Understanding by Generative Pre-Training (GPT-1) | [`gpt-paper/`](gpt-paper/) | 预训练 + 微调的起点 |
| BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding | [`bert-paper/`](bert-paper/) | 掩码语言模型与深度双向预训练 |
| The Natural Language Decathlon: Multitask Learning as Question Answering | [`decanlp-paper/`](decanlp-paper/) | 十任务问答统一、多指针生成器与反课程学习 |
| Universal Language Model Fine-tuning for Text Classification (ULMFiT) | [`ulmfit-paper/`](ulmfit-paper/) | 三段式、判别式微调、STLR 与 100 标签的边界 |
| Regularizing and Optimizing LSTM Language Models (AWD-LSTM) | [`awd-lstm-paper/`](awd-lstm-paper/) | weight drop、NT-ASGD、750 epoch 与 57.3/65.8 的口径 |
| Deep contextualized word representations (ELMo) | [`elmo-paper/`](elmo-paper/) | 上下文词向量与全层融合 |
| Learned in Translation: Contextualized Word Vectors (CoVe) | [`cove-paper/`](cove-paper/) | 翻译编码器迁移、token 级上下文向量与 SOTA 的边界 |
| Language Models are Unsupervised Multitask Learners (GPT-2) | [`gpt2-paper/`](gpt2-paper/) | 零样本多任务与 scaling |
| Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context | [`transformer-xl-paper/`](transformer-xl-paper/) | 段级递归、相对位置与 1,874× 评估加速 |
| RoFormer: Enhanced Transformer with Rotary Position Embedding | [`roformer-paper/`](roformer-paper/) | 旋转位置编码、内积只依赖相对位置与线性注意力兼容 |
| Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism | [`megatron-paper/`](megatron-paper/) | 层内模型并行、f/g 算子与 8.3B 的 76% 扩展效率 |
| Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model | [`mt-nlg-paper/`](mt-nlg-paper/) | DeepSpeed + Megatron 的 3D 并行、530B 工程账与收益不均的 few-shot |
| Mixed Precision Training | [`mixed-precision-paper/`](mixed-precision-paper/) | FP16 训练、三个数值补丁与 2–8× 的边界 |
| ZeRO: Memory Optimizations Toward Training Trillion Parameter Models | [`zero-paper/`](zero-paper/) | 16 字节/参数、三级切分与 100B 的 15 PFLOPS |
| ZeRO-Offload: Democratizing Billion-Scale Model Training | [`zero-offload-paper/`](zero-offload-paper/) | 16M→2M、4M 通信、单卡 13B 与 DPU |
| ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning | [`zero-infinity-paper/`](zero-infinity-paper/) | 20 字节/参数、1T 单节点、32T/512 卡与三级内存 |
| ZeRO++: Extremely Efficient Collective Communication for Large Model Training | [`zeropp-paper/`](zeropp-paper/) | 3M→0.75M、三次通信的量化与分层 |
| Language Models are Few-Shot Learners (GPT-3) | [`gpt3-paper/`](gpt3-paper/) | 上下文学习与 175B 的边界 |
| Scaling Language Models: Methods, Analysis & Insights from Training Gopher | [`gopher-paper/`](gopher-paper/) | 280B、MassiveText、152 任务与“规模买不到推理” |
| The Pile: An 800GB Dataset of Diverse Text for Language Modeling | [`the-pile-paper/`](the-pile-paper/) | 22 个来源、BPB 评测与数据审计 |
| Training Compute-Optimal Large Language Models (Chinchilla) | [`chinchilla-paper/`](chinchilla-paper/) | 400+ 模型、N/D 等比例、70B/1.4T 与 20 token/参数 |
| PaLM: Scaling Language Modeling with Pathways | [`palm-paper/`](palm-paper/) | 540B 稠密模型、Pathways、780B token 与规模边界 |
| Scaling Data-Constrained Language Models | [`data-constrained-paper/`](data-constrained-paper/) | 数据受限、4 epoch 近无损、16 epoch 半衰期与 2× 代码增广 |
| Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters | [`test-time-compute-paper/`](test-time-compute-paper/) | 难度自适应、PRM 搜索、顺序修订与 14× 交换率 |
| Large Language Monkeys: Scaling Inference Compute with Repeated Sampling | [`large-language-monkeys-paper/`](large-language-monkeys-paper/) | 覆盖率/精确率、重复采样与验证器瓶颈 |
| Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer (T5) | [`t5-paper/`](t5-paper/) | text-to-text、C4 与系统化消融 |
| Preference-Based Policy Learning (PPL) | [`ppl-paper/`](ppl-paper/) | 专家排序、行为直方图与 (1+λ)-ES 自训练 |
| APRIL: Active Preference-learning based Reinforcement Learning | [`april-paper/`](april-paper/) | 一比特排序、版本空间主动查询与 15 次追平 IRL |
| Programming by Feedback | [`programming-by-feedback-paper/`](programming-by-feedback-paper/) | 噪声用户模型、EUS 主动查询与四个小任务的概念验证 |
| Deep Reinforcement Learning from Human Preferences | [`drlhp-paper/`](drlhp-paper/) | 片段偏好、Bradley–Terry 奖励模型与在线反馈 |
| Training language models to follow instructions with human feedback (InstructGPT) | [`instructgpt-paper/`](instructgpt-paper/) | RLHF 三步、偏好评测与对齐税 |
| Proximal Policy Optimization Algorithms (PPO) | [`ppo-paper/`](ppo-paper/) | 裁剪概率比、一阶信任域与 RLHF 的起点 |
| Fine-Tuning Language Models from Human Preferences | [`fine-tuning-lm-hfp-paper/`](fine-tuning-lm-hfp-paper/) | 四选一偏好、奖励模型、KL 惩罚与“聪明的复制” |
| Learning to Summarize from Human Feedback | [`learning-to-summarize-paper/`](learning-to-summarize-paper/) | 成对比较奖励模型、PPO + KL、长度控制与过度优化 |
| Direct Preference Optimization: Your Language Model is Secretly a Reward Model | [`dpo-paper/`](dpo-paper/) | 闭式重参数化、分类损失与离线偏好优化 |
| Constitutional AI: Harmlessness from AI Feedback | [`constitutional-ai-paper/`](constitutional-ai-paper/) | 宪法原则、批评-修订、RLAIF 与非回避助手 |
| Finetuned Language Models Are Zero-Shot Learners (FLAN) | [`flan-paper/`](flan-paper/) | 指令微调、任务簇留出与 20/25 |
| Multitask Prompted Training Enables Zero-Shot Task Generalization (T0) | [`t0-paper/`](t0-paper/) | 显式多任务、P3 提示池与 9/11 的零样本泛化 |
| Scaling Instruction-Finetuned Language Models (Flan-PaLM) | [`scaling-flan-paper/`](scaling-flan-paper/) | 1.8K 任务、540B 与思维链的三条规模化轴 |
| The Flan Collection: Designing Data and Methods for Effective Instruction Tuning | [`flan-collection-paper/`](flan-collection-paper/) | 四个设计决定、3B 对 175B 的口径与单任务微调起点 |
| Large Language Models are Zero-Shot Reasoners (Zero-shot-CoT) | [`zero-shot-cot-paper/`](zero-shot-cot-paper/) | 一句触发语、12 个任务与 17 个模型 |
| Large Language Models Are Reasoning Teachers | [`reasoning-teacher-paper/`](reasoning-teacher-paper/) | Fine-tune-CoT、diverse reasoning 与推理蒸馏的起点 |
| The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement | [`last-ai-rsi-paper/`](last-ai-rsi-paper/) | B0–L5 自主性阶梯、HCI、四个场景与八个工业样本 |
| The Art of Scaling Reinforcement Learning Compute for LLMs | [`rl-scaling-paper/`](rl-scaling-paper/) | sigmoid 曲线、A/B/C_mid、ScaleRL 与 10 万 GPU 小时外推 |
| HyperAgents | [`hyperagents-paper/`](hyperagents-paper/) | task + meta 合一、元认知自修改、imp@50 跨域迁移与证据边界 |
| Harness²: Recursive Agent Harnessing for an Open World | [`harness2-paper/`](harness2-paper/) | 执行/改进两层递归、无标签对比步与经验库 |
| Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning | [`rl-posttrain-scaling-paper/`](rl-posttrain-scaling-paper/) | log-log 学习曲线、k(N) 饱和、数据复用与 0.5B–72B |
| GPT-4 Technical Report | [`gpt4-paper/`](gpt4-paper/) | 可预测 scaling、人类考试与系统卡 |
| GPT-4o System Card | [`gpt4o-paper/`](gpt4o-paper/) | omni 接口、语音风险与 Preparedness 记分卡 |
| LLaMA: Open and Efficient Foundation Language Models | [`llama-paper/`](llama-paper/) | 公开数据、小模型长训与推理成本 |
| Llama 2: Open Foundation and Fine-Tuned Chat Models | [`llama2-paper/`](llama2-paper/) | SFT + RM + RLHF、安全微调与开放对话模型 |
| The Llama 3 Herd of Models | [`llama3-paper/`](llama3-paper/) | 15.6T token、405B、DPO 与数据工程 |
| Qwen Technical Report (Qwen-1) | [`qwen-paper/`](qwen-paper/) | 3T token、152K 词表、RLHF 与工具调用 |
| Qwen2 Technical Report | [`qwen2-paper/`](qwen2-paper/) | 7T token、GQA、57B-A14B 与 DPO |
| Qwen2.5 Technical Report | [`qwen2.5-paper/`](qwen2.5-paper/) | 18T token、百万 SFT、DPO + GRPO 与 1M 上下文 |
| Qwen3 Technical Report | [`qwen3-paper/`](qwen3-paper/) | 36T token、双模式推理与强到弱蒸馏 |
| Qwen3.5（发布博客 + 模型卡 + Omni 报告） | [`qwen3.5-paper/`](qwen3.5-paper/) | 397B-A17B、3:1 混合注意力与原生多模态 |
| DeepSeek LLM: Scaling Open-Source Language Models with Longtermism | [`deepseek-llm-paper/`](deepseek-llm-paper/) | 2T token、Scaling Law 与 67B 的开源起点 |
| DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models | [`deepseek-math-paper/`](deepseek-math-paper/) | 120B 网页数学语料、GRPO 与 MATH 51.7% |
| Adaptive Mixtures of Local Experts | [`adaptive-mixtures-paper/`](adaptive-mixtures-paper/) | 竞争式误差函数、混合高斯与 2–3 个活跃专家 |
| Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer | [`sparsely-gated-moe-paper/`](sparsely-gated-moe-paper/) | 稀疏 top-k 门控、shrinking batch 与 137B 的容量账 |
| GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding | [`gshard-paper/`](gshard-paper/) | 注解 + SPMD 自动分片、top-2 容量与 600B 的 4 天账 |
| GLaM: Efficient Scaling of Language Models with Mixture-of-Experts | [`glam-paper/`](glam-paper/) | 1.2T 总参数 / 96.6B 激活、64 专家 top-2 与两笔能效账 |
| Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity | [`switch-transformers-paper/`](switch-transformers-paper/) | top-1 路由、7× 预训练加速、1.6T 与稳定性配方 |
| Unified Scaling Laws for Routed Language Models | [`unified-scaling-laws-routed-paper/`](unified-scaling-laws-routed-paper/) | N/E 双线性 scaling law、EPC、N_cutoff 与 S-BASE / RL-R / HASH 对比 |
| Mixtral of Experts | [`mixtral-paper/`](mixtral-paper/) | 8 专家 top-2、47B 总参数 / 13B 激活、32k 上下文与路由分析 |
| Mixture-of-Experts with Expert Choice Routing | [`expert-choice-paper/`](expert-choice-paper/) | 专家选 token、构造均衡、2× 收敛与 batch 依赖的边界 |
| ST-MoE: Designing Stable and Transferable Sparse Expert Models | [`st-moe-paper/`](st-moe-paper/) | router z-loss、微调协议与 269B 的 32B 稠密算力档 |
| Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints | [`sparse-upcycling-paper/`](sparse-upcycling-paper/) | 稠密检查点 → 稀疏 MoE、约 50% 沉没成本、Expert Choice 与初始掉点 |
| OLMoE: Open Mixture-of-Experts Language Models | [`olmoe-paper/`](olmoe-paper/) | 1.3B 激活 / 6.9B 总参数、64 专家 top-8、dropless 与逐项消融 |
| DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models | [`deepseek-moe-paper/`](deepseek-moe-paper/) | 细粒度专家、共享专家与 40% 算力的 MoE |
| Scaling Laws for Fine-Grained Mixture of Experts | [`fine-grained-moe-scaling-paper/`](fine-grained-moe-scaling-paper/) | 粒度 G、E=64、20×/40× 与算力最优配置 |
| DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model | [`deepseek-v2-paper/`](deepseek-v2-paper/) | MLA、236B/21B 与两笔成本账 |
| DeepSeek-V3 Technical Report | [`deepseek-v3-paper/`](deepseek-v3-paper/) | 671B/37B、aux-loss-free、MTP、FP8 与 2.788M GPU 小时 |
| DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning | [`deepseek-r1-paper/`](deepseek-r1-paper/) | R1-Zero、四段式流水线与蒸馏 |
| DAPO: An Open-Source LLM Reinforcement Learning System at Scale | [`dapo-paper/`](dapo-paper/) | Clip-Higher、Dynamic Sampling、Token-level Loss 与 Overlong Shaping |
| Gemma: Open Models Based on Gemini Research and Technology | [`gemma-paper/`](gemma-paper/) | 2B/7B 双尺寸、256k 词表与开源小模型配方 |
| Gemma 2: Improving Open Language Models at a Practical Size | [`gemma2-paper/`](gemma2-paper/) | 2B/9B/27B、知识蒸馏、滑窗 + 全局注意力与 27B 的成绩单 |
| Gemma 3 Technical Report | [`gemma3-paper/`](gemma3-paper/) | 1B/4B/12B/27B、5:1 局部/全局、SigLIP + P&S、QAT 与 128K |
| Gemma 4 Technical Report | [`gemma4-paper/`](gemma4-paper/) | E2B/E4B/12B/26B-A4B/31B、p-RoPE、12B 无编码器、QAT + MTP |
| RRSI: Regularized Recursive Self-Improvement of Agent Harnesses | [`rrsi-paper/`](rrsi-paper/) | 提案/选择双侧正则、退火编辑预算与 OOD 迁移 |
| SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness | [`sol-pi-paper/`](sol-pi-paper/) | 受约束效率搜索、隔离验证与四个 harness 机制 |
| Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses | [`ahe-paper/`](ahe-paper/) | 组件/经验/决策三层可观察性、文件级 harness 与可证伪 manifest |
| Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution | [`ouroboros-paper/`](ouroboros-paper/) | reviewed commit 闸门、两种核心进化、Hope 161 天与运营安全 |
| SIA: Self Improving AI with Harness & Weight Updates | [`sia-paper/`](sia-paper/) | 两个孤岛、双杠杆闭环、六种 RL 算法与 W-only 缺口 |
| Evo-Harness: Context-to-Harness Skill Compilation for Self-Evolving Agents | [`evo-harness-paper/`](evo-harness-paper/) | 在线技能编译、两层 harness、反馈 grounding 与求解器能力边界 |
| Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents | [`harness-updating-paper/`](harness-updating-paper/) | 更新/受益两种能力、7 模型 × 3 基准、激活失败与遵守失败 |
| Freehand: The Bitter Lesson Comes to Agent Harnesses | [`freehand-paper/`](freehand-paper/) | 少预设、多交还：shell + memory + meter、11 设置全胜与能力反转 |
| Dream-RSI: Recursive Self-Improvement through Evolving Worlds | [`dream-rsi-paper/`](dream-rsi-paper/) | 历史即回放模拟器、元层探索策略、9 任务与证据边界 |
| Let's Verify Step by Step | [`lets-verify-paper/`](lets-verify-paper/) | 过程监督、PRM800K 与 78.2% 的选择准确率 |
| Training Verifiers to Solve Math Word Problems (GSM8K) | [`gsm8k-paper/`](gsm8k-paper/) | 8.5K 应用题、验证器与 30× 模型规模的账 |
| LIMA: Less Is More for Alignment | [`lima-paper/`](lima-paper/) | 1,000 条 SFT、表面对齐假说与 43% 的口径 |
| Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation | [`stop-paper/`](stop-paper/) | seed improver 递归改自己、跨任务迁移与沙箱绕过率 |
| Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement | [`godel-agent-paper/`](godel-agent-paper/) | 运行时 monkey patching、π/I 联合递归、四基准与 free 版本的模型升级混淆 |
| Understanding R1-Zero-Like Training: A Critical Perspective | [`r1-zero-critical-paper/`](r1-zero-critical-paper/) | 基座体检、模板破坏、GRPO 两个偏差、Dr. GRPO 与 27 小时配方 |
| Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents | [`dgm-paper/`](dgm-paper/) | 实证替代证明、开放归档踏脚石、SWE-bench 20→50 与目标劫持 |
| Recursive Self-improvement of AI Research Agents | [`aide2-paper/`](aide2-paper/) | 双层嵌套树搜索、AIDE² 的 8 天 7 次改写、四个 held-out 与 reward hacking 下降 |
| Automated Design of Agentic Systems | [`adas-paper/`](adas-paper/) | 代码空间搜索、Meta Agent Search、归档踏脚石与 ARC / 四域迁移 |
