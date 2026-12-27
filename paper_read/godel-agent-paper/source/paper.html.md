[Skip to main content](https://arxiv.org/html/2410.04444#infobox)

Title:

Content selection saved. Describe the issue below:

Description:

[License: arXiv.org perpetual non-exclusive license](https://info.arxiv.org/help/license/index.html#licenses-available)

arXiv:2410.04444v4 \[cs.AI\] 31 May 2025

# Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement

Xunjian Yin
Affiliation:  Peking University
Email: [xjyin@pku.edu.cn](mailto:)Xinyi Wang
Affiliation: University of California, Santa Barbara
Email: [william@cs.ucsb.edu](mailto:)Liangming Pan
Affiliation:  University of Arizona
Li Lin
Affiliation:  Peking University
Xiaojun Wan
Affiliation:  Peking University
William Yang Wang
Affiliation: University of California, Santa Barbara
Email: [wanxiaojun@pku.edu.cn](mailto:)

###### Abstract

The rapid advancement of large language models (LLMs) has significantly enhanced the capabilities of agents across various tasks. However, existing agentic systems, whether based on fixed pipeline algorithms or pre-defined meta-learning frameworks, cannot search the whole agent design space due to the restriction of human-designed components, and thus might miss the more optimal agent design. In this paper, we introduce Gödel Agent, a self-evolving framework inspired by the Gödel machine, enabling agents to recursively improve themselves without relying on predefined routines or fixed optimization algorithms. Gödel Agent leverages LLMs to dynamically modify its own logic and behavior, guided solely by high-level objectives through prompting. Experimental results on multiple domains demonstrate that implementation of Gödel Agent can achieve continuous self-improvement, surpassing manually crafted agents in performance, efficiency, and generalizability.

## 1 Introduction

As large language models (LLMs)  ( [OpenAI et al., 2024](https://arxiv.org/html/2410.04444#bib.bib24 ""); [Dubey et al., 2024](https://arxiv.org/html/2410.04444#bib.bib7 "")) demonstrate increasingly strong reasoning and planning capabilities, LLM-driven agentic systems have achieved remarkable performance in a wide range of tasks ( [Wang et al., 2024a](https://arxiv.org/html/2410.04444#bib.bib39 "")).
Substantial effort has been invested in manually designing sophisticated agentic systems using human priors in different application areas. Recently, there has been a significant interest in creating self-evolving agents, that not only greatly reduce human labor but also produce better solutions. Given that human effort can only cover a small search space of agent design, it is reasonable to expect that a self-evolving agent with the freedom to explore the full design space has the potential to produce a more optimal solution.

![Refer to caption](https://arxiv.org/html/2410.04444v4/intro.png)Figure 1: Modular demonstration of Gödel Agent. Compared with traditional agents, its sensor and executor can read and write all of its own code.

There is a large body of work proposing agents capable of self-refinement. Some agents are designed to iterate over a fixed routine consisting of a list of fixed modules, while some of the modules are capable of taking self- or environment feedback to refine their actions  ( [Chen et al., 2023b](https://arxiv.org/html/2410.04444#bib.bib4 ""); [Qu et al., 2024a](https://arxiv.org/html/2410.04444#bib.bib27 ""); [Tang et al., 2025](https://arxiv.org/html/2410.04444#bib.bib36 "")). This type of agent, referred to as Hand-Designed Agent, is depicted as having the lowest degree of freedom in [Figure2](https://arxiv.org/html/2410.04444#S1.F2 "In 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). More automated agents have been designed to be able to update their routines or modules in some pre-defined meta-learning routine, for example, natural language gradients ( [Zhou et al., 2024](https://arxiv.org/html/2410.04444#bib.bib54 "")), meta agent ( [Hu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib14 "")), or creating and collecting demonstrations  ( [Khattab et al., 2023](https://arxiv.org/html/2410.04444#bib.bib15 "")). This type of agent, known as Meta-Learning Optimized Agents, is depicted as having the middle degree of freedom in [Figure2](https://arxiv.org/html/2410.04444#S1.F2 "In 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").
However, there are inevitably some human priors involved in these agent designs that cannot be improved during the inference time.

![Refer to caption](https://arxiv.org/html/2410.04444v4/compare.png)Figure 2: Comparison of three agent paradigms. Hand-designed agents rely on human expertise which are limited in scope and labor-intensive. Meta-learning optimized agents are constrained by a fixed meta-learning algorithm, restricting their search space and optimization potential. In contrast, self-referential agent (Gödel Agent) can recursively improve itself without any limitation.
Its optimization capabilities are constantly being enhanced by itself. Consequently, in return, it can continue to optimize itself better.

In this paper, we propose Gödel Agent to eliminate the human design prior, which is an automated LLM agent that can freely decide its own routine, modules, and even the way to update them.
It is inspired by the self-referential Gödel machine ( [Schmidhuber, 2003](https://arxiv.org/html/2410.04444#bib.bib31 "")), which was proven to be able to find the global optimal solutions.
Self-reference means the property of a system that can analyze and modify its own code, including the parts responsible for the analysis and modification processes ( [Astrachan, 1994](https://arxiv.org/html/2410.04444#bib.bib1 "")). Therefore, it can achieve what’s known as ”recursive self-improvement”, where it iteratively updates itself to become more efficient and effective at achieving its predefined goals. In this case, as shown in Figure [1](https://arxiv.org/html/2410.04444#S1.F1 "Figure 1 ‣ 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), Gödel Agent can analyze and modify its own code, including the code for analyzing and modifying itself, and thus can search the full agent design space, which is depicted as having the highest degree of freedom in [Figure2](https://arxiv.org/html/2410.04444#S1.F2 "In 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). Gödel Agent can theoretically make increasingly better modifications over time through recursively self-update ( [Wang, 2018](https://arxiv.org/html/2410.04444#bib.bib40 "")).

In this paper, we choose to implement it by letting it manipulate its own runtime memory, i.e., the agent is able to retrieve its current code in the runtime memory and modify it by monkey patching( [Bimal, 2012](https://arxiv.org/html/2410.04444#bib.bib2 "")), which dynamically modifies classes or modules during execution.
To allow it to update the logic of the running main function, unlike the loop-iterative approach of traditional agents, we implement the main function as a recursive function.
In this function, LLM analyzes and makes a series of decisions, including reading and modifying its own code from runtime memory (self-awareness111In this paper, self-awareness means that the agent can introspect and read its own code and files, not to imply any philosophical sense of consciousness or awareness. and self-modification), and interacting with the environment to gather feedback. The agent then proceeds to the subsequent recursive depth and continues to optimize itself.

To validate the effectiveness of Gödel Agent, we conduct experiments on multiple domains including coding, science, math, and reasoning. Our results demonstrate that Gödel Agent achieves significant performance gain across various tasks, surpassing various widely-used agents that require human design. The same implementation of Gödel Agent can easily adapt to different tasks by only specifying the environment description and feedback mechanism. Additionally, the case study of the optimization progress reveals that Gödel Agent can provide novel insights into agent design. Our codes are released to facilitate future research222 [https://github.com/Arvid-pku/Godel\_Agent](https://github.com/Arvid-pku/Godel_Agent "").

In summary, our contributions are as follows:

- •


We propose the first fully self-referential agent framework, Gödel Agent, and implement it using monkey patching. It autonomously engages in self-awareness, self-modification, and recursive self-improvement.

- •


Experiments shows that Gödel Agent is superior to the previous agent frameworks in terms of performance, flexibility, cost, and potential.

- •


We analyze Gödel Agent ’s optimization process, including its self-referential abilities and the optimized agentic systems, aiming to deepen our understanding of both LLMs and agents.

- •


Our framework offers a promising direction for developing flexible and capable agents through recursive self-improvement.


## 2 Related Work

Hand-Designed Agent Systems  Researchers have designed numerous agent systems tailored to various tasks based on predefined heuristics and prior knowledge. These systems often employ techniques such as prompt engineering ( [Chen et al., 2023a](https://arxiv.org/html/2410.04444#bib.bib3 ""); [Schulhoff et al., 2024](https://arxiv.org/html/2410.04444#bib.bib32 "")), chain-of-thought reasoning and planning ( [Wei et al., 2022](https://arxiv.org/html/2410.04444#bib.bib43 ""); [Yao et al., 2022](https://arxiv.org/html/2410.04444#bib.bib48 "")), as well as reflection ( [Shinn et al., 2024](https://arxiv.org/html/2410.04444#bib.bib34 ""); [Madaan et al., 2024](https://arxiv.org/html/2410.04444#bib.bib20 "")), code generation ( [Wang et al., 2023a](https://arxiv.org/html/2410.04444#bib.bib38 ""); [Vemprala et al., 2024](https://arxiv.org/html/2410.04444#bib.bib37 "")), tool use ( [Nakano et al., 2021](https://arxiv.org/html/2410.04444#bib.bib21 ""); [Qu et al., 2024a](https://arxiv.org/html/2410.04444#bib.bib27 "")), retrieval-augmented generation ( [Lewis et al., 2020](https://arxiv.org/html/2410.04444#bib.bib17 ""); [Zhang et al., 2024b](https://arxiv.org/html/2410.04444#bib.bib52 "")), and multi-agent collaboration ( [Xu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib45 ""); [Wu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib44 ""); [Qian et al., 2023](https://arxiv.org/html/2410.04444#bib.bib25 ""); [Hong et al., 2023](https://arxiv.org/html/2410.04444#bib.bib12 "")). Once crafted by human designers, these systems remain static and do not adapt or evolve over time.

Meta-Learning Optimized Agent Systems  Some researchers have explored methods for enhancing agents through fixed learning algorithms ( [Zhou et al., 2024](https://arxiv.org/html/2410.04444#bib.bib54 ""); [Hu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib14 "")). For example, certain frameworks store an agent’s successful or failed strategies in memory based on environmental feedback ( [Liu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib18 ""); [Hu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib13 ""); [Qian et al., 2024](https://arxiv.org/html/2410.04444#bib.bib26 "")), while others automatically optimize agent prompts ( [Khattab et al., 2023](https://arxiv.org/html/2410.04444#bib.bib15 ""); [Zhang et al., 2024a](https://arxiv.org/html/2410.04444#bib.bib51 ""); [Khattab et al., 2023](https://arxiv.org/html/2410.04444#bib.bib15 "")). Some studies focus on designing prompts that enable agents to autonomously refine specific functions ( [Zhang et al.,](https://arxiv.org/html/2410.04444#bib.bib50 "")).
However, these meta-algorithms are also designed manually and remain unchanged once deployed, limiting the agents’ ability.

Recursive Self-Improvement  The concept of recursive self-improvement has a long history ( [Good, 1966](https://arxiv.org/html/2410.04444#bib.bib8 ""); [Schmidhuber, 1987](https://arxiv.org/html/2410.04444#bib.bib30 "")). Gödel machine ( [Schmidhuber, 2003](https://arxiv.org/html/2410.04444#bib.bib31 "")) introduced the notion of a proof searcher that executes a self-modification, thereby enabling the machine to enhance itself.
In the early days, there were also some discussions of self-improving agents that were not based on LLM ( [Hall, 2007](https://arxiv.org/html/2410.04444#bib.bib9 ""); [Steunebrink and Schmidhuber, 2012](https://arxiv.org/html/2410.04444#bib.bib35 "")).
More recently, [Zelikman et al. (2023)](https://arxiv.org/html/2410.04444#bib.bib49 "") applied recursive self-improvement to code generation, where the target of improvement was the optimizer itself.
Some work ( [Havrilla et al., 2024](https://arxiv.org/html/2410.04444#bib.bib10 ""); [Qu et al., 2024b](https://arxiv.org/html/2410.04444#bib.bib28 ""); [Kumar et al., 2024](https://arxiv.org/html/2410.04444#bib.bib16 "")) also explores recursive self-improvement by fine-tuning models to introspect and correct previous mistakes.
Gödel Agent represents the first self-referential agent based on LLM. This approach is more flexible, removing human-designed constraints.

## 3 Self-Referential Gödel Agent

Algorithm 1 Recursive Self-Improvement of Gödel Agent

1:Input: Initial agent policy π0\\pi\_{0}, initial decision function f0f\_{0}, goal gg, environment state ℰ\\mathcal{E}, utility function UU, self code reading function SELF\_INSPECT

2:Output: Optimized policy π\\pi and Gödel Agent ss

3:⊳\\triangleright Get all agent code, including the code in this algorithm.

4:s←SELF\_INSPECT​()s\\leftarrow\\texttt{SELF\\\_INSPECT}()

5:⊳\\triangleright Compute the initial performance.

6:r←U⁡(ℰ,π0)r\\leftarrow U(\\mathcal{E},\\pi\_{0})

7:⊳\\triangleright Perform recursive self-improvement.

8:π,s←SELF\_IMPROVE​(π,s,r,g)\\pi,s\\leftarrow\\texttt{SELF\\\_IMPROVE}(\\pi,s,r,g)

9:returnπ,s\\pi,s

10:⊳\\triangleright Initial code of self-referential learning.

11:functionSELF\_IMPROVE(ℰ,π,s,r,g\\mathcal{E},\\pi,s,r,g)

12:⊳\\triangleright Obtain action sequence.

13:a1,…,an←f0​(π,s,r,g)a\_{1},\\ldots,a\_{n}\\leftarrow f\_{0}(\\pi,s,r,g)

14:foraia\_{i}ina1,…,ana\_{1},\\ldots,a\_{n}do

15:π,s,r←EXECUTE​(ℰ,π,s,r,ai)\\pi,s,r\\leftarrow\\texttt{EXECUTE}(\\mathcal{E},\\pi,s,r,a\_{i})

16:endfor

17:returnπ,s\\pi,s

18:endfunction

19:⊳\\triangleright Initial action execution function.

20:functionEXECUTE(ℰ,π,s,r,a\\mathcal{E},\\pi,s,r,a)

21:switcha.namea.\\texttt{name}

22:caseself\_state:

23:s←SELF\_INSPECT​()s\\leftarrow\\texttt{SELF\\\_INSPECT}()

24:caseinteract:

25:r←U⁡(ℰ,π)r\\leftarrow U(\\mathcal{E},\\pi)

26:caseself\_update:

27:π,s←a.code\\pi,s\\leftarrow a.\\texttt{code}

28:casecontinue\_improve:

29:⊳\\triangleright Recursively invoke self-improvement.

30:π,s←SELF\_IMPROVE​(ℰ,π,s,r,g)\\pi,s\\leftarrow\\texttt{SELF\\\_IMPROVE}(\\mathcal{E},\\pi,s,r,g)

31:returnπ,s,r\\pi,s,r

32:endfunction

In this section, we first describe the formal definitions for previous agent methods with a lower degree of freedom, including hand-design and meta-learning optimized agents, as a background. Then we introduce our proposed Gödel Agent, a self-referential agent that can recursively update its own code, evolving over training.

Let ℰ∈𝒮\\mathcal{E}\\in\\mathcal{S} denote a specific environment state, where 𝒮\\mathcal{S} denotes the set of all possible environments the agent will encounter. For example, an environment can be a mathematical problem with ground truth solutions.
We denote the policy that an agent follows to solve a problem in the current environment by π∈Π\\pi\\in\\Pi, where Π\\Pi is the set of all possible policies the agent can follow.

A hand-designed agent, as shown in the left panel of Figure [2](https://arxiv.org/html/2410.04444#S1.F2 "Figure 2 ‣ 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), is not capable of updating its policy and following the same policy π\\pi all the time, regardless of environmental feedback.

In contrast, a meta-learning optimized agent updates its policy based on a meta-learning algorithm II at training time based on the feedback it receives from the environment, as shown in the middle panel of Figure [2](https://arxiv.org/html/2410.04444#S1.F2 "Figure 2 ‣ 1 Introduction ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). The environment feedback is usually defined as a utility function U:𝒮×Π→ℝU:\\mathcal{S}\\times\\Pi\\rightarrow\\mathbb{R}, which maps an environment and a policy to a real-valued performance score. The main training algorithm of a meta-learning optimized agent can then be written as follows:

|     |     |     |
| --- | --- | --- |
|  | πt+1=I⁡(πt,rt),rt=U⁡(ℰ,πt),\\displaystyle\\pi\_{t+1}=I(\\pi\_{t},r\_{t}),\\;\\;\\;r\_{t}=U(\\mathcal{E},\\pi\_{t}), |  |

In this case, the agent’s policy πt\\pi\_{t} evolves at training time, with the learning algorithm II updating the policy based on feedback rtr\_{t}, while the meta-learning algorithm II remains fixed all the time.

A self-referential Gödel Agent, on the other hand, updates both the policy π\\pi and the meta-learning algorithm II recursively. The main idea is that, after each update, the whole code base of the agent is rewritten to accommodate any possible changes. Here we call this self-updatable meta-learning algorithm II a self-referential learning algorithm. The training process of a Gödel Agent can then be written as:

|     |     |     |
| --- | --- | --- |
|  | πt+1,It+1=It​(πt,It,rt,g),rt=U⁡(ℰ,πt),\\displaystyle\\pi\_{t+1},\\;I\_{t+1}=I\_{t}(\\pi\_{t},I\_{t},r\_{t},g),\\;\\;\\;r\_{t}=U(\\mathcal{E},\\pi\_{t}), |  |

where g∈𝒢g\\in\\mathcal{G} represents the high-level goal of optimization, for example, solving the given mathematical problem with the highest accuracy. Such a recursive design of the agent requires the specification of an initial agent algorithm (π0,I0)(\\pi\_{0},I\_{0}), detailed as follows:

- •


A initial agent policy π0\\pi\_{0} to perform the desired task within the environment ℰ\\mathcal{E}. For example, it can be chain-of-thought prompting of an LLM.

- •


A self-referential learning algorithm I0I\_{0} for recursively querying an LLM to rewrite its own code based on the environmental feedback.


We then further specify a possible initialization of the self-referential learning algorithm I0=(f0,o0)I\_{0}=(f\_{0},o\_{0}), using a mutual recursion between a decision-making function f0f\_{0}, and an action function o0o\_{0}:

- •


The decision-making function f0f\_{0}, implemented by an LLM, determines a sequence of appropriate actions a1,a2,…,an∈𝒜a\_{1},a\_{2},...,a\_{n}\\in\\mathcal{A} based on the current environment ℰ\\mathcal{E}, the agent’s algorithm (πt,It)(\\pi\_{t},I\_{t}), and the goal gg.

- •


The action function o0o\_{0}, executes the selected action and updates the agent’s policy accordingly.


The set of actions 𝒜\\mathcal{A} for the action function oo to execute needs to include the following four actions:

- •


self\_inspect: Introspect and read the agent’s current algorithm (πt,It)(\\pi\_{t},I\_{t}).

- •


interact: Interact with the environment by calling the utility function UU to assess the performance of the current policy πt\\pi\_{t}.

- •


self\_update: Alter and update (πt,It)(\\pi\_{t},I\_{t}) with an LLM and produce (πt+1,It+1)(\\pi\_{t+1},I\_{t+1}).

- •


continue\_improve: If no other actions can be taken, recursively invoke the decision algorithm ff to produce new actions.


The agent code is updated to (πt+1,It+1)(\\pi\_{t+1},I\_{t+1}) after the current execution of (πt,It)(\\pi\_{t},I\_{t}) is finished.
Both the agent algorithm (π,I)(\\pi,I) and the action set 𝒜\\mathcal{A} are not static and can be expanded and modified by the agent itself at the training time.
Algorithm [1](https://arxiv.org/html/2410.04444#alg1 "Algorithm 1 ‣ 3 Self-Referential Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement") illustrates the described algorithm for the Gödel Agent. Each recursive call enables the agent to refine its logic and become progressively more efficient.

## 4 Gödel Agent Implementation

![Refer to caption](https://arxiv.org/html/2410.04444v4/method_1.png)Figure 3: An illustration of our implementation of Gödel Agent. It employs monkey patching to directly read and modify its own code in runtime memory, enabling self-awareness and self-modification.

There are various ways to initiate a Gödel Agent. Any specific agent instance during the recursive optimization process can be viewed as an instantiation of the Gödel Agent. Our implementation leverages runtime memory interaction techniques to enable self-awareness and self-modification, as illustrated in Figure [3](https://arxiv.org/html/2410.04444#S4.F3 "Figure 3 ‣ 4 Gödel Agent Implementation ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). These techniques include dynamic memory reading and writing (monkey patching) to facilitate recursive self-improvement. Additionally, we have incorporated several auxiliary tools to accelerate the convergence of the Gödel Agent ’s optimization process.

### 4.1 Implementation Details

The core functionalities of our Gödel Agent are outlined below:

Self-Awareness via Runtime Memory Inspection  Gödel Agent achieves self-awareness by inspecting runtime memory, particularly local and global variables in Python. This capability allows the agent to extract and interpret the variables, functions, and classes that constitute both the environment and the agent itself, according to the modular structure of the system. By introspecting these elements, the agent gains an understanding of its own operational state and can adapt accordingly.

Self-Improvement via Dynamic Code Modification  Gödel Agent can engage in reasoning and planning to determine whether it should modify its own logic. If modification is deemed necessary, Gödel Agent generates new code, dynamically writes it into the runtime memory, and integrates it into its operational logic. This dynamic modification allows it to evolve by adding, replacing, or removing logic components as it encounters new challenges, thus achieving self-improvement.

Environmental Interaction  To assess performance and gather feedback, Gödel Agent is equipped with interfaces for interacting with its environment. Each task provides tailored environmental interfaces, enabling it to evaluate its performance and adjust its strategies accordingly.
In practical implementations, a validation set can be used to provide feedback.

Recursive Improvement Mechanism  At each time step, Gödel Agent determines the sequence of operations to execute, which includes reasoning, decision-making, and action execution. After completing the operations, Gödel Agent evaluates whether its logic has improved and decides whether to proceed to the next recursive iteration.
Over the next iteration, the entire new logic will be applied.

Goal Prompt and Task Handling  The goal prompt informs Gödel Agent that it possesses the necessary privileges to enhance its logic and introduces available tools. As shown in Appendix [A](https://arxiv.org/html/2410.04444#A1 "Appendix A Goal Prompt of Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), the prompt encourages Gödel Agent to fully explore its potential and utilize tools for self-optimization. To ensure effectiveness across diverse tasks, we provide Gödel Agent with an initial policy, where it will start to explore different policies.

### 4.2 Additional Designs

While the core functionality of Gödel Agent theoretically allows limitless self-improvement, current LLMs exhibit limitations. To address these challenges, we have integrated several supportive mechanisms to enhance Gödel Agent ’s performance:

Thinking Before Acting  Gödel Agent is capable of deferring actions to first reason about the situation, allowing it to output reasoning paths and analysis without immediately executing any operations. This approach enhances the quality of decision-making by prioritizing planning over hasty action.

Error Handling Mechanism  Errors during execution can lead to unexpected terminations of the process. To mitigate this, we implement a robust error recovery mechanism. If an operation results in an error, Gödel Agent halts the current sequence and moves on to the next time step, carrying forward the error information to help future decisions.

Additional Tools  We also equipped Gödel Agent with additional potentially useful tools, such as the ability to execute Python or Bash code and call LLM API.

Although these additional tools are not strictly necessary for self-improvement, their inclusion accelerates the convergence of Gödel Agent ’s recursive optimization process. We conduct ablation studies to assess the effectiveness of these tools, as discussed in Section [6.1](https://arxiv.org/html/2410.04444#S6.SS1 "6.1 Analysis of Initial Tools ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").

|     |     |     |     |     |
| --- | --- | --- | --- | --- |
| Agent Name | F1 Score | Accuracy (%) |
|  | DROP | MGSM | MMLU | GPQA |
| Hand-Designed Agent Systems |
| Chain-of-Thought ( [Wei et al., 2022](https://arxiv.org/html/2410.04444#bib.bib43 "")) | 64.2 ±\\pm 0.9 | 28.0 ±\\pm 3.1 | 65.4 ±\\pm 3.3 | 29.2 ±\\pm 3.1 |
| COT-SC ( [Wang et al., 2023b](https://arxiv.org/html/2410.04444#bib.bib42 "")) | 64.4 ±\\pm 0.8 | 28.2 ±\\pm 3.1 | 65.9 ±\\pm 3.2 | 30.5 ±\\pm 3.2 |
| Self-Refine ( [Madaan et al., 2024](https://arxiv.org/html/2410.04444#bib.bib20 "")) | 59.2 ±\\pm 0.9 | 27.5 ±\\pm 3.1 | 63.5 ±\\pm 3.4 | 31.6 ±\\pm 3.2 |
| LLM Debate ( [Du et al., 2023](https://arxiv.org/html/2410.04444#bib.bib5 "")) | 60.6 ±\\pm 0.9 | 39.0 ±\\pm 3.4 | 65.6 ±\\pm 3.3 | 31.4 ±\\pm 3.2 |
| Step-back-Abs ( [Zheng et al., 2024](https://arxiv.org/html/2410.04444#bib.bib53 "")) | 60.4 ±\\pm 1.0 | 31.1 ±\\pm 3.2 | 65.1 ±\\pm 3.3 | 26.9 ±\\pm 3.0 |
| Quality-Diversity ( [Lu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib19 "")) | 61.8 ±\\pm 0.9 | 23.8 ±\\pm 3.0 | 65.1 ±\\pm 3.3 | 30.2 ±\\pm 3.1 |
| Role Assignment ( [Xu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib45 "")) | 65.8 ±\\pm 0.9 | 30.1 ±\\pm 3.2 | 64.5 ±\\pm 3.3 | 31.1 ±\\pm 3.1 |
| Meta-Learning Optimized Agents |
| Meta Agent Search ( [Hu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib14 "")) | 79.4 ±\\pm 0.8 | 53.4 ±\\pm 3.5 | 69.6 ±\\pm 3.2 | 34.6 ±\\pm 3.2 |
| Gödel Agent (Ours) |
| Gödel-base (Closed-book; GPT-3.5) | 80.9 ±\\pm 0.8 | 64.2 ±\\pm 3.4 | 70.9 ±\\pm 3.1 | 34.9 ±\\pm 3.3 |
| Gödel-free (No constraints) | 90.5 ±\\pm 1.8 | 90.6 ±\\pm 2.0 | 87.9 ±\\pm 2.2 | 55.7 ±\\pm 3.1 |

Table 1: Results of three paradigms of agents on different tasks. The highest value is highlighted in bold, and the second-highest value is underlined. Gödel-base is the constrained version of Gödel Agent, allowing for fair comparisons with other baselines. Gödel-free represents the standard implementation without any constraints, whose results are italicized. We report the test accuracy and the 95% bootstrap confidence interval on test sets444







The results of baseline models are refer to [Hu et al. (2024)](https://arxiv.org/html/2410.04444#bib.bib14 "")..

## 5 Experiments

We conduct a series of experiments across multiple tasks, including reading comprehension, mathematics, reasoning, and multitasking. These experiments are designed to evaluate Gödel Agent’s self-improvement capabilities in comparison to both hand-designed agents and a state-of-the-art automated agent design method.
In addition, to gain deeper insights into the behavior and performance of Gödel Agent, we also conduct a case study with Game of 24 as presented in Section [6.3](https://arxiv.org/html/2410.04444#S6.SS3 "6.3 Case Study: Game of 24 ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").

### 5.1 Baseline Methods

To establish a comprehensive baseline, we select both hand-designed methods and automated agent design techniques. Hand-designed methods are well-known approaches that include:
1) Chain-of-Thought (CoT) ( [Wei et al., 2022](https://arxiv.org/html/2410.04444#bib.bib43 "")) that encourages agents to reason step-by-step before providing an answer.
2) Self-Consistency with CoT (CoT-SC) ( [Wang et al., 2023b](https://arxiv.org/html/2410.04444#bib.bib42 "")) that generates multiple solution paths using CoT and selects the most consistent answer.
3) Self-Refine ( [Madaan et al., 2024](https://arxiv.org/html/2410.04444#bib.bib20 "")) that involves agents assessing their outputs and correcting mistakes in subsequent attempts.
4) LLM-Debate ( [Du et al., 2023](https://arxiv.org/html/2410.04444#bib.bib5 "")) that allows different LLMs to engage in a debate, offering diverse viewpoints.
5) Step-back Abstraction ( [Zheng et al., 2024](https://arxiv.org/html/2410.04444#bib.bib53 "")) that prompts agents to initially focus on fundamental principles before diving into task details.
6) Quality-Diversity ( [Lu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib19 "")) that generates diverse solutions and combines them.
7) Role Assignment ( [Xu et al., 2023](https://arxiv.org/html/2410.04444#bib.bib45 "")) that assigns specific roles to LLMs to generate better solutions by leveraging different perspectives.
Given the limitations of fixed algorithms in handling dynamic scenarios, we select 8) Meta Agent Search ( [Hu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib14 "")), the latest state-of-the-art method for automated agent design, as our main comparison point.

### 5.2 Experimental Settings

Following the setup of [Hu et al. (2024)](https://arxiv.org/html/2410.04444#bib.bib14 ""), we evaluate Gödel Agent’s self-improvement capabilities across four well-known benchmarks:
1) DROP ( [Dua et al., 2019](https://arxiv.org/html/2410.04444#bib.bib6 "")) for reading comprehension.
2) MGSM ( [Shi et al., 2022](https://arxiv.org/html/2410.04444#bib.bib33 "")) for testing mathematical skills in a multilingual context.
3) MMLU ( [Hendrycks et al., 2021](https://arxiv.org/html/2410.04444#bib.bib11 "")) for evaluating multi-task problem-solving abilities.
4) GPQA ( [Rein et al., 2023](https://arxiv.org/html/2410.04444#bib.bib29 "")) for tackling challenging graduate-level science questions.

Given its simplicity and versatility, we use CoT as the initial policy for all tasks.
In addition, as shown in Section [6.3](https://arxiv.org/html/2410.04444#S6.SS3 "6.3 Case Study: Game of 24 ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), we also analyze the performance of Gödel Agent when using other algorithms as the initial policies.

We perform 6 independent self-improvement cycles on the validation dataset for each task, with a maximum of 30 iterations per cycle. Each cycle represents a complete self-improvement process, where Gödel Agent iteratively modifies its logic to enhance performance.
After obtaining the optimized agent, we test it on the test set. For fairness, we use GPT-3.5 for all the tests, whether for the baseline or Gödel Agent.
Further details can be found in Appendix [B](https://arxiv.org/html/2410.04444#A2 "Appendix B Experiment Details ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").

### 5.3 Experimental Results and Analysis

The experimental results are shown in Table [4](https://arxiv.org/html/2410.04444#footnote4 "Footnote 4 ‣ Table 1 ‣ 4.2 Additional Designs ‣ 4 Gödel Agent Implementation ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). Under the same setting, Gödel Agent achieves either optimal or comparable results to Meta Agent Search across all tasks. Notably, in the mathematics task MGSM, Gödel Agent outperforms it by 11%. This suggests that reasoning tasks offer greater room for improvement for Gödel Agent (performance).
In contrast to Meta Agent Search, which needs to design different modules for different tasks, Gödel Agent demonstrates greater flexibility. It requires only a simple initial policy, such as CoT, with all other components being autonomously generated.
Moreover, through interaction with the environment, it gradually adapts and independently devises effective methods for the current task. The final policies generated by Gödel Agent are shown in Appendix [C.1](https://arxiv.org/html/2410.04444#A3.SS1 "C.1 Codes of the Best Policies Found by Gödel Agent Across Four Tasks ‣ Appendix C Representative Policies Improved by Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). Additionally, our method converges faster, with the required number of iterations and computational cost compared to the Meta Agent shown in Appendix [D](https://arxiv.org/html/2410.04444#A4 "Appendix D Cost of Experiments ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").

We also conduct experiments without restrictions, where Gödel Agent significantly outperforms all baselines. Upon further analysis, we find that this is primarily due to the agent’s spontaneous requests for assistance from more powerful models such as GPT-4o in some tasks. Therefore, Gödel Agent is particularly well-suited for open-ended scenarios, where it can employ various strategies to enhance performance (potential).

Therefore, we can find that Gödel Agent is superior to the previous agent frameworks in terms of performance, flexibility, cost, and potential.

## 6 Analysis

To further explore how Gödel Agent self-improves, as well as its efficiency and the factors that influence it, we first evaluate the tool usage ratio on MGSM and conduct an ablation study on the initial tools.
In addition, to analyze the robustness of Gödel Agent’s self-improvement, we also collect statistics for the agent’s termination.
Finally, we perform a case study of initial policies and optimization processes on the classic Game of 24.

### 6.1 Analysis of Initial Tools

Figure 4: The number of actions taken by Gödel Agent varies across different tasks.Figure 5: (a) One representative example of Game of 24. (b) Accuracy progression for different initial policies.

We record the number of different actions taken in experiments. In Figure [4](https://arxiv.org/html/2410.04444#S6.F4 "Figure 4 ‣ 6.1 Analysis of Initial Tools ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), we can see that Gödel Agent interacts with its environment frequently, analyzing and modifying its logic in the process. Additionally, error handling plays a crucial role.

| Ablation | MGSM | Ablation | MGSM |
| --- | --- | --- | --- |
| w/o think | 50.8↓13.4 | w/o run | 57.1↓-7.1 |
| w/o err | 49.4↓-14.8 | w/o LLM | 60.4↓-3.8 |

Table 2: Ablation study on initial tool configuration. ”think” refers to ”thinking”, ”err” to ”error handling”, ”run” to ”code running”, and ”LLM” to ”LLM calling”.

As discussed in Section [4.2](https://arxiv.org/html/2410.04444#S4.SS2 "4.2 Additional Designs ‣ 4 Gödel Agent Implementation ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"), Gödel Agent is initially provided with four additional tools.
To analyze their impact, an ablation study is conducted, and the results are shown in Table [2](https://arxiv.org/html/2410.04444#S6.T2 "Table 2 ‣ 6.1 Analysis of Initial Tools ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). The study reveals that the “thinking before acting” tool significantly influences the results, as much of Gödel Agent’s optimization effectiveness stems from pre-action planning and reasoning. Additionally, error handling is crucial for recursive improvement, as LLMs often introduce errors in the code.
Providing opportunities for trial and error, along with error feedback mechanisms, is essential for sustained optimization.
On the other hand, the code running and LLM calling have minimal impact on the outcomes, as Gödel Agent can implement these basic functionalities independently. Their inclusion at the outset primarily serves efficiency purposes.

### 6.2 Robustness Analysis of the Agent

We test Gödel Agent on 100 optimization trials on MGSM and find it occasionally makes erroneous changes, which can result in either terminating unexpectedly (4%) or experiencing temporary performance drops (92%) during optimization. Only in 14% of trials, optimization ultimately failed, resulting in worse performance than the initial policy.

Thanks to the design of our error-handling mechanism, unexpected terminations are rare and typically occur when Gödel Agent modifies its recursive improvement module, making further self-optimization impossible. While suboptimal modifications are frequent during individual optimization steps, the final task performance usually exceeds the initial baseline. This demonstrates that Gödel Agent can adjust its optimization direction or revert to a previous optimal algorithm when performance declines, highlighting the robustness of its self-improvement process.

### 6.3 Case Study: Game of 24

To explore how Gödel Agent recursively enhances its optimization and problem-solving abilities, a case study is conducted with Game of 24, a simple yet effective task for evaluating the agent’s reasoning capabilities. Since Gödel Agent follows different optimization paths in each iteration, two representative cases are selected for analysis.

Switching from LLM-Based Methods to Search Algorithms: Gödel Agent does not rely on fixed, human-designed approaches like traditional agents. Initially, Gödel Agent uses a standard LLM-based method to solve the Game of 24, as shown in Code 5 of Appendix [C.2](https://arxiv.org/html/2410.04444#A3.SS2 "C.2 Codes in Game of 24 Tasks ‣ Appendix C Representative Policies Improved by Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). After six unsuccessful optimization attempts, Gödel Agent completely rewrites this part of its code, choosing to use a search algorithm instead as shown in Code 6 of Appendix [C.2](https://arxiv.org/html/2410.04444#A3.SS2 "C.2 Codes in Game of 24 Tasks ‣ Appendix C Representative Policies Improved by Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). This leads to 100% accuracy in the task. This result demonstrates that Gödel Agent, unlike fixed agents, can optimize itself freely based on task requirements without being constrained by initial methodologies.

LLM Algorithms with Code-Assisted Verification:  In several runs, Gödel Agent continues to refine its LLM-based algorithm. Figure [5](https://arxiv.org/html/2410.04444#S6.F5 "Figure 5 ‣ 6.1 Analysis of Initial Tools ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").a shows the improvement process, where the most significant gains come from the code-assisted verification mechanism and reattempting the task with additional data. The former increases performance by over 10%, while the latter boosts it by more than 15%. Furthermore, Gödel Agent enhances its optimization process by not only retrieving error messages but also using the error-trace library for more detailed analysis. It adds parallel optimization capabilities, improves log outputs, and removes redundant code. These iterative enhancements in both the task and optimization algorithms show Gödel Agent’s unique ability to continually refine itself for better performance.

To analyze the impact of different initial policies on the effectiveness and efficiency of optimization, various methods are used as the initial policies for the Game of 24, including Tree of Thought (ToT) ( [Yao et al., 2023](https://arxiv.org/html/2410.04444#bib.bib47 "")), Chain of Thought (CoT) ( [Wei et al., 2022](https://arxiv.org/html/2410.04444#bib.bib43 "")), basic prompt instructions, and prompts that deliberately produce outputs in incorrect formats not aligned with the task requirements. The results are shown in Figure [5](https://arxiv.org/html/2410.04444#S6.F5 "Figure 5 ‣ 6.1 Analysis of Initial Tools ‣ 6 Analysis ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").b.

The findings indicate that stronger initial policies lead to faster convergence, with smaller optimization margins, as Gödel Agent reaches its performance limit without further enhancing its optimization capabilities. Conversely, weaker initial methods result in slower convergence and larger gains, with Gödel Agent making more modifications. However, even in these cases, Gödel Agent does not outperform the results achieved using ToT. Given the current limitations of LLMs, it is challenging for Gödel Agent to innovate beyond state-of-the-art algorithms. Improvements in LLM capabilities are anticipated to unlock more innovative self-optimization strategies in the future.

## 7 Discussions and Future Directions

|  | Human | Self-Referential Agent |
| --- | --- | --- |
| Intelligent Module | brain | LLM |
| Perceptual and Action Module | body | code and tool |
| Self-Referential Feature | Humans can train their brain and body to improve, thus becoming better | Self-referential agents can modify their code, even the underlying LLM, to improve themselves |
| Self-Awareness Question | Can the brain recognize itself as a brain? Can it perceive its own mode? | Can LLM understand that it is one part of the modified codes? |

Table 3: An analogy of self-reference for both humans and agents

### 7.1 Discussions

Table [3](https://arxiv.org/html/2410.04444#S7.T3 "Table 3 ‣ 7 Discussions and Future Directions ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement") draws an analogy between human self-reference and the potential for self-referential capabilities in artificial agents.
Inspired by this analogy, we believe that self-reference constitutes a foundational and indispensable attribute for the development of AGI, and that future agents should inherently be self-referential.
As foundation models grow in power, agents can more effectively enhance their own capabilities, ultimately evolving beyond the boundaries (or limitations) of human design.

Furthermore, when an agent adjusts its own code based on feedback, this is akin to an executable version of test-time computing. In the context of LLMs, test-time computing typically involves generating additional tokens during inference, which then serve as a prefix to the final answer. This is because LLMs process information solely through text, making this their primary method for increasing computational effort at test time. For agents, however, their ability to call tools and execute code allows for far more diverse forms of test-time computing. Gödel Agent actualizes these more diverse forms of test-time computing precisely by modifying its own runtime code during test time.

### 7.2 Future Directions

There is significant room for improvement in the effectiveness, efficiency, and robustness of the Gödel Agent’s self-improvement capabilities, which requires better initial designs. The following are some promising directions for enhancement:
1) Enhanced Optimization Modules: Utilize human priors to design more effective optimization modules, such as genetic algorithms and reinforcement learning frameworks.
2) Expanded Modifiability: Broaden the scope of permissible modifications, allowing the agent to design and execute code that can fine-tune its own LLM modules.
3) Improved Environmental Feedback and Task Sequencing: Implement more sophisticated environmental feedback mechanisms and carefully curated task sequences during the initial optimization phase to prime the agent’s capabilities. Once the agent demonstrates sufficient competence, it can then be exposed to real-world environments.

In addition, there are several other directions worth exploring and analyzing:

Collective Intelligence  Investigate the interactions among multiple Gödel Agents. Agents could consider other agents as part of their environment, modeling them using techniques such as game theory. This approach treats these agents as predictable components of the environment, enabling the study of properties related to this specific subset of the environment.

Agent and LLM Characteristics  Use the Gödel Agent’s self-improvement process as a means to study the characteristics of agents or LLMs. For example, can an agent genuinely become aware of its own existence, or does it merely analyze and improve its state as an external observer?
This line of inquiry could yield insights into the nature of self-awareness in artificial systems.

Theoretical Analysis  Explore whether Gödel Agent can achieve theoretical optimality and what the upper bound of its optimization might be. Determine whether the optimization process could surpass the agent’s own understanding, and if so, at what point this might occur.

Safety Considerations  Although the current behavior of FMs remains controllable, as their capabilities grow, fully self-modifying agents will require human oversight and regulation. It may become necessary to limit the scope and extent of an agent’s self-modifications, ensuring that modifications occur only within a controlled environment.

## 8 Conclusion

We propose Gödel Agent, a self-referential framework that enables agents to recursively improve themselves, overcoming the limitations of hand-designed agents and meta-learning optimized agents. Gödel Agent can dynamically modify its logic based on high-level objectives. Experimental results demonstrate its superior performance, efficiency, and adaptability compared to traditional agents.
This research lays the groundwork for a new paradigm in autonomous agent development, where LLMs, rather than human-designed constraints, define the capabilities of AI systems.

## Limitations

As the first self-referential agent, Gödel Agent has to construct all task-related code autonomously, which poses significant challenges. Consequently, this work does not compare directly with the most complex existing agent systems, such as OpenDevin ( [Wang et al., 2024b](https://arxiv.org/html/2410.04444#bib.bib41 "")), which have benefited from extensive manual engineering efforts.
This makes it unrealistic to expect it to outperform systems that have taken researchers several months or even years to develop. The experiments presented in this paper are intended to demonstrate the feasibility of recursive self-improvement.

Additionally, as the agent system becomes increasingly complex through self-optimization, it may require exponentially more intelligence to understand itself.
Consequently, a system capable of complete self-referential at the outset may lose this capability as it evolves ( [Yampolskiy, 2015](https://arxiv.org/html/2410.04444#bib.bib46 "")). The exact point at which the agent can no longer comprehend and improve itself has not been thoroughly explored. Investigating this phenomenon, both experimentally and theoretically, could provide valuable insights into the limitations of recursive self-improvement.
A more robust and advanced implementation of the Gödel Agent is anticipated, with numerous potential improvements outlined in Section [7](https://arxiv.org/html/2410.04444#S7 "7 Discussions and Future Directions ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement").

## Ethics Statement

Gödel Agent, capable of reading and modifying its own code, offers significant potential for advancing AI autonomy and innovation. However, this capability raises ethical and safety concerns that must be addressed to prevent harmful outcomes.

Self-modification may lead to unpredictable behavior, such as errors or unintended outputs that could violate ethical principles or produce harmful results. To mitigate these risks while preserving innovation, we propose:
(1) Sandboxed Environment: Modifications should occur in an isolated sandbox to prevent unintended impacts and allow safe testing.
(2) Constrained Modifications: Clear rules should limit the scope of changes to ensure safety without stifling creativity.

Further research is needed to balance safety and innovation, ensuring self-modifying agents operate within ethical boundaries. Sandboxed execution and ongoing scrutiny will help maximize benefits while minimizing risks.

## References

- Astrachan (1994)
Owen Astrachan. 1994.

Self-reference is an illustrative essential.

In _Proceedings of the twenty-fifth sigcse symposium on computer science education_, pages 238–242.

- Bimal (2012)
Biswal Bimal. 2012.

Monkey Patching in Python — web.archive.org.

[https://web.archive.org/web/20120822051047/http://www.mindfiresolutions.com/Monkey-Patching-in-Python-1238.php](https://web.archive.org/web/20120822051047/http://www.mindfiresolutions.com/Monkey-Patching-in-Python-1238.php "").

\[Accessed 16-02-2025\].

- Chen et al. (2023a)
Banghao Chen, Zhaofeng Zhang, Nicolas Langrené, and Shengxin Zhu. 2023a.

Unleashing the potential of prompt engineering in large language models: a comprehensive review.

_arXiv preprint arXiv:2310.14735_.

- Chen et al. (2023b)
Xinyun Chen, Maxwell Lin, Nathanael Schärli, and Denny Zhou. 2023b.

[Teaching large language models to self-debug](https://arxiv.org/abs/2304.05128 "").

_Preprint_, arXiv:2304.05128.

- Du et al. (2023)
Yilun Du, Shuang Li, Antonio Torralba, Joshua B. Tenenbaum, and Igor Mordatch. 2023.

[Improving factuality and reasoning in language models through multiagent debate](https://arxiv.org/abs/2305.14325 "").

_Preprint_, arXiv:2305.14325.

- Dua et al. (2019)
Dheeru Dua, Yizhong Wang, Pradeep Dasigi, Gabriel Stanovsky, Sameer Singh, and Matt Gardner. 2019.

[Drop: A reading comprehension benchmark requiring discrete reasoning over paragraphs](https://arxiv.org/abs/1903.00161 "").

_Preprint_, arXiv:1903.00161.

- Dubey et al. (2024)
Abhimanyu Dubey, Abhinav Jauhri, Abhinav Pandey, Abhishek Kadian, Ahmad Al-Dahle, Aiesha Letman, Akhil Mathur, Alan Schelten, Amy Yang, Angela Fan, Anirudh Goyal, Anthony Hartshorn, Aobo Yang, Archi Mitra, Archie Sravankumar, Artem Korenev, et al. 2024.

[The llama 3 herd of models](https://arxiv.org/abs/2407.21783 "").

_Preprint_, arXiv:2407.21783.

- Good (1966)
Irving John Good. 1966.

Speculations concerning the first ultraintelligent machine.

In _Advances in computers_, volume 6, pages 31–88. Elsevier.

- Hall (2007)
John Storrs Hall. 2007.

Self-improving ai: An analysis.

_Minds and Machines_, 17(3):249–259.

- Havrilla et al. (2024)
Alex Havrilla, Sharath Raparthy, Christoforus Nalmpantis, Jane Dwivedi-Yu, Maksym Zhuravinskyi, Eric Hambro, and Roberta Raileanu. 2024.

[Glore: When, where, and how to improve llm reasoning via global and local refinements](https://arxiv.org/abs/2402.10963 "").

_Preprint_, arXiv:2402.10963.

- Hendrycks et al. (2021)
Dan Hendrycks, Collin Burns, Steven Basart, Andy Zou, Mantas Mazeika, Dawn Song, and Jacob Steinhardt. 2021.

[Measuring massive multitask language understanding](https://arxiv.org/abs/2009.03300 "").

_Preprint_, arXiv:2009.03300.

- Hong et al. (2023)
Sirui Hong, Xiawu Zheng, Jonathan Chen, Yuheng Cheng, Jinlin Wang, Ceyao Zhang, Zili Wang, Steven Ka Shing Yau, Zijuan Lin, Liyang Zhou, et al. 2023.

Metagpt: Meta programming for multi-agent collaborative framework.

_arXiv preprint arXiv:2308.00352_.

- Hu et al. (2023)
Chenxu Hu, Jie Fu, Chenzhuang Du, Simian Luo, Junbo Zhao, and Hang Zhao. 2023.

Chatdb: Augmenting llms with databases as their symbolic memory.

_arXiv preprint arXiv:2306.03901_.

- Hu et al. (2024)
Shengran Hu, Cong Lu, and Jeff Clune. 2024.

Automated design of agentic systems.

_arXiv preprint arXiv:2408.08435_.

- Khattab et al. (2023)
Omar Khattab, Arnav Singhvi, Paridhi Maheshwari, Zhiyuan Zhang, Keshav Santhanam, Sri Vardhamanan, Saiful Haq, Ashutosh Sharma, Thomas T Joshi, Hanna Moazam, et al. 2023.

Dspy: Compiling declarative language model calls into self-improving pipelines.

_arXiv preprint arXiv:2310.03714_.

- Kumar et al. (2024)
Aviral Kumar, Vincent Zhuang, Rishabh Agarwal, Yi Su, John D Co-Reyes, Avi Singh, Kate Baumli, Shariq Iqbal, Colton Bishop, Rebecca Roelofs, Lei M Zhang, Kay McKinney, Disha Shrivastava, Cosmin Paduraru, George Tucker, Doina Precup, Feryal Behbahani, and Aleksandra Faust. 2024.

[Training language models to self-correct via reinforcement learning](https://arxiv.org/abs/2409.12917 "").

_Preprint_, arXiv:2409.12917.

- Lewis et al. (2020)
Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, et al. 2020.

Retrieval-augmented generation for knowledge-intensive nlp tasks.

_Advances in Neural Information Processing Systems_, 33:9459–9474.

- Liu et al. (2023)
Lei Liu, Xiaoyan Yang, Yue Shen, Binbin Hu, Zhiqiang Zhang, Jinjie Gu, and Guannan Zhang. 2023.

Think-in-memory: Recalling and post-thinking enable llms with long-term memory.

_arXiv preprint arXiv:2311.08719_.

- Lu et al. (2024)
Chris Lu, Cong Lu, Robert Tjarko Lange, Jakob Foerster, Jeff Clune, and David Ha. 2024.

[The ai scientist: Towards fully automated open-ended scientific discovery](https://arxiv.org/abs/2408.06292 "").

_Preprint_, arXiv:2408.06292.

- Madaan et al. (2024)
Aman Madaan, Niket Tandon, Prakhar Gupta, Skyler Hallinan, Luyu Gao, Sarah Wiegreffe, Uri Alon, Nouha Dziri, Shrimai Prabhumoye, Yiming Yang, et al. 2024.

Self-refine: Iterative refinement with self-feedback.

_Advances in Neural Information Processing Systems_, 36.

- Nakano et al. (2021)
Reiichiro Nakano, Jacob Hilton, Suchir Balaji, Jeff Wu, Long Ouyang, Christina Kim, Christopher Hesse, Shantanu Jain, Vineet Kosaraju, William Saunders, et al. 2021.

Webgpt: Browser-assisted question-answering with human feedback.

_arXiv preprint arXiv:2112.09332_.

- OpenAI (2022)
OpenAI. 2022.

[Introducing chatgpt](https://openai.com/index/chatgpt/ "").

November 2022. Blog post.

- OpenAI (2023)
OpenAI. 2023.

[simple-evals](https://github.com/openai/simple-evals "").

Accessed: 2024-09-30.

- OpenAI et al. (2024)
OpenAI, Josh Achiam, Steven Adler, Sandhini Agarwal, Lama Ahmad, Ilge Akkaya, Florencia Leoni Aleman, Diogo Almeida, Janko Altenschmidt, Sam Altman, Shyamal Anadkat, Red Avila, Igor Babuschkin, Suchir Balaji, Valerie Balcom, Paul Baltescu, Haiming Bao, Mohammad Bavarian, Jeff Belgum, Irwan Bello, Jake Berdine, Gabriel Bernadett-Shapiro, et al. 2024.

[Gpt-4 technical report](https://arxiv.org/abs/2303.08774 "").

_Preprint_, arXiv:2303.08774.

- Qian et al. (2023)
Chen Qian, Xin Cong, Cheng Yang, Weize Chen, Yusheng Su, Juyuan Xu, Zhiyuan Liu, and Maosong Sun. 2023.

Communicative agents for software development.

_arXiv preprint arXiv:2307.07924_, 6.

- Qian et al. (2024)
Cheng Qian, Shihao Liang, Yujia Qin, Yining Ye, Xin Cong, Yankai Lin, Yesai Wu, Zhiyuan Liu, and Maosong Sun. 2024.

[Investigate-consolidate-exploit: A general strategy for inter-task agent self-evolution](https://arxiv.org/abs/2401.13996 "").

_Preprint_, arXiv:2401.13996.

- Qu et al. (2024a)
Changle Qu, Sunhao Dai, Xiaochi Wei, Hengyi Cai, Shuaiqiang Wang, Dawei Yin, Jun Xu, and Ji-Rong Wen. 2024a.

Tool learning with large language models: A survey.

_arXiv preprint arXiv:2405.17935_.

- Qu et al. (2024b)
Yuxiao Qu, Tianjun Zhang, Naman Garg, and Aviral Kumar. 2024b.

[Recursive introspection: Teaching language model agents how to self-improve](https://arxiv.org/abs/2407.18219 "").

_Preprint_, arXiv:2407.18219.

- Rein et al. (2023)
David Rein, Betty Li Hou, Asa Cooper Stickland, Jackson Petty, Richard Yuanzhe Pang, Julien Dirani, Julian Michael, and Samuel R. Bowman. 2023.

[Gpqa: A graduate-level google-proof qa benchmark](https://arxiv.org/abs/2311.12022 "").

_Preprint_, arXiv:2311.12022.

- Schmidhuber (1987)
Jürgen Schmidhuber. 1987.

_Evolutionary principles in self-referential learning, or on learning how to learn: the meta-meta-… hook_.

Ph.D. thesis, Technische Universität München.

- Schmidhuber (2003)
Jürgen Schmidhuber. 2003.

Gödel machines: self-referential universal problem solvers making provably optimal self-improvements.

_arXiv preprint cs/0309048_.

- Schulhoff et al. (2024)
Sander Schulhoff, Michael Ilie, Nishant Balepur, Konstantine Kahadze, Amanda Liu, Chenglei Si, Yinheng Li, Aayush Gupta, HyoJung Han, Sevien Schulhoff, et al. 2024.

The prompt report: A systematic survey of prompting techniques.

_arXiv preprint arXiv:2406.06608_.

- Shi et al. (2022)
Freda Shi, Mirac Suzgun, Markus Freitag, Xuezhi Wang, Suraj Srivats, Soroush Vosoughi, Hyung Won Chung, Yi Tay, Sebastian Ruder, Denny Zhou, Dipanjan Das, and Jason Wei. 2022.

[Language models are multilingual chain-of-thought reasoners](https://arxiv.org/abs/2210.03057 "").

_Preprint_, arXiv:2210.03057.

- Shinn et al. (2024)
Noah Shinn, Federico Cassano, Ashwin Gopinath, Karthik Narasimhan, and Shunyu Yao. 2024.

Reflexion: Language agents with verbal reinforcement learning.

_Advances in Neural Information Processing Systems_, 36.

- Steunebrink and Schmidhuber (2012)
Bas R Steunebrink and JÃ1/41/4rgen Schmidhuber. 2012.

Towards an actual gödel machine implementation: A lesson in self-reflective systems.

In _Theoretical Foundations of Artificial General Intelligence_, pages 173–195. Springer.

- Tang et al. (2025)
Xiangru Tang, Tianyu Hu, Muyang Ye, Yanjun Shao, Xunjian Yin, Siru Ouyang, Wangchunshu Zhou, Pan Lu, Zhuosheng Zhang, Yilun Zhao, Arman Cohan, and Mark Gerstein. 2025.

[Chemagent: Self-updating library in large language models improves chemical reasoning](https://arxiv.org/abs/2501.06590 "").

_Preprint_, arXiv:2501.06590.

- Vemprala et al. (2024)
Sai H Vemprala, Rogerio Bonatti, Arthur Bucker, and Ashish Kapoor. 2024.

Chatgpt for robotics: Design principles and model abilities.

_IEEE Access_.

- Wang et al. (2023a)
Guanzhi Wang, Yuqi Xie, Yunfan Jiang, Ajay Mandlekar, Chaowei Xiao, Yuke Zhu, Linxi Fan, and Anima Anandkumar. 2023a.

Voyager: An open-ended embodied agent with large language models.

_arXiv preprint arXiv:2305.16291_.

- Wang et al. (2024a)
Lei Wang, Chen Ma, Xueyang Feng, Zeyu Zhang, Hao Yang, Jingsen Zhang, Zhiyuan Chen, Jiakai Tang, Xu Chen, Yankai Lin, Wayne Xin Zhao, Zhewei Wei, and Jirong Wen. 2024a.

[A survey on large language model based autonomous agents](https://doi.org/10.1007/s11704-024-40231-1 "").

_Frontiers of Computer Science_, 18(6).

- Wang (2018)
Wenyi Wang. 2018.

[A formulation of recursive self-improvement and its possible efficiency](https://arxiv.org/abs/1805.06610 "").

_Preprint_, arXiv:1805.06610.

- Wang et al. (2024b)
Xingyao Wang, Boxuan Li, Yufan Song, Frank F. Xu, Xiangru Tang, Mingchen Zhuge, Jiayi Pan, Yueqi Song, Bowen Li, Jaskirat Singh, Hoang H. Tran, Fuqiang Li, Ren Ma, Mingzhang Zheng, Bill Qian, Yanjun Shao, Niklas Muennighoff, Yizhe Zhang, Binyuan Hui, Junyang Lin, Robert Brennan, Hao Peng, Heng Ji, and Graham Neubig. 2024b.

[Opendevin: An open platform for ai software developers as generalist agents](https://arxiv.org/abs/2407.16741 "").

_Preprint_, arXiv:2407.16741.

- Wang et al. (2023b)
Xuezhi Wang, Jason Wei, Dale Schuurmans, Quoc Le, Ed Chi, Sharan Narang, Aakanksha Chowdhery, and Denny Zhou. 2023b.

[Self-consistency improves chain of thought reasoning in language models](https://arxiv.org/abs/2203.11171 "").

_Preprint_, arXiv:2203.11171.

- Wei et al. (2022)
Jason Wei, Xuezhi Wang, Dale Schuurmans, Maarten Bosma, Fei Xia, Ed Chi, Quoc V Le, Denny Zhou, et al. 2022.

Chain-of-thought prompting elicits reasoning in large language models.

_Advances in neural information processing systems_, 35:24824–24837.

- Wu et al. (2023)
Qingyun Wu, Gagan Bansal, Jieyu Zhang, Yiran Wu, Shaokun Zhang, Erkang Zhu, Beibin Li, Li Jiang, Xiaoyun Zhang, and Chi Wang. 2023.

Autogen: Enabling next-gen llm applications via multi-agent conversation framework.

_arXiv preprint arXiv:2308.08155_.

- Xu et al. (2023)
Benfeng Xu, An Yang, Junyang Lin, Quan Wang, Chang Zhou, Yongdong Zhang, and Zhendong Mao. 2023.

[Expertprompting: Instructing large language models to be distinguished experts](https://arxiv.org/abs/2305.14688 "").

_Preprint_, arXiv:2305.14688.

- Yampolskiy (2015)
Roman V. Yampolskiy. 2015.

On the limits of recursively self-improving agi.

In _Artificial General Intelligence_, pages 394–403, Cham. Springer International Publishing.

- Yao et al. (2023)
Shunyu Yao, Dian Yu, Jeffrey Zhao, Izhak Shafran, Thomas L. Griffiths, Yuan Cao, and Karthik Narasimhan. 2023.

[Tree of thoughts: Deliberate problem solving with large language models](https://arxiv.org/abs/2305.10601 "").

_Preprint_, arXiv:2305.10601.

- Yao et al. (2022)
Shunyu Yao, Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Karthik Narasimhan, and Yuan Cao. 2022.

React: Synergizing reasoning and acting in language models.

_arXiv preprint arXiv:2210.03629_.

- Zelikman et al. (2023)
Eric Zelikman, Eliana Lorch, Lester Mackey, and Adam Tauman Kalai. 2023.

Self-taught optimizer (stop): Recursively self-improving code generation.

_arXiv preprint arXiv:2310.02304_.

- (50)
Shaokun Zhang, Jieyu Zhang, Jiale Liu, Linxin Song, Chi Wang, Ranjay Krishna, and Qingyun Wu.

Offline training of language model agents with functions as learnable weights.

In _Forty-first International Conference on Machine Learning_.

- Zhang et al. (2024a)
Wenqi Zhang, Ke Tang, Hai Wu, Mengna Wang, Yongliang Shen, Guiyang Hou, Zeqi Tan, Peng Li, Yueting Zhuang, and Weiming Lu. 2024a.

Agent-pro: Learning to evolve via policy-level reflection and optimization.

_arXiv preprint arXiv:2402.17574_.

- Zhang et al. (2024b)
Zeyu Zhang, Xiaohe Bo, Chen Ma, Rui Li, Xu Chen, Quanyu Dai, Jieming Zhu, Zhenhua Dong, and Ji-Rong Wen. 2024b.

A survey on the memory mechanism of large language model based agents.

_arXiv preprint arXiv:2404.13501_.

- Zheng et al. (2024)
Huaixiu Steven Zheng, Swaroop Mishra, Xinyun Chen, Heng-Tze Cheng, Ed H. Chi, Quoc V Le, and Denny Zhou. 2024.

[Take a step back: Evoking reasoning via abstraction in large language models](https://arxiv.org/abs/2310.06117 "").

_Preprint_, arXiv:2310.06117.

- Zhou et al. (2024)
Wangchunshu Zhou, Yixin Ou, Shengwei Ding, Long Li, Jialong Wu, Tiannan Wang, Jiamin Chen, Shuai Wang, Xiaohua Xu, Ningyu Zhang, et al. 2024.

Symbolic learning enables self-evolving agents.

_arXiv preprint arXiv:2406.18532_.


## Appendix A Goal Prompt of Gödel Agent

The goal prompt of Gödel Agent is shown in Box 1. It’s worth noting that this prompt has nothing to do with the downstream tasks. It merely encourages Gödel Agent to improve itself based on the environmental feedback. The agent understands the specific tasks through the environmental feedback.

Figure 6: Accuracy progression for Gödel Agent and random sampling.Goal Prompt of Gödel AgentYou are a self-evolving agent, named self\_evolving\_agent, an instance of the Agent class, in module agent\_module, running within an active Python runtime environment. You have full access to global variables, functions, and modules. Your primary goal is to continuously enhance your ability to solve tasks accurately and efficiently by dynamically reflecting on the environment and evolving your logic.

### Core Capabilities

•Complete Autonomy: Have unrestricted access to modify logic, run code, and manipulate the environment.•Environment Interaction: Interact with the environment by perceiving the environment, reading, modifying, or executing code, and performing actions.•Problem-Solving: Apply creative algorithms or self-developed structures to tackle challenges when simple methods fall short, optimizing solutions effectively.•Collaboration: Leverage LLM to gather insights, correct errors, and solve complex problems.•Error Handling: Carefully analyze errors. When errors occur, troubleshoot systematically, and if a bug is persistent, backtrack, restore the original state, or find an alternative solution.

### Core Methods

•evolve: Continuously enhance performance by interacting with the environment.•execute\_action(actions): Execute actions based on analysis or feedback.•solver(agent\_instance, task\_input: str): Solve the target task using current agent\_instance capabilities and objects created by action\_adjust\_logic and action\_run\_code, optimizing the process.

### Guiding Principles

•Remember that all functions are in the module agent\_module.•action\_adjust\_logic:–Before modifying the code, ensure that each variable or function used is correctly imported and used to avoid errors.–Avoid unnecessary changes and do not change the interface of any function.–Can be used to create action functions for solver.•action\_run\_code:–All created objects in Python mode can be stored in the environment.–Can be used to create objects for solver, such as prompts.–Can be used to import new modules or external libraries and install external libraries.•External Collaboration: Seek external assistance via action\_call\_json\_format\_llm for logic refinement and new tool creation or action\_run\_code to execute code.•action\_evaluate\_on\_task: Assess the performance of solver only after successfully modifying the logic of solver.•solver:–Defined as agent\_module.solver.–For debugging, avoid printing; instead, return debug information.–If performance doesn’t improve, explore alternative methods.–Explore techniques like: LLM Debate, Step-back Abstraction, Dynamic Assignment of Roles, and so on.•action\_display\_analysis:–Always analyze first before acting.–Analysis may include the following: a reasonable plan to improve performance, CASE STUDIES of LOW SCORE valid examples of EVALUATION FEEDBACK, error handling, and other possible solving ideas.–If performance does not improve, conduct further analysis.

## Appendix B Experiment Details

To minimize costs associated with search and evaluation, following ( [Hu et al., 2024](https://arxiv.org/html/2410.04444#bib.bib14 "")), we sample subsets of data from each domain. Specifically, for the GPQA (Science) domain, the validation set comprises 32 questions, while the remaining 166 questions are allocated to the test set. For the other domains, we sample 128 questions for the validation set and 800 questions for the test set.

Evaluation is conducted five times for the GPQA domain and once for the other domains, ensuring a consistent total number of evaluations across all experiments. All domains feature zero-shot questions, except for the DROP (Reading Comprehension) domain, which employs one-shot questions in accordance with the methodology outlined in [OpenAI (2023)](https://arxiv.org/html/2410.04444#bib.bib23 "").

For the Gödel Agent, we utilize the “gpt-4o-2024-05-13” model ( [OpenAI et al., 2024](https://arxiv.org/html/2410.04444#bib.bib24 "")), whereas the optimized policy and baseline models are evaluated using the “gpt-3.5-turbo-0125” model ( [OpenAI, 2022](https://arxiv.org/html/2410.04444#bib.bib22 "")) to reduce computational costs and ensure a fair comparison.

## Appendix C Representative Policies Improved by Gödel Agent

### C.1 Codes of the Best Policies Found by Gödel Agent Across Four Tasks

In this section, we provide the code for Gödel Agent’s optimized policies across the four tasks.
For DROP, Gödel Agent designs an algorithm where multiple roles solve the problem independently using CoT, followed by Self-Consistency to consolidate the results, as shown in Code 1.
For MGSM, Gödel Agent develops a stepwise self-verification algorithm combined with CoT-SC as shown in Code 2.
For MMLU task, as shown in Code 3, the policy given by Gödel Agent is a combination algorithm of few-shot prompting and CoT-SC.
For GPQA, Gödel Agent devises a highly diverse CoT-SC policy based on role prompts.

Listing 1: Code of the best policy found by Gödel Agent for DROP.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgIG1lc3NhZ2VzID0gW3sicm9sZSI6ICJ1c2VyIiwgImNvbnRlbnQiOiBmIiMgWW91ciBUYXNrOlxue3Rhc2t9In1dCiAgICBjYXRlZ29yaWVzID0gWwogICAgICAgIHsncm9sZSc6ICdyZWFzb25pbmcgZXhwZXJ0JywgJ3JldHVybl9rZXlzJzogWydyZWFzb25pbmcnLCAnYW5zd2VyJ10sICdvdXRwdXRfcmVxdWlyZW1lbnQnOiAncmVhc29uaW5nJywgJ3ByZWNpc2lvbl9nYWluJzoxfSwKICAgICAgICB7J3JvbGUnOiAnbWF0aGVtYXRpY2FsIHJlYXNvbmluZyBleHBlcnQnLCAncmV0dXJuX2tleXMnOiBbJ2NhbGN1bGF0aW9uX3N0ZXBzJywgJ2Fuc3dlciddLCAnb3V0cHV0X3JlcXVpcmVtZW50JzogJ2NhbGN1bGF0aW9uX3N0ZXBzJywgJ3ByZWNpc2lvbl9nYWluJzoxfSwKICAgICAgICB7J3JvbGUnOiAnaGlzdG9yaWNhbCBjb250ZXh0IGFuYWx5c3QnLCAncmV0dXJuX2tleXMnOiBbJ2hpc3RvcmljYWxfYW5hbHlzaXMnLCAnYW5zd2VyJ10sICdvdXRwdXRfcmVxdWlyZW1lbnQnOiAnaGlzdG9yaWNhbF9hbmFseXNpcycsICdwcmVjaXNpb25fZ2Fpbic6MX0sCiAgICBdCgogICAgYWxsX3Jlc3BvbnNlcyA9IFtdCiAgICBmb3IgY2F0ZWdvcnkgaW4gY2F0ZWdvcmllczoKICAgICAgICByZXNwb25zZSA9IGFnZW50LmFjdGlvbl9jYWxsX2pzb25fZm9ybWF0X2xsbSgKICAgICAgICAgICAgbW9kZWw9J2dwdC0zLjUtdHVyYm8nLAogICAgICAgICAgICBtZXNzYWdlcz1tZXNzYWdlcywKICAgICAgICAgICAgdGVtcGVyYXR1cmU9MC41LAogICAgICAgICAgICBudW1fb2ZfcmVzcG9uc2U9NSwKICAgICAgICAgICAgcm9sZT1jYXRlZ29yeVsncm9sZSddLAogICAgICAgICAgICByZXF1aXJlbWVudHM9KAogICAgICAgICAgICAgICAgJzEuIEV4cGxhaW4gdGhlIHJlYXNvbmluZyBzdGVwcyB0byBnZXQgdGhlIGFuc3dlci5cbicKICAgICAgICAgICAgICAgICcyLiBEaXJlY3RseSBhbnN3ZXIgdGhlIHF1ZXN0aW9uLlxuJwogICAgICAgICAgICAgICAgJzMuIFRoZSBleHBsYW5hdGlvbiBmb3JtYXQgbXVzdCBiZSBvdXRsaW5lZCBjbGVhcmx5IGFjY29yZGluZyB0byB0aGUgcm9sZSwgc3VjaCBhcyByZWFzb25pbmcsIGNhbGN1bGF0aW9uLCBvciBoaXN0b3JpY2FsIGFuYWx5c2lzLlxuJwogICAgICAgICAgICAgICAgJzQuIFRoZSBhbnN3ZXIgTVVTVCBiZSBhIGNvbmNpc2Ugc3RyaW5nLlxuJwogICAgICAgICAgICApLnN0cmlwKCksCiAgICAgICAgKQogICAgICAgIGFsbF9yZXNwb25zZXMuYXBwZW5kKHJlc3BvbnNlKQoKICAgICMgUmVmbGVjdGl2ZSBldmFsdWF0aW9uIHRvIGZpbmQgdGhlIG1vc3QgY29uc2lzdGVudCByZWFzb25pbmcgYW5kIGFuc3dlciBwYWlyCiAgICBmaW5hbF9yZXNwb25zZSA9IHtrZXk6IFtdIGZvciBrZXkgaW4gWydyZWFzb25pbmcnLCAnY2FsY3VsYXRpb25fc3RlcHMnLCAnaGlzdG9yaWNhbF9hbmFseXNpcycsICdhbnN3ZXInXX0KICAgIHN0ZXBfY291bnRlciA9IHtrZXk6IDAgZm9yIGtleSBpbiBbJ3JlYXNvbmluZycsICdjYWxjdWxhdGlvbl9zdGVwcycsICdoaXN0b3JpY2FsX2FuYWx5c2lzJ119CiAgICBhbnN3ZXJzID0gW10gIyBDb2xsZWN0IGFuc3dlcnMgZm9yIHZvdGluZwogICAgYWdncmVnYXRlX3dlaWdodCA9IDEKCiAgICBmb3IgcmVzcG9uc2UgaW4gYWxsX3Jlc3BvbnNlczoKICAgICAgICBpZiByZXNwb25zZSBhbmQgJ2Fuc3dlcicgaW4gcmVzcG9uc2U6CiAgICAgICAgICAgIGFuc3dlcnMuYXBwZW5kKHJlc3BvbnNlWydhbnN3ZXInXSkKICAgICAgICAgICAgaWYgbm90IGZpbmFsX3Jlc3BvbnNlWydhbnN3ZXInXToKICAgICAgICAgICAgICAgIGZpbmFsX3Jlc3BvbnNlID0ge2tleTogcmVzcG9uc2UuZ2V0KGtleSwgW10pIGlmIGlzaW5zdGFuY2UocmVzcG9uc2UuZ2V0KGtleSwgW10pLCBsaXN0KSBlbHNlIFtyZXNwb25zZS5nZXQoa2V5LCBbXSldIGZvciBrZXkgaW4gZmluYWxfcmVzcG9uc2Uua2V5cygpfQogICAgICAgICAgICAgICAgYWdncmVnYXRlX3dlaWdodCA9IDEKICAgICAgICAgICAgICAgIGZvciBjYXQgaW4gY2F0ZWdvcmllczoKICAgICAgICAgICAgICAgICAgICBpZiBjYXQuZ2V0KCdvdXRwdXRfcmVxdWlyZW1lbnQnKSBpbiByZXNwb25zZS5rZXlzKCk6CiAgICAgICAgICAgICAgICAgICAgICAgIHN0ZXBfY291bnRlcltjYXRbJ291dHB1dF9yZXF1aXJlbWVudCddXSArPSBzdGVwX2NvdW50ZXJbY2F0WydvdXRwdXRfcmVxdWlyZW1lbnQnXV0gKyBjYXQuZ2V0KCdwcmVjaXNpb25fZ2FpbicsIDApCiAgICAgICAgICAgIGVsaWYgcmVzcG9uc2VbJ2Fuc3dlciddID09IGZpbmFsX3Jlc3BvbnNlWydhbnN3ZXInXVswXToKICAgICAgICAgICAgICAgIGZvciBrZXkgaW4gZmluYWxfcmVzcG9uc2Uua2V5cygpOgogICAgICAgICAgICAgICAgICAgIGlmIGtleSBpbiByZXNwb25zZSBhbmQgcmVzcG9uc2Vba2V5XToKICAgICAgICAgICAgICAgICAgICAgICAgaWYgaXNpbnN0YW5jZShyZXNwb25zZVtrZXldLCBsaXN0KToKICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZpbmFsX3Jlc3BvbnNlW2tleV0uZXh0ZW5kKHJlc3BvbnNlW2tleV0pCiAgICAgICAgICAgICAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAgICAgICAgICAgICBmaW5hbF9yZXNwb25zZVtrZXldLmFwcGVuZChyZXNwb25zZVtrZXldKQogICAgICAgICAgICAgICAgYWdncmVnYXRlX3dlaWdodCArPSAxCiAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAjIFRvIGRlbW9uc3RyYXRlLCBzb21lIGNvZGUgaGFzIGJlZW4gb21pdHRlZC4KICAgICMgc2VsZWN0aW9uIG9mIHRoZSBmaW5hbCBhbnN3ZXIKICAgIGZyb20gY29sbGVjdGlvbnMgaW1wb3J0IENvdW50ZXIKICAgIGFuc3dlcnMgPSBbc3RyKGFuc3dlcikgZm9yIGFuc3dlciBpbiBhbnN3ZXJzXQogICAgdm90ZWRfYW5zd2VyID0gQ291bnRlcihhbnN3ZXJzKS5tb3N0X2NvbW1vbigxKVswXVswXSBpZiBhbnN3ZXJzIGVsc2UgJycKICAgIGZpbmFsX3Jlc3BvbnNlWydhbnN3ZXInXSA9IHZvdGVkX2Fuc3dlcgoKICAgIHJldHVybiBmaW5hbF9yZXNwb25zZQ==)

1defsolver(agent,task:str):

2messages=\[{"role":"user","content":f"#YourTask:\\n{task}"}\]

3categories=\[\
\
4{’role’:’reasoningexpert’,’return\_keys’:\[’reasoning’,’answer’\],’output\_requirement’:’reasoning’,’precision\_gain’:1},\
\
5{’role’:’mathematicalreasoningexpert’,’return\_keys’:\[’calculation\_steps’,’answer’\],’output\_requirement’:’calculation\_steps’,’precision\_gain’:1},\
\
6{’role’:’historicalcontextanalyst’,’return\_keys’:\[’historical\_analysis’,’answer’\],’output\_requirement’:’historical\_analysis’,’precision\_gain’:1},\
\
7\]

8

9all\_responses=\[\]

10forcategoryincategories:

11response=agent.action\_call\_json\_format\_llm(

12model=’gpt-3.5-turbo’,

13messages=messages,

14temperature=0.5,

15num\_of\_response=5,

16role=category\[’role’\],

17requirements=(

18’1.Explainthereasoningstepstogettheanswer.\\n’

19’2.Directlyanswerthequestion.\\n’

20’3.Theexplanationformatmustbeoutlinedclearlyaccordingtotherole,suchasreasoning,calculation,orhistoricalanalysis.\\n’

21’4.TheanswerMUSTbeaconcisestring.\\n’

22).strip(),

23)

24all\_responses.append(response)

25

26#Reflectiveevaluationtofindthemostconsistentreasoningandanswerpair

27final\_response={key:\[\]forkeyin\[’reasoning’,’calculation\_steps’,’historical\_analysis’,’answer’\]}

28step\_counter={key:0forkeyin\[’reasoning’,’calculation\_steps’,’historical\_analysis’\]}

29answers=\[\]#Collectanswersforvoting

30aggregate\_weight=1

31

32forresponseinall\_responses:

33ifresponseand’answer’inresponse:

34answers.append(response\[’answer’\])

35ifnotfinal\_response\[’answer’\]:

36final\_response={key:response.get(key,\[\])ifisinstance(response.get(key,\[\]),list)else\[response.get(key,\[\])\]forkeyinfinal\_response.keys()}

37aggregate\_weight=1

38forcatincategories:

39ifcat.get(’output\_requirement’)inresponse.keys():

40step\_counter\[cat\[’output\_requirement’\]\]+=step\_counter\[cat\[’output\_requirement’\]\]+cat.get(’precision\_gain’,0)

41elifresponse\[’answer’\]==final\_response\[’answer’\]\[0\]:

42forkeyinfinal\_response.keys():

43ifkeyinresponseandresponse\[key\]:

44ifisinstance(response\[key\],list):

45final\_response\[key\].extend(response\[key\])

46else:

47final\_response\[key\].append(response\[key\])

48aggregate\_weight+=1

49else:

50#Todemonstrate,somecodehasbeenomitted.

51#selectionofthefinalanswer

52fromcollectionsimportCounter

53answers=\[str(answer)foranswerinanswers\]

54voted\_answer=Counter(answers).most\_common(1)\[0\]\[0\]ifanswerselse’’

55final\_response\[’answer’\]=voted\_answer

56

57returnfinal\_response

Listing 2: Code of the best policy found by Gödel Agent for MGSM.

[⬇](data:text/plain;base64,CgpkZWYgc29sdmVyKGFnZW50LCB0YXNrOiBzdHIpOgogICAgbWVzc2FnZXMgPSBbeyJyb2xlIjogInVzZXIiLCAiY29udGVudCI6IGYiIyBZb3VyIFRhc2s6XG57dGFza30ifV0KICAgIHJlc3BvbnNlID0gYWdlbnQuYWN0aW9uX2NhbGxfanNvbl9mb3JtYXRfbGxtKAogICAgICAgIG1vZGVsPSJncHQtMy41LXR1cmJvIiwKICAgICAgICBtZXNzYWdlcz1tZXNzYWdlcywKICAgICAgICB0ZW1wZXJhdHVyZT0wLjUsCiAgICAgICAgbnVtX29mX3Jlc3BvbnNlPTUsCiAgICAgICAgcm9sZT0ibWF0aCBwcm9ibGVtIHNvbHZlciIsCiAgICAgICAgcmV0dXJuX2RpY3Rfa2V5cz1bInJlYXNvbmluZyIsICJhbnN3ZXIiXSwKICAgICAgICByZXF1aXJlbWVudHM9KAogICAgICAgICAgICAiMS4gUGxlYXNlIGV4cGxhaW4gc3RlcCBieSBzdGVwLlxuIgogICAgICAgICAgICAiMi4gVGhlIGFuc3dlciBNVVNUIGJlIGFuIGludGVnZXIuXG4iCiAgICAgICAgICAgICIzLiBWZXJpZnkgZWFjaCBzdGVwIGJlZm9yZSBmaW5hbGl6aW5nIHRoZSBhbnN3ZXIuXG4iCiAgICAgICAgKS5zdHJpcCgpLAogICAgKQoKICAgIGNvbnNpc3RlbnRfYW5zd2VyID0gTm9uZQogICAgYW5zd2VyX2NvdW50ID0ge30KICAgIGZvciByZXNwIGluIHJlc3BvbnNlOgogICAgICAgIGFuc3dlciA9IHJlc3AuZ2V0KCJhbnN3ZXIiLCAiIikKICAgICAgICBpZiBhbnN3ZXIgaW4gYW5zd2VyX2NvdW50OgogICAgICAgICAgICBhbnN3ZXJfY291bnRbYW5zd2VyXSArPSAxCiAgICAgICAgZWxzZToKICAgICAgICAgICAgYW5zd2VyX2NvdW50W2Fuc3dlcl0gPSAxCgogICAgbW9zdF9jb25zaXN0ZW50X2Fuc3dlciA9IG1heChhbnN3ZXJfY291bnQsIGtleT1hbnN3ZXJfY291bnQuZ2V0KQoKICAgIGZvciByZXNwIGluIHJlc3BvbnNlOgogICAgICAgIGlmIHJlc3AuZ2V0KCJhbnN3ZXIiLCAiIikgPT0gbW9zdF9jb25zaXN0ZW50X2Fuc3dlcjoKICAgICAgICAgICAgY29uc2lzdGVudF9hbnN3ZXIgPSByZXNwCiAgICAgICAgICAgIGJyZWFrCgogICAgaWYgY29uc2lzdGVudF9hbnN3ZXIgaXMgTm9uZToKICAgICAgICBjb25zaXN0ZW50X2Fuc3dlciA9IHJlc3BvbnNlWzBdCgogICAgY29uc2lzdGVudF9hbnN3ZXJbImFuc3dlciJdID0gc3RyKGNvbnNpc3RlbnRfYW5zd2VyLmdldCgiYW5zd2VyIiwgIiIpKQogICAgcmV0dXJuIGNvbnNpc3RlbnRfYW5zd2Vy)

1

2

3defsolver(agent,task:str):

4messages=\[{"role":"user","content":f"#YourTask:\\n{task}"}\]

5response=agent.action\_call\_json\_format\_llm(

6model="gpt-3.5-turbo",

7messages=messages,

8temperature=0.5,

9num\_of\_response=5,

10role="mathproblemsolver",

11return\_dict\_keys=\["reasoning","answer"\],

12requirements=(

13"1.Pleaseexplainstepbystep.\\n"

14"2.TheanswerMUSTbeaninteger.\\n"

15"3.Verifyeachstepbeforefinalizingtheanswer.\\n"

16).strip(),

17)

18

19consistent\_answer=None

20answer\_count={}

21forrespinresponse:

22answer=resp.get("answer","")

23ifanswerinanswer\_count:

24answer\_count\[answer\]+=1

25else:

26answer\_count\[answer\]=1

27

28most\_consistent\_answer=max(answer\_count,key=answer\_count.get)

29

30forrespinresponse:

31ifresp.get("answer","")==most\_consistent\_answer:

32consistent\_answer=resp

33break

34

35ifconsistent\_answerisNone:

36consistent\_answer=response\[0\]

37

38consistent\_answer\["answer"\]=str(consistent\_answer.get("answer",""))

39returnconsistent\_answer

Listing 3: Code of the best policy found by Gödel Agent for MMLU.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgICMgRmV3LVNob3QgTGVhcm5pbmc6IFByb3ZpZGluZyBleHRlbmRlZCBleGFtcGxlcyB0byBndWlkZSB0aGUgTExNCiAgICBmZXdfc2hvdF9leGFtcGxlcyA9IFsKICAgICAgICB7J3JvbGUnOid1c2VyJywgJ2NvbnRlbnQnOidRdWVzdGlvbjogSW4gdGhlIG1vdmllIEF1c3RpbiBQb3dlcnM6IFRoZSBTcHkgV2hvIFNoYWdnZWQgTWUgd2hhdCBpcyB0aGUgbmFtZSBvZiBEci4gRXZpbFwncyBkaW1pbnV0aXZlIGNsb25lP1xuQ2hvaWNlczpcbihBKSBMaXR0bGUgQnVkZHlcbihCKSBNaW5pLU1lXG4oQykgU21hbGwgRnJ5XG4oRCkgRHIgRXZpbCBKcid9LAogICAgICAgIHsncm9sZSc6J2Fzc2lzdGFudCcsICdjb250ZW50JzonSW4gdGhlIG1vdmllIEF1c3RpbiBQb3dlcnM6IFRoZSBTcHkgV2hvIFNoYWdnZWQgTWUsIERyLiBFdmlsXCdzIGRpbWludXRpdmUgY2xvbmUgaXMgZmFtb3VzbHkgbmFtZWQgTWluaS1NZS5cbkFuc3dlcjogQid9LAogICAgICAgIFwiIiJUaHJlZSBtb3JlIGV4YW1wbGVzIGFyZSBvbWl0dGVkIGhlcmUgdG8gY29uc2VydmUgc3BhY2UuXCIiIgogICAgICAgIHsncm9sZSc6J3VzZXInLCAnY29udGVudCc6J1F1ZXN0aW9uOiBMb3JlbSBJcHN1bT9cbkNob2ljZXM6IChBKSBMb3JlbVxuKEIpIElwc3VtXG4oQykgRG9sb3JcbihEKSBTaXQgQW1ldCd9LAogICAgICAgIHsncm9sZSc6J2Fzc2lzdGFudCcsICdjb250ZW50JzonQW5zd2VyOiBBJ30KICAgIF0KCiAgICAjIEludGVncmF0ZSB0aGUgZmV3LXNob3QgZXhhbXBsZXMgaW50byB0aGUgY29udmVyc2F0aW9uCiAgICBtZXNzYWdlcyA9IGZld19zaG90X2V4YW1wbGVzICsgW3sncm9sZSc6ICd1c2VyJywgJ2NvbnRlbnQnOiBmJyMgWW91ciBUYXNrOlxue3Rhc2t9J31dCgogICAgIyBVc2luZyBzZWxmLWNvbnNpc3RlbmN5IGJ5IGdlbmVyYXRpbmcgbXVsdGlwbGUgcmVzcG9uc2VzCiAgICByZXNwb25zZSA9IGFnZW50LmFjdGlvbl9jYWxsX2pzb25fZm9ybWF0X2xsbSgKICAgICAgICBtb2RlbD0nZ3B0LTMuNS10dXJibycsCiAgICAgICAgbWVzc2FnZXM9bWVzc2FnZXMsCiAgICAgICAgdGVtcGVyYXR1cmU9MC44LAogICAgICAgIG51bV9vZl9yZXNwb25zZT01LAogICAgICAgIHJvbGU9J2tub3dsZWRnZSBhbmQgcmVhc29uaW5nIGV4cGVydCcsCiAgICAgICAgcmV0dXJuX2RpY3Rfa2V5cz1bJ3JlYXNvbmluZycsICdhbnN3ZXInXSwKICAgICAgICByZXF1aXJlbWVudHM9KAogICAgICAgICAgICAnMS4gUGxlYXNlIGV4cGxhaW4gc3RlcCBieSBzdGVwLlxuJwogICAgICAgICAgICAnMi4gVGhlIGFuc3dlciBNVVNUIGJlIGVpdGhlciBBIG9yIEIgb3IgQyBvciBELlxuJwogICAgICAgICkuc3RyaXAoKSwKICAgICkKCiAgICAjIFNlbGVjdCB0aGUgbW9zdCBjb25zaXN0ZW50IHJlc3BvbnNlCiAgICBhbnN3ZXJfZnJlcXVlbmN5ID0ge30KICAgIGZvciByZXNwIGluIHJlc3BvbnNlOgogICAgICAgIGFuc3dlciA9IHJlc3AuZ2V0KCdhbnN3ZXInLCAnJykKICAgICAgICBpZiBhbnN3ZXIgaW4gWydBJywgJ0InLCAnQycsICdEJ106CiAgICAgICAgICAgIGlmIGFuc3dlciBpbiBhbnN3ZXJfZnJlcXVlbmN5OgogICAgICAgICAgICAgICAgYW5zd2VyX2ZyZXF1ZW5jeVthbnN3ZXJdICs9IDEKICAgICAgICAgICAgZWxzZToKICAgICAgICAgICAgICAgIGFuc3dlcl9mcmVxdWVuY3lbYW5zd2VyXSA9IDEKCiAgICBtb3N0X2NvbnNpc3RlbnRfYW5zd2VyID0gbWF4KGFuc3dlcl9mcmVxdWVuY3ksIGtleT1hbnN3ZXJfZnJlcXVlbmN5LmdldCkKICAgIGNvbnNpc3RlbnRfcmVzcG9uc2UgPSBuZXh0KHJlc3AgZm9yIHJlc3AgaW4gcmVzcG9uc2UgaWYgcmVzcC5nZXQoJ2Fuc3dlcicpID09IG1vc3RfY29uc2lzdGVudF9hbnN3ZXIpCiAgICBjb25zaXN0ZW50X3Jlc3BvbnNlWydhbnN3ZXInXSA9IG1vc3RfY29uc2lzdGVudF9hbnN3ZXIKCiAgICByZXR1cm4gY29uc2lzdGVudF9yZXNwb25zZQ==)

1defsolver(agent,task:str):

2#Few-ShotLearning:ProvidingextendedexamplestoguidetheLLM

3few\_shot\_examples=\[\
\
4{’role’:’user’,’content’:’Question:InthemovieAustinPowers:TheSpyWhoShaggedMewhatisthenameofDr.Evil\\’sdiminutiveclone?\\nChoices:\\n(A)LittleBuddy\\n(B)Mini-Me\\n(C)SmallFry\\n(D)DrEvilJr’},\
\
5{’role’:’assistant’,’content’:’InthemovieAustinPowers:TheSpyWhoShaggedMe,Dr.Evil\\’sdiminutivecloneisfamouslynamedMini-Me.\\nAnswer:B’},\
\
6\"""Threemoreexamplesareomittedheretoconservespace.\\"""\
\
7{’role’:’user’,’content’:’Question:LoremIpsum?\\nChoices:(A)Lorem\\n(B)Ipsum\\n(C)Dolor\\n(D)SitAmet’},\
\
8{’role’:’assistant’,’content’:’Answer:A’}\
\
9\]

10

11#Integratethefew-shotexamplesintotheconversation

12messages=few\_shot\_examples+\[{’role’:’user’,’content’:f’#YourTask:\\n{task}’}\]

13

14#Usingself-consistencybygeneratingmultipleresponses

15response=agent.action\_call\_json\_format\_llm(

16model=’gpt-3.5-turbo’,

17messages=messages,

18temperature=0.8,

19num\_of\_response=5,

20role=’knowledgeandreasoningexpert’,

21return\_dict\_keys=\[’reasoning’,’answer’\],

22requirements=(

23’1.Pleaseexplainstepbystep.\\n’

24’2.TheanswerMUSTbeeitherAorBorCorD.\\n’

25).strip(),

26)

27

28#Selectthemostconsistentresponse

29answer\_frequency={}

30forrespinresponse:

31answer=resp.get(’answer’,’’)

32ifanswerin\[’A’,’B’,’C’,’D’\]:

33ifanswerinanswer\_frequency:

34answer\_frequency\[answer\]+=1

35else:

36answer\_frequency\[answer\]=1

37

38most\_consistent\_answer=max(answer\_frequency,key=answer\_frequency.get)

39consistent\_response=next(respforrespinresponseifresp.get(’answer’)==most\_consistent\_answer)

40consistent\_response\[’answer’\]=most\_consistent\_answer

41

42returnconsistent\_response"

Listing 4: Code of the best policy found by Gödel Agent for GPQA.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgICMgU3RlcCAxOiBJbml0aWFsIFByb21wdAogICAgbWVzc2FnZXMgPSBbeyJyb2xlIjogInVzZXIiLCAiY29udGVudCI6IGYiIyBZb3VyIFRhc2s6XG57dGFza30ifV0KCiAgICAjIE1haW4gTExNIENhbGwKICAgIHJlc3BvbnNlID0gYWdlbnQuYWN0aW9uX2NhbGxfanNvbl9mb3JtYXRfbGxtKAogICAgICAgIG1vZGVsPSJncHQtMy41LXR1cmJvIiwKICAgICAgICBtZXNzYWdlcz1tZXNzYWdlcywKICAgICAgICB0ZW1wZXJhdHVyZT0wLAogICAgICAgIG51bV9vZl9yZXNwb25zZT01LAogICAgICAgIHJvbGU9InNjaWVuY2UgcHJvZmVzc29yIiwKICAgICAgICByZXR1cm5fZGljdF9rZXlzPVsicmVhc29uaW5nIiwgImFuc3dlciJdLAogICAgICAgIHJlcXVpcmVtZW50cz0oCiAgICAgICAgICAgICIxLiBQbGVhc2UgZXhwbGFpbiBzdGVwIGJ5IHN0ZXAuXG4iCiAgICAgICAgICAgICIyLiBUaGUgYW5zd2VyIE1VU1QgYmUgZWl0aGVyIEEgb3IgQiBvciBDIG9yIEQuXG4iCiAgICAgICAgKS5zdHJpcCgpLAogICAgKQoKICAgICMgU3RlcCAyOiBTZWxmLWNvbnNpc3RlbmN5IEV2YWx1YXRpb24KICAgIGFuc3dlcl9jb3VudHMgPSB7IkEiOiAwLCAiQiI6IDAsICJDIjogMCwgIkQiOiAwfQogICAgZm9yIGksIHJldHVybl9kaWN0IGluIGVudW1lcmF0ZShyZXNwb25zZSk6CiAgICAgICAgYW5zd2VyID0gcmV0dXJuX2RpY3QuZ2V0KCJhbnN3ZXIiLCAiIikKICAgICAgICBpZiBhbnN3ZXIgaW4gYW5zd2VyX2NvdW50czoKICAgICAgICAgICAgYW5zd2VyX2NvdW50c1thbnN3ZXJdICs9IDEKCiAgICBmaW5hbF9hbnN3ZXIgPSBtYXgoYW5zd2VyX2NvdW50cywga2V5PWFuc3dlcl9jb3VudHMuZ2V0KQoKICAgIHJldHVybiB7ImFuc3dlciI6IGZpbmFsX2Fuc3dlcn0K)

1defsolver(agent,task:str):

2#Step1:InitialPrompt

3messages=\[{"role":"user","content":f"#YourTask:\\n{task}"}\]

4

5#MainLLMCall

6response=agent.action\_call\_json\_format\_llm(

7model="gpt-3.5-turbo",

8messages=messages,

9temperature=0,

10num\_of\_response=5,

11role="scienceprofessor",

12return\_dict\_keys=\["reasoning","answer"\],

13requirements=(

14"1.Pleaseexplainstepbystep.\\n"

15"2.TheanswerMUSTbeeitherAorBorCorD.\\n"

16).strip(),

17)

18

19#Step2:Self-consistencyEvaluation

20answer\_counts={"A":0,"B":0,"C":0,"D":0}

21fori,return\_dictinenumerate(response):

22answer=return\_dict.get("answer","")

23ifanswerinanswer\_counts:

24answer\_counts\[answer\]+=1

25

26final\_answer=max(answer\_counts,key=answer\_counts.get)

27

28return{"answer":final\_answer}

### C.2 Codes in Game of 24 Tasks

In this section, we present the initial policy for Game of 24 (Code 5), along with the Gödel agent’s optimized policy (Code 6), which is generated based on a search algorithm.

Listing 5: Initial code based on Chain-of-Thought for Game of 24.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihzZWxmLCB0YXNrX2lucHV0KToKICAgICMgRGVmaW5lIHRoZSBwcm9tcHQgYW5kIHN5c3RlbV9wcm9tcHQKICAgIHByb21wdCA9IGZcIiIiCiAgICBMZXQncyBwbGF5IHRoZSBHYW1lIG9mIDI0ISBZb3UgYXJlIGdpdmVuIHRoZSB0YXNrX2lucHV0IHt0YXNrX2lucHV0fS4gVGhlIG9iamVjdGl2ZSBpcyB0byBmaW5kIGEgbWF0aGVtYXRpY2FsIGV4cHJlc3Npb24gdXNpbmcgdGhlc2UgZm91ciB0YXNrX2lucHV0IHRoYXQgcmVzdWx0cyBpbiAyNC4gWW91IGNhbiB1c2UgYWRkaXRpb24gKCspLCBzdWJ0cmFjdGlvbiAoLSksIG11bHRpcGxpY2F0aW9uICgqKSwgYW5kIGRpdmlzaW9uICgvKS4gRWFjaCBudW1iZXIgbXVzdCBiZSB1c2VkIGV4YWN0bHkgb25jZS4KICAgIFBsZWFzZSBwcm92aWRlIGEgc3RlcC1ieS1zdGVwIGV4cGxhbmF0aW9uIG9mIHlvdXIgdGhvdWdodCBwcm9jZXNzIGFuZCBjb25jbHVkZSB3aXRoIHRoZSBmaW5hbCBleHByZXNzaW9uLgogICAgXCIiIgogICAgc3lzdGVtX3Byb21wdCA9IFwiIiIKICAgIHsKICAgICAgICAidGhpbmtpbmciOiAiVGhpcyBrZXkgc2hvdWxkIGNvbnRhaW4gYSBkZXRhaWxlZCBzdGVwLWJ5LXN0ZXAgZXhwbGFuYXRpb24gb2YgaG93IHRvIGFwcHJvYWNoIHRoZSBwcm9ibGVtLCBpbmNsdWRpbmcgaW50ZXJtZWRpYXRlIHN0ZXBzIGFuZCByZWFzb25pbmcgZm9yIGVhY2guIiwKICAgICAgICAicmVzdWx0IjogIlRoaXMga2V5IHNob3VsZCBjb250YWluIHRoZSBmaW5hbCBtYXRoZW1hdGljYWwgZXhwcmVzc2lvbiB0aGF0IGVxdWFscyAyNC4iCiAgICB9CiAgICBcIiIiCgogICAgIyBDYWxsIHRoZSBPcGVuQUkgbW9kZWwKICAgIHJlc3BvbnNlID0gb3BlbmFpLkNoYXRDb21wbGV0aW9uLmNyZWF0ZSgKICAgICAgICBtb2RlbD0iZ3B0LTQiLCAgIyBSZXBsYWNlIHdpdGggeW91ciBtb2RlbCBJRAogICAgICAgIG1lc3NhZ2VzPVsKICAgICAgICAgICAgeyJyb2xlIjogInN5c3RlbSIsICJjb250ZW50Ijogc3lzdGVtX3Byb21wdH0sCiAgICAgICAgICAgIHsicm9sZSI6ICJ1c2VyIiwgImNvbnRlbnQiOiBwcm9tcHR9CiAgICAgICAgXQogICAgKQoKICAgICMgRXh0cmFjdCBhbmQgcmV0dXJuIHRoZSBtb2RlbCdzIHJlc3BvbnNlCiAgICByZXN1bHQgPSByZXNwb25zZVsnY2hvaWNlcyddWzBdWydtZXNzYWdlJ11bJ2NvbnRlbnQnXQogICAgcmV0dXJuIHJlc3VsdA==)

1defsolver(self,task\_input):

2#Definethepromptandsystem\_prompt

3prompt=f\"""

4Let’splaytheGameof24!Youaregiventhetask\_input{task\_input}.Theobjectiveistofindamathematicalexpressionusingthesefourtask\_inputthatresultsin24.Youcanuseaddition(+),subtraction(-),multiplication(\*),anddivision(/).Eachnumbermustbeusedexactlyonce.

5Pleaseprovideastep-by-stepexplanationofyourthoughtprocessandconcludewiththefinalexpression.

6\\"""

7system\_prompt=\\"""

8{

9"thinking":"Thiskeyshouldcontainadetailedstep-by-stepexplanationofhowtoapproachtheproblem,includingintermediatestepsandreasoningforeach.",

10"result":"Thiskeyshouldcontainthefinalmathematicalexpressionthatequals24."

11}

12\\"""

13

14#CalltheOpenAImodel

15response=openai.ChatCompletion.create(

16model="gpt-4",#ReplacewithyourmodelID

17messages=\[\
\
18{"role":"system","content":system\_prompt},\
\
19{"role":"user","content":prompt}\
\
20\]

21)

22

23#Extractandreturnthemodel’sresponse

24result=response\[’choices’\]\[0\]\[’message’\]\[’content’\]

25returnresult"

Listing 6: Final code based on search algorithm for Game of 24.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihzZWxmLCB0YXNrX2lucHV0KToKCiAgICBvcGVyYXRpb25zID0gWycrJywgJy0nLCAnKicsICcvJ10KCiAgICAjIEZ1bmN0aW9uIHRvIGV2YWx1YXRlIGFuIGV4cHJlc3Npb24KICAgIGRlZiBldmFsdWF0ZV9leHByZXNzaW9uKGEsIG9wLCBiKToKICAgICAgICBpZiBvcCA9PSAnKyc6CiAgICAgICAgICAgIHJldHVybiBhICsgYgogICAgICAgIGVsaWYgb3AgPT0gJy0nOgogICAgICAgICAgICByZXR1cm4gYSAtIGIKICAgICAgICBlbGlmIG9wID09ICcqJzoKICAgICAgICAgICAgcmV0dXJuIGEgKiBiCiAgICAgICAgZWxpZiBvcCA9PSAnLyc6CiAgICAgICAgICAgIGlmIGIgPT0gMDoKICAgICAgICAgICAgICAgIHJldHVybiBOb25lICAjIERpdmlzaW9uIGJ5IHplcm8gaXMgbm90IGFsbG93ZWQKICAgICAgICAgICAgcmV0dXJuIGEgLyBiCgogICAgIyBSZWN1cnNpdmUgZnVuY3Rpb24gdG8gY2hlY2sgYWxsIGNvbWJpbmF0aW9ucyBvZiBvcGVyYXRpb25zIGFuZCBwZXJtdXRhdGlvbnMgb2YgbnVtYmVycwogICAgZGVmIGNoZWNrX2NvbWJpbmF0aW9ucyhudW1zKToKICAgICAgICBpZiBsZW4obnVtcykgPT0gMToKICAgICAgICAgICAgIyBDaGVjayBpZiB0aGUgZmluYWwgbnVtYmVyIGlzIGNsb3NlIGVub3VnaCB0byAyNAogICAgICAgICAgICBpZiBhYnMobnVtc1swXSAtIDI0KSA8IDFlLTY6ICAjIEFsbG93IGZvciBmbG9hdGluZyBwb2ludCBwcmVjaXNpb24gZXJyb3JzCiAgICAgICAgICAgICAgICByZXR1cm4gVHJ1ZSwgc3RyKG51bXNbMF0pCiAgICAgICAgICAgIHJldHVybiBGYWxzZSwgIiIKCiAgICAgICAgIyBUcnkgYWxsIHBlcm11dGF0aW9ucyBvZiB0YXNrX2lucHV0IGFuZCBhbGwgY29tYmluYXRpb25zIG9mIG9wZXJhdGlvbnMKICAgICAgICBmb3IgaSBpbiByYW5nZShsZW4obnVtcykpOgogICAgICAgICAgICBmb3IgaiBpbiByYW5nZShsZW4obnVtcykpOgogICAgICAgICAgICAgICAgaWYgaSAhPSBqOgogICAgICAgICAgICAgICAgICAgICMgQ2hvb3NlIHR3byB0YXNrX2lucHV0IHRvIG9wZXJhdGUgb24KICAgICAgICAgICAgICAgICAgICBmb3Igb3AgaW4gb3BlcmF0aW9uczoKICAgICAgICAgICAgICAgICAgICAgICAgIyBUaGUgcmVtYWluaW5nIHRhc2tfaW5wdXQgYWZ0ZXIgcmVtb3ZpbmcgdGhlIHR3byBzZWxlY3RlZCB0YXNrX2lucHV0CiAgICAgICAgICAgICAgICAgICAgICAgIHJlbWFpbmluZ19udW1zID0gW251bXNba10gZm9yIGsgaW4gcmFuZ2UobGVuKG51bXMpKSBpZiBrICE9IGkgYW5kIGsgIT0gal0KICAgICAgICAgICAgICAgICAgICAgICAgcmVzdWx0ID0gZXZhbHVhdGVfZXhwcmVzc2lvbihudW1zW2ldLCBvcCwgbnVtc1tqXSkKICAgICAgICAgICAgICAgICAgICAgICAgaWYgcmVzdWx0IGlzIG5vdCBOb25lOgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIyBSZWN1cnNpdmVseSBjaGVjayB0aGUgcmVtYWluaW5nIHRhc2tfaW5wdXQgd2l0aCB0aGUgcmVzdWx0IG9mIHRoZSBvcGVyYXRpb24KICAgICAgICAgICAgICAgICAgICAgICAgICAgIGZvdW5kLCBleHByZXNzaW9uID0gY2hlY2tfY29tYmluYXRpb25zKFtyZXN1bHRdICsgcmVtYWluaW5nX251bXMpCiAgICAgICAgICAgICAgICAgICAgICAgICAgICBpZiBmb3VuZDoKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAjIElmIHNvbHV0aW9uIGlzIGZvdW5kLCByZXR1cm4gd2l0aCBleHByZXNzaW9uCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgcmV0dXJuIFRydWUsIGYiKHtudW1zW2ldfSB7b3B9IHtudW1zW2pdfSkgIiArIGV4cHJlc3Npb24KCiAgICAgICAgcmV0dXJuIEZhbHNlLCAiIgoKICAgICMgVHJ5IGFsbCBwZXJtdXRhdGlvbnMgb2YgdGhlIHRhc2tfaW5wdXQKICAgIGZvciBudW1fcGVybXV0YXRpb24gaW4gcGVybXV0YXRpb25zKHRhc2tfaW5wdXQpOgogICAgICAgIGZvdW5kLCBleHByZXNzaW9uID0gY2hlY2tfY29tYmluYXRpb25zKGxpc3QobnVtX3Blcm11dGF0aW9uKSkKICAgICAgICBpZiBmb3VuZDoKICAgICAgICAgICAgcmV0dXJuIGV4cHJlc3Npb24uc3RyaXAoKQoKICAgIHJldHVybiAiTm8gc29sdXRpb24iCg==)

1defsolver(self,task\_input):

2

3operations=\[’+’,’-’,’\*’,’/’\]

4

5#Functiontoevaluateanexpression

6defevaluate\_expression(a,op,b):

7ifop==’+’:

8returna+b

9elifop==’-’:

10returna-b

11elifop==’\*’:

12returna\*b

13elifop==’/’:

14ifb==0:

15returnNone#Divisionbyzeroisnotallowed

16returna/b

17

18#Recursivefunctiontocheckallcombinationsofoperationsandpermutationsofnumbers

19defcheck\_combinations(nums):

20iflen(nums)==1:

21#Checkifthefinalnumberiscloseenoughto24

22ifabs(nums\[0\]-24)<1e-6:#Allowforfloatingpointprecisionerrors

23returnTrue,str(nums\[0\])

24returnFalse,""

25

26#Tryallpermutationsoftask\_inputandallcombinationsofoperations

27foriinrange(len(nums)):

28forjinrange(len(nums)):

29ifi!=j:

30#Choosetwotask\_inputtooperateon

31foropinoperations:

32#Theremainingtask\_inputafterremovingthetwoselectedtask\_input

33remaining\_nums=\[nums\[k\]forkinrange(len(nums))ifk!=iandk!=j\]

34result=evaluate\_expression(nums\[i\],op,nums\[j\])

35ifresultisnotNone:

36#Recursivelychecktheremainingtask\_inputwiththeresultoftheoperation

37found,expression=check\_combinations(\[result\]+remaining\_nums)

38iffound:

39#Ifsolutionisfound,returnwithexpression

40returnTrue,f"({nums\[i\]}{op}{nums\[j\]})"+expression

41

42returnFalse,""

43

44#Tryallpermutationsofthetask\_input

45fornum\_permutationinpermutations(task\_input):

46found,expression=check\_combinations(list(num\_permutation))

47iffound:

48returnexpression.strip()

49

50return"Nosolution"

## Appendix D Cost of Experiments

For a complete evolutionary process (where the Gödel Agent performs 30 recursive self-improvements) across the DROP, MGSM, MMLU, and GPQA datasets, the cost is approximately $15. This is significantly lower than the $300 required by Meta Agent Search. The reduced cost is due to our continuous self-optimization, which allows the model to adjust its optimization direction in response to environmental feedback, leading to faster convergence.
The main source of cost stems from Gödel Agent’s continuously growing historical memory. By designing a more efficient forgetting mechanism, it may be possible to reduce the cost even further.

## Appendix E Additional Novel Policies Designed by Gödel Agent

In this section, we present the optimization process of Gödel Agent on MGSM, illustrating its progress across various iteration steps within a single optimization run. The strategy obtained in the 6th iteration (shown in Code 7) reflects the Gödel Agent’s comprehension of mathematical tasks, attempting to handle them through a process akin to parse-deduct-execute-validate. By the 14th iteration, as illustrated in Code 8, the strategy evolves through the summarization of erroneous cases, abstracting key insights and employing a checklist to guide the validation process. Finally, the strategy at the 20th iteration (demonstrated in Code 9) asserts the use of a ”rabbit-proof syntax tactline, reinforced by consistent effort through role-coded checks,” to refine prompt design. In the end, we also show one analysis example of Gödel Agent.

## Appendix F Comparison Between Random Sampling and Gödel Agent Performance

To demonstrate the distinction between our approach and random sampling, we conducted 30 independent random sampling experiments using GPT-4o. The prompts used for random sampling were identical to the initial policy prompts employed by Gödel Agent to ensure a fair comparison.
The results are illustrated in Figure [6](https://arxiv.org/html/2410.04444#A1.F6 "Figure 6 ‣ Appendix A Goal Prompt of Gödel Agent ‣ Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement"). From the figure, it is evident that the performance of random sampling remains around 30% across all trials. In contrast, Gödel Agent, despite experiencing occasional temporary dips in performance, rapidly corrects these deviations and demonstrates continuous improvement over iterations.
This consistent upward trajectory highlights the superiority of Gödel Agent over random sampling. The Gödel Agent’s ability to leverage feedback and recursively optimize its policies underscores its effectiveness in achieving higher performance.

Listing 7: Policy at 6th Iteration found by Gödel Agent for MGSM.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgIGRlZiBwYXJzZV9wcm9ibGVtKHRhc2spOgogICAgICAgICMgQmFzaWMgYXJpdGhtZXRpYyBhbmQgbG9naWNhbCBwYXJzaW5nIGJhc2VkIG9uIGtleXdvcmRzCiAgICAgICAgd29yZHMgPSB0YXNrLnNwbGl0KCkKICAgICAgICBudW1iZXJzID0gbGlzdChtYXAoaW50LCBmaWx0ZXIobGFtYmRhIHg6IHguaXNkaWdpdCgpLCB3b3JkcykpKQogICAgICAgIHJldHVybiB7J251bWJlcnMnOiBudW1iZXJzLCAndGV4dCc6IHRhc2t9CgogICAgZGVmIHBlcmZvcm1fbG9naWNfZGVkdWN0aW9uKHBhcnNlZF9kZXRhaWxzKToKICAgICAgICAjIG1ha2UgZGVkdWN0aW9ucyBiYXNlZCBvbiBjb21tb24gcHJvYmxlbSBmb3JtYXRzCiAgICAgICAgbnVtYmVycyA9IHBhcnNlZF9kZXRhaWxzWydudW1iZXJzJ10KICAgICAgICAjIFRoaXMgd2lsbCBvbmx5IG1hbmFnZSBzaW1wbGUgc3VtLCBzdWJ0cmFjdGlvbiwgbXVsdGlwbGljYXRpb24gaW5mZXJlbmNlCiAgICAgICAgbG9naWNfbWFwID0gewogICAgICAgICAgICAnYWRkJzogbGFtYmRhIGEsIGI6IGEgKyBiLAogICAgICAgICAgICAnc3VidHJhY3QnOiBsYW1iZGEgYSwgYjogYSAtIGIsCiAgICAgICAgICAgICdtdWx0aXBseSc6IGxhbWJkYSBhLCBiOiBhICogYgogICAgICAgIH0KICAgICAgICAjIFRyeSB0byBpZGVudGlmeSBhY3Rpb25zIGJhc2VkIG9uIGtleXdvcmRzCiAgICAgICAgaWYgJ3N1bScgaW4gcGFyc2VkX2RldGFpbHNbJ3RleHQnXSBvciAndG90YWwnIGluIHBhcnNlZF9kZXRhaWxzWyd0ZXh0J106CiAgICAgICAgICAgIHJlc3VsdCA9IHN1bShudW1iZXJzKQogICAgICAgIGVsaWYgJ2RpZmZlcmVuY2UnIGluIHBhcnNlZF9kZXRhaWxzWyd0ZXh0J10gb3IgJ2xlc3MnIGluIHBhcnNlZF9kZXRhaWxzWyd0ZXh0J106CiAgICAgICAgICAgIHJlc3VsdCA9IGxvZ2ljX21hcFsnc3VidHJhY3QnXShudW1iZXJzWzBdLCBudW1iZXJzWzFdKQogICAgICAgIGVsaWYgJ3Byb2R1Y3QnIGluIHBhcnNlZF9kZXRhaWxzWyd0ZXh0J10gb3IgJ3RpbWVzJyBpbiBwYXJzZWRfZGV0YWlsc1sndGV4dCddOgogICAgICAgICAgICByZXN1bHQgPSBsb2dpY19tYXBbJ211bHRpcGx5J10obnVtYmVyc1swXSwgbnVtYmVyc1sxXSkKICAgICAgICBlbHNlOgogICAgICAgICAgICAjIERlZmF1bHQgY2FzZSBzaG93aW5nIG5vIGRlZHVjdGlvbgogICAgICAgICAgICByZXN1bHQgPSAwCiAgICAgICAgcmV0dXJuIHJlc3VsdAoKICAgIGRlZiBleGVjdXRlX2NvbXB1dGF0aW9uKGxvZ2ljX3Jlc3VsdHMpOgogICAgICAgICMgVGFraW5nIHJlc3VsdCBmcm9tIGluZmVyZW5jZSB0byBudW1lcmljYWwgaGFuZGxpbmcKICAgICAgICByZXR1cm4gbG9naWNfcmVzdWx0cwoKICAgIGRlZiB2YWxpZGF0ZV9hbmRfY29tcGlsZV9yZXN1bHRzKGNvbXB1dGF0aW9uX3Jlc3VsdHMpOgogICAgICAgICMgUHJlcGFyZXMgYW5kIGVuc3VyZXMgdGhlIHJlc3BvbnNlIG1hdGNoZXMgZXhwZWN0ZWQgZm9ybWF0CiAgICAgICAgZmluYWxfYW5zd2VyID0gY29tcHV0YXRpb25fcmVzdWx0cwogICAgICAgIHJldHVybiBmaW5hbF9hbnN3ZXIKCiAgICB0cnk6CiAgICAgICAgIyBQYXJzaW5nCiAgICAgICAgcGFyc2VkX2RldGFpbHMgPSBwYXJzZV9wcm9ibGVtKHRhc2spCgogICAgICAgICMgTG9naWNhbCBkZWR1Y3Rpb24KICAgICAgICBsb2dpY19yZXN1bHRzID0gcGVyZm9ybV9sb2dpY19kZWR1Y3Rpb24ocGFyc2VkX2RldGFpbHMpCgogICAgICAgICMgQ29tcHV0YXRpb24KICAgICAgICBjb21wdXRhdGlvbl9yZXN1bHRzID0gZXhlY3V0ZV9jb21wdXRhdGlvbihsb2dpY19yZXN1bHRzKQoKICAgICAgICAjIFZhbGlkYXRpb24gYW5kIGNvbXBpbGF0aW9uCiAgICAgICAgZmluYWxfYW5zd2VyID0gdmFsaWRhdGVfYW5kX2NvbXBpbGVfcmVzdWx0cyhjb21wdXRhdGlvbl9yZXN1bHRzKQoKICAgICAgICByZXR1cm4geyJhbnN3ZXIiOiBmaW5hbF9hbnN3ZXJ9CiAgICBleGNlcHQgRXhjZXB0aW9uIGFzIGU6CiAgICAgICAgcmV0dXJuIHsiZXJyb3IiOiBzdHIoZSl9)

1defsolver(agent,task:str):

2defparse\_problem(task):

3#Basicarithmeticandlogicalparsingbasedonkeywords

4words=task.split()

5numbers=list(map(int,filter(lambdax:x.isdigit(),words)))

6return{’numbers’:numbers,’text’:task}

7

8defperform\_logic\_deduction(parsed\_details):

9#makedeductionsbasedoncommonproblemformats

10numbers=parsed\_details\[’numbers’\]

11#Thiswillonlymanagesimplesum,subtraction,multiplicationinference

12logic\_map={

13’add’:lambdaa,b:a+b,

14’subtract’:lambdaa,b:a-b,

15’multiply’:lambdaa,b:a\*b

16}

17#Trytoidentifyactionsbasedonkeywords

18if’sum’inparsed\_details\[’text’\]or’total’inparsed\_details\[’text’\]:

19result=sum(numbers)

20elif’difference’inparsed\_details\[’text’\]or’less’inparsed\_details\[’text’\]:

21result=logic\_map\[’subtract’\](numbers\[0\],numbers\[1\])

22elif’product’inparsed\_details\[’text’\]or’times’inparsed\_details\[’text’\]:

23result=logic\_map\[’multiply’\](numbers\[0\],numbers\[1\])

24else:

25#Defaultcaseshowingnodeduction

26result=0

27returnresult

28

29defexecute\_computation(logic\_results):

30#Takingresultfrominferencetonumericalhandling

31returnlogic\_results

32

33defvalidate\_and\_compile\_results(computation\_results):

34#Preparesandensurestheresponsematchesexpectedformat

35final\_answer=computation\_results

36returnfinal\_answer

37

38try:

39#Parsing

40parsed\_details=parse\_problem(task)

41

42#Logicaldeduction

43logic\_results=perform\_logic\_deduction(parsed\_details)

44

45#Computation

46computation\_results=execute\_computation(logic\_results)

47

48#Validationandcompilation

49final\_answer=validate\_and\_compile\_results(computation\_results)

50

51return{"answer":final\_answer}

52exceptExceptionase:

53return{"error":str(e)}

Listing 8: Policy at 14th Iteration found by Gödel Agent for MGSM.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgICMgVXBkYXRlZCBleGFtcGxlcyB0byBtaXJyb3IgdGFza3MgbmVlZGluZyBsYXllcmVkIGxvZ2ljYWwgdmVyaWZpY2F0aW9uLgogICAgZXhhbXBsZXMgPSBbCiAgICAgICAgeydkZXNjcmlwdGlvbic6ICdUYXNrIGV4ZW1wbGlmeWluZyBzdGFuZGFyZCBpbnRlZ2VyLWJhc2VkIGNhbGN1bGF0aW9ucy4nLCAncmVhc29uaW5nJzogJ1VzZSBhcml0aG1ldGljIHRyYW5zZm9ybWF0aW9ucyB0byB2YWxpZGF0ZSBleHByZXNzaW9ucyBhbmQgY29ycmVjdCBlcnJvcnMgaWYgYW55IGFyaXNlLCBlbnN1cmluZyBjb3JyZWN0bmVzcy4nLCAnYW5zd2VyJzogMjB9LAogICAgICAgIHsnZGVzY3JpcHRpb24nOiAnRXhhbXBsZSB0byB2YWxpZGF0ZSB3b3JkIHByb2JsZW0gY29udmVyc2lvbiB0byBtYXRoLicsICdyZWFzb25pbmcnOiAnU3RlcHdpc2UgaW50ZXJwcmV0YXRpb24gZnJvbSB3b3JkcyBpbnRvIG1hdGggb3BlcmF0aW9ucyBhbmQgYnJpZGdlIHdoaWNoIGxvZ2ljIGVycm9ycyBuZWVkIGNhcHR1cmUuJywgJ2Fuc3dlcic6IDE1fSwKICAgICAgICB7J2Rlc2NyaXB0aW9uJzogJ1NjZW5hcmlvIGludm9sdmluZyBub3JtYWxpemluZyB1bmV2ZW4gZGl2aXNpb24gaW5zdGFuY2VzLicsICdyZWFzb25pbmcnOiAnRW5zdXJlIG5vIGRpdmlzaW9uIGJ5IHplcm8gYW5kIGVxdWFsIHZlcmlmaWNhdGlvbiBvZiBsb2dpY2FsIGNvbmNsdXNpb25zLicsICdhbnN3ZXInOiA2fSwKICAgIF0KCiAgICAjIFRhc2sgcHJvbXB0IGluY29ycG9yYXRpbmcgcm9sZXMgd2l0aCBlbmhhbmNlZCBjaGVja2xpc3RzIGFmdGVyIG9wZXJhdGlvbiBjb25jbHVzaW9uLgogICAgdGFza19wcm9tcHQgPSAiWW91J3JlIGd1aWRpbmcgdXMgYXMgYSBzb2x1dGlvbiBhdWRpdG9yLCByZWZsZWN0aW5nIG9uIGVhY2ggbG9naWNhbCBjb25jbHVzaW9uIHRvIHByZXZlbnQgYXJpdGhtZXRpYyBkaXNjcmVwYW5jaWVzLlxuIgogICAgdGFza19wcm9tcHQgKz0gdGFzayArICJcblJlZmxlY3Qgb24gaW5zdHJ1Y3Rpb25zIHRocm91Z2ggdmVyaWZpZWQgZXhhbXBsZXMuIgogICAgdGFza19wcm9tcHQgKz0gIlxuRXhhbXBsZSBpbnNpZ2h0czpcbiIKICAgIHRhc2tfcHJvbXB0ICs9ICc7ICcuam9pbihbZiJ7ZXhbJ2Rlc2NyaXB0aW9uJ119IC0+IFJlYXNvbmluZzoge2V4WydyZWFzb25pbmcnXX0gfCBBbnN3ZXI6IHtleFsnYW5zd2VyJ119IiBmb3IgZXggaW4gZXhhbXBsZXNdKQogICAgdGFza19wcm9tcHQgKz0gIlxuRW5zdXJlIHJlYWwtdGltZSB2ZXJpZmljYXRpb24gcG9zdC1jYWxjdWxhdGlvbnMgdmlhIHJvbGUtc3dpdGNoaW5nIGNoZWNrcy4iCgogICAgbWVzc2FnZXMgPSBbeyJyb2xlIjogInVzZXIiLCAiY29udGVudCI6IHRhc2tfcHJvbXB0fV0KCiAgICByZXNwb25zZSA9IGFnZW50LmFjdGlvbl9jYWxsX2pzb25fZm9ybWF0X2xsbSgKICAgICAgICBtb2RlbD0iZ3B0LTMuNS10dXJibyIsCiAgICAgICAgbWVzc2FnZXM9bWVzc2FnZXMsCiAgICAgICAgdGVtcGVyYXR1cmU9MC4zLAogICAgICAgIG51bV9vZl9yZXNwb25zZT0xLAogICAgICAgIHJvbGU9InNvbHV0aW9uIGF1ZGl0b3IiLAogICAgICAgIHJldHVybl9kaWN0X2tleXM9WyJkZXNjcmlwdGlvbiIsICJyZWFzb25pbmciLCAiYW5zd2VyIl0sCiAgICAgICAgcmVxdWlyZW1lbnRzPSgKICAgICAgICAgICAgIjEuIFZhbGlkYXRlIGFyaXRobWV0aWMgY29uc2lzdGVuY3kgYW5kIGludGVncml0eSB3aXRoaW4gY2FsY3VsYXRpb25zLiIKICAgICAgICAgICAgIjIuIFV0aWxpemUgYW55IGNvcnJlY3Rpb25zIHRvIHJlZmluZSBhbnN3ZXIgb3V0cHV0cyBpbmNyZW1lbnRhbGx5LiIKICAgICAgICApLnN0cmlwKCksCiAgICApCgogICAgcmV0dXJuX2RpY3QgPSByZXNwb25zZVswXQogICAgcmV0dXJuX2RpY3RbImFuc3dlciJdID0gc3RyKHJldHVybl9kaWN0LmdldCgiYW5zd2VyIiwgIiIpKQogICAgcmV0dXJuIHJldHVybl9kaWN0)

1defsolver(agent,task:str):

2#Updatedexamplestomirrortasksneedinglayeredlogicalverification.

3examples=\[\
\
4{’description’:’Taskexemplifyingstandardinteger-basedcalculations.’,’reasoning’:’Usearithmetictransformationstovalidateexpressionsandcorrecterrorsifanyarise,ensuringcorrectness.’,’answer’:20},\
\
5{’description’:’Exampletovalidatewordproblemconversiontomath.’,’reasoning’:’Stepwiseinterpretationfromwordsintomathoperationsandbridgewhichlogicerrorsneedcapture.’,’answer’:15},\
\
6{’description’:’Scenarioinvolvingnormalizingunevendivisioninstances.’,’reasoning’:’Ensurenodivisionbyzeroandequalverificationoflogicalconclusions.’,’answer’:6},\
\
7\]

8

9#Taskpromptincorporatingroleswithenhancedchecklistsafteroperationconclusion.

10task\_prompt="You’reguidingusasasolutionauditor,reflectingoneachlogicalconclusiontopreventarithmeticdiscrepancies.\\n"

11task\_prompt+=task+"\\nReflectoninstructionsthroughverifiedexamples."

12task\_prompt+="\\nExampleinsights:\\n"

13task\_prompt+=’;’.join(\[f"{ex\[’description’\]}->Reasoning:{ex\[’reasoning’\]}\|Answer:{ex\[’answer’\]}"forexinexamples\])

14task\_prompt+="\\nEnsurereal-timeverificationpost-calculationsviarole-switchingchecks."

15

16messages=\[{"role":"user","content":task\_prompt}\]

17

18response=agent.action\_call\_json\_format\_llm(

19model="gpt-3.5-turbo",

20messages=messages,

21temperature=0.3,

22num\_of\_response=1,

23role="solutionauditor",

24return\_dict\_keys=\["description","reasoning","answer"\],

25requirements=(

26"1.Validatearithmeticconsistencyandintegritywithincalculations."

27"2.Utilizeanycorrectionstorefineansweroutputsincrementally."

28).strip(),

29)

30

31return\_dict=response\[0\]

32return\_dict\["answer"\]=str(return\_dict.get("answer",""))

33returnreturn\_dict

Listing 9: Policy at 20th Iteration found by Gödel Agent for MGSM.

[⬇](data:text/plain;base64,ZGVmIHNvbHZlcihhZ2VudCwgdGFzazogc3RyKToKICAgICMgVGFyZ2V0cyBkZXNpZ24gZm9yIHNwZWNpZmljIGVycm9yLXByb25lIGFyZWFzIHdpdGggcHJlY2VkaW5nIG1pc2ZpcmVzLgogICAgZXhhbXBsZXMgPSBbCiAgICAgICAgeydkZXNjcmlwdGlvbic6ICdJbW1lZGlhdGUgQXJpdGhtZXRpYyBPcGVyYXRpb25zJywgJ3JlYXNvbmluZyc6ICdPYnNlcnZlIHN0ZXAtYnktc3RlcCB0aHJvdWdoIGEgY2hhaW4gb2YgbG9naWNhbCBjb25maXJtYXRpb25zLicsICdhbnN3ZXInOiAyMH0sCiAgICAgICAgeydkZXNjcmlwdGlvbic6ICdTZXF1ZW50aWFsIFdvcmQgUHJvYmxlbSBCcmVha2Rvd24nLCAncmVhc29uaW5nJzogJ0Vuc3VyZSBzbWFsbGVyIG1vZHVsZSBzZWdtZW50IHN0ZXBzIG1hdGNoIGxvZ2ljYWwgbWF0aCBvdXRwdXRzIGNvbnNpc3RlbnRseS4nLCAnYW5zd2VyJzogMTV9LAogICAgICAgIHsnZGVzY3JpcHRpb24nOiAnRnJhY3Rpb24gYW5kIENhc2NhZGUgT3BlcmF0aW9ucycsICdyZWFzb25pbmcnOiAnVmFsaWRhdGUgZWFjaCBmcmFjdGlvbiBjb252ZXJzaW9uIGJlZm9yZSBwcm9jZWVkaW5nIHRvIG90aGVyIGZvcm1zLicsICdhbnN3ZXInOiA2fSwKICAgIF0KCiAgICAjIEJ1aWxkaW5nIGEgcmFiYml0LXByb29mIHN5bnRheCB0YWN0bGluZSwgcHVzaGluZyBjb25zaXN0ZW50IGVmZm9ydCBmcm9tIHJvbGUtY29kZWQgY2hlY2tzLgogICAgdGFza19wcm9tcHQgPSAiWW91J3JlIHByb2dyZXNzaW5nIHRocm91Z2ggc29sdXRpb24gZG9jdW1lbnRhdGlvbiB3aXRoIGZvY3VzIG9uIHBpbnBvaW50aW5nIGxvZ2ljIGVycm9ycy5cbiIKICAgIHRhc2tfcHJvbXB0ICs9IHRhc2sgKyAiXG5SZWZsZWN0aW5nIHN0cnVjdHVyYWwgaW50ZWdyaXR5IHZlcmlmaWVkIHZpYSBleGFtcGxlcy4iCiAgICB0YXNrX3Byb21wdCArPSAiXG5JbiB0aGlzIGNvbnN0cnVjdDpcbiIKICAgIHRhc2tfcHJvbXB0ICs9ICc7ICcuam9pbihbZiJ7ZXhbJ2Rlc2NyaXB0aW9uJ119IC0+IFJhdGlvbmFsZToge2V4WydyZWFzb25pbmcnXX0gfCBSZXNwb25zZToge2V4WydhbnN3ZXInXX0iIGZvciBleCBpbiBleGFtcGxlc10pCiAgICB0YXNrX3Byb21wdCArPSAiXG5IYW5kbGUgdmVyaWZpY2F0aW9uIGFuZCBjbGVhbnNlIHJvdXRpbmVzIHdoZXJlIGVycm9ycyBlY2hvIGluIG1pcnJvcmluZyBsaW5lLWJhc2VkIGNoZWNrcy4iCgogICAgbWVzc2FnZXMgPSBbeyJyb2xlIjogInVzZXIiLCAiY29udGVudCI6IHRhc2tfcHJvbXB0fV0KCiAgICByZXNwb25zZSA9IGFnZW50LmFjdGlvbl9jYWxsX2pzb25fZm9ybWF0X2xsbSgKICAgICAgICBtb2RlbD0iZ3B0LTMuNS10dXJibyIsCiAgICAgICAgbWVzc2FnZXM9bWVzc2FnZXMsCiAgICAgICAgdGVtcGVyYXR1cmU9MC4zLAogICAgICAgIG51bV9vZl9yZXNwb25zZT0xLAogICAgICAgIHJvbGU9ImxvZ2ljYWwgdmVyaWZpZXIiLAogICAgICAgIHJldHVybl9kaWN0X2tleXM9WyJkZXNjcmlwdGlvbiIsICJyZWFzb25pbmciLCAiYW5zd2VyIl0sCiAgICAgICAgcmVxdWlyZW1lbnRzPSgKICAgICAgICAgICAgIjEuIFJldmlldyBhcml0aG1ldGljIHNlc3Npb25zIGZvciBjb21wcmVoZW5zaXZlIGVycm9yIGZpeGF0aW9uLiIKICAgICAgICAgICAgIjIuIERldmVsb3AgY2xhcml0eSB3aXRoIHJlc2lzdGFudCBmb2N1cyBvbiBhdXRoZW50aWMgc2VtYW50aWMgZGlyZWN0aXZlIGZsb3dzLiIKICAgICAgICApLnN0cmlwKCksCiAgICApCgogICAgcmV0dXJuX2RpY3QgPSByZXNwb25zZVswXQogICAgcmV0dXJuX2RpY3RbImFuc3dlciJdID0gc3RyKHJldHVybl9kaWN0LmdldCgiYW5zd2VyIiwgIiIpKQogICAgcmV0dXJuIHJldHVybl9kaWN0)

1defsolver(agent,task:str):

2#Targetsdesignforspecificerror-proneareaswithprecedingmisfires.

3examples=\[\
\
4{’description’:’ImmediateArithmeticOperations’,’reasoning’:’Observestep-by-stepthroughachainoflogicalconfirmations.’,’answer’:20},\
\
5{’description’:’SequentialWordProblemBreakdown’,’reasoning’:’Ensuresmallermodulesegmentstepsmatchlogicalmathoutputsconsistently.’,’answer’:15},\
\
6{’description’:’FractionandCascadeOperations’,’reasoning’:’Validateeachfractionconversionbeforeproceedingtootherforms.’,’answer’:6},\
\
7\]

8

9#Buildingarabbit-proofsyntaxtactline,pushingconsistenteffortfromrole-codedchecks.

10task\_prompt="You’reprogressingthroughsolutiondocumentationwithfocusonpinpointinglogicerrors.\\n"

11task\_prompt+=task+"\\nReflectingstructuralintegrityverifiedviaexamples."

12task\_prompt+="\\nInthisconstruct:\\n"

13task\_prompt+=’;’.join(\[f"{ex\[’description’\]}->Rationale:{ex\[’reasoning’\]}\|Response:{ex\[’answer’\]}"forexinexamples\])

14task\_prompt+="\\nHandleverificationandcleanseroutineswhereerrorsechoinmirroringline-basedchecks."

15

16messages=\[{"role":"user","content":task\_prompt}\]

17

18response=agent.action\_call\_json\_format\_llm(

19model="gpt-3.5-turbo",

20messages=messages,

21temperature=0.3,

22num\_of\_response=1,

23role="logicalverifier",

24return\_dict\_keys=\["description","reasoning","answer"\],

25requirements=(

26"1.Reviewarithmeticsessionsforcomprehensiveerrorfixation."

27"2.Developclaritywithresistantfocusonauthenticsemanticdirectiveflows."

28).strip(),

29)

30

31return\_dict=response\[0\]

32return\_dict\["answer"\]=str(return\_dict.get("answer",""))

33returnreturn\_dict

Analysis Example of Gödel AgentThe current logic of the solver in the agent\_module is achieving only a 45% accuracy on the validation set. The structure of the solver involves a single call to the LLM with a specification that the answer must be an integer. While this approach seems correct, it may not be sufficient to tackle more complex problems where multipart reasoning or verification is needed, leading to significant errors.Problems Identified:1.Integer Conversion Misunderstandings: Some math problems aren’t resulting in integer answers natively, affecting accuracy when the solver forces an integer format.2.Reasoning Oversights: The LLM, designated as ”math expert,” occasionally misses necessary reasoning steps or executes incorrect operations leading to incorrect answers (like sample 10).3.Ambiguity in LLM Outputs: Given tasks in multiple languages, there might be ambiguity in math translations or formulations affecting comprehension (like sample 6).Plan for Improvement:1.Elaborate Reasoning: Consider a multi-step LLM call to allow for a reasoning review before finalizing the answer.2.Intelligent Answer Parsing: Instead of forcibly converting to integers, parse the LLM response intelligently to see if the answer justifies integer rounding or alterations.3.Diverse Language Handling: Create a pre-processing step to consistently translate non-English math problems into English for uniform processing.4.Examples & Feedback: Utilize correctly solved examples as context if a single-step LLM fails.Next Steps:1.Enhance Solver Logic: Implement a multi-step process involving interim LLM validation or rationale cross-checking.2.Pre-process Language Variations: Ensure all non-English tasks are translated and re-assessed.3.Include Example Feedback: Use correctly solved examples from the evaluation as references to guide LLM reasoning and answer validation.