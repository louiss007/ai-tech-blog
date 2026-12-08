# 论文精读

单篇论文的精读与公众号改写。每篇一个目录，正文、配图、构建脚本放在一起。

| 论文 | 目录 | 主题 |
|---|---|---|
| LoRA: Low-Rank Adaptation of Large Language Models | [`lora-paper/`](lora-paper/) | 低秩适配的假设、证据与边界 |
| Parameter-Efficient Transfer Learning for NLP | [`adapter-paper/`](adapter-paper/) | 冻结基座 + 每层小模块的起点 |
| Attention Is All You Need | [`transformer-paper/`](transformer-paper/) | 只用注意力重写序列建模 |
| Improving Language Understanding by Generative Pre-Training (GPT-1) | [`gpt-paper/`](gpt-paper/) | 预训练 + 微调的起点 |
| BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding | [`bert-paper/`](bert-paper/) | 掩码语言模型与深度双向预训练 |
| Deep contextualized word representations (ELMo) | [`elmo-paper/`](elmo-paper/) | 上下文词向量与全层融合 |
| Learned in Translation: Contextualized Word Vectors (CoVe) | [`cove-paper/`](cove-paper/) | 翻译编码器迁移、token 级上下文向量与 SOTA 的边界 |
| Language Models are Unsupervised Multitask Learners (GPT-2) | [`gpt2-paper/`](gpt2-paper/) | 零样本多任务与 scaling |
| Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism | [`megatron-paper/`](megatron-paper/) | 层内模型并行、f/g 算子与 8.3B 的 76% 扩展效率 |
| Mixed Precision Training | [`mixed-precision-paper/`](mixed-precision-paper/) | FP16 训练、三个数值补丁与 2–8× 的边界 |
| ZeRO: Memory Optimizations Toward Training Trillion Parameter Models | [`zero-paper/`](zero-paper/) | 16 字节/参数、三级切分与 100B 的 15 PFLOPS |
| ZeRO-Offload: Democratizing Billion-Scale Model Training | [`zero-offload-paper/`](zero-offload-paper/) | 16M→2M、4M 通信、单卡 13B 与 DPU |
| ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning | [`zero-infinity-paper/`](zero-infinity-paper/) | 20 字节/参数、1T 单节点、32T/512 卡与三级内存 |
| ZeRO++: Extremely Efficient Collective Communication for Large Model Training | [`zeropp-paper/`](zeropp-paper/) | 3M→0.75M、三次通信的量化与分层 |
| Language Models are Few-Shot Learners (GPT-3) | [`gpt3-paper/`](gpt3-paper/) | 上下文学习与 175B 的边界 |
| Training Compute-Optimal Large Language Models (Chinchilla) | [`chinchilla-paper/`](chinchilla-paper/) | 400+ 模型、N/D 等比例、70B/1.4T 与 20 token/参数 |
| Scaling Data-Constrained Language Models | [`data-constrained-paper/`](data-constrained-paper/) | 数据受限、4 epoch 近无损、16 epoch 半衰期与 2× 代码增广 |
| Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters | [`test-time-compute-paper/`](test-time-compute-paper/) | 难度自适应、PRM 搜索、顺序修订与 14× 交换率 |
| Large Language Monkeys: Scaling Inference Compute with Repeated Sampling | [`large-language-monkeys-paper/`](large-language-monkeys-paper/) | 覆盖率/精确率、重复采样与验证器瓶颈 |
| Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer (T5) | [`t5-paper/`](t5-paper/) | text-to-text、C4 与系统化消融 |
| Training language models to follow instructions with human feedback (InstructGPT) | [`instructgpt-paper/`](instructgpt-paper/) | RLHF 三步、偏好评测与对齐税 |
| Finetuned Language Models Are Zero-Shot Learners (FLAN) | [`flan-paper/`](flan-paper/) | 指令微调、任务簇留出与 20/25 |
| Scaling Instruction-Finetuned Language Models (Flan-PaLM) | [`scaling-flan-paper/`](scaling-flan-paper/) | 1.8K 任务、540B 与思维链的三条规模化轴 |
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
| DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models | [`deepseek-moe-paper/`](deepseek-moe-paper/) | 细粒度专家、共享专家与 40% 算力的 MoE |
| DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model | [`deepseek-v2-paper/`](deepseek-v2-paper/) | MLA、236B/21B 与两笔成本账 |
| DeepSeek-V3 Technical Report | [`deepseek-v3-paper/`](deepseek-v3-paper/) | 671B/37B、aux-loss-free、MTP、FP8 与 2.788M GPU 小时 |
| DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning | [`deepseek-r1-paper/`](deepseek-r1-paper/) | R1-Zero、四段式流水线与蒸馏 |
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
