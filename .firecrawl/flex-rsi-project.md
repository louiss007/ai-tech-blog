Community research initiative · 2026

# Flex-RSI

Benchmarking **Recursive Self‑Improvement** of Frontier Agents

Study how agents improve across rounds with a flexible, budget-aware benchmark designed to be practical to run and easy to extend.

[Report](https://arxiv.org/abs/2611.08946v1) [Code](https://github.com/flex-rsi/rsi-bench) [Leaderboard](https://flex-rsi.github.io/leaderboard.html)

At a glance

Robots, panoramas, puzzles, edits and 3D scenes, each shown by the self-improved solution. Pick one to see it next to where it started.

[All demos →](https://flex-rsi.github.io/demos.html)

[Action · RoboDojoArrange the largest number](https://flex-rsi.github.io/demos.html#robodojo) [Reconstruction · Scene from PhotoRebuild a room from one photo](https://flex-rsi.github.io/demos.html#scene-from-photo) [Action · Active SearchLook around a 360° scene](https://flex-rsi.github.io/demos.html#active-search) [Action · RoboLabStack three cubes](https://flex-rsi.github.io/demos.html#robolab) [![](https://flex-rsi.github.io/assets/demo/imageedit/F1-003-in.jpg)![](https://flex-rsi.github.io/assets/demo/imageedit/F1-003-after.jpg)Creation · Image EditingBananas, a week later](https://flex-rsi.github.io/demos.html#image-editing) [Action · RoboCasaBoil water: kettle on, burner on](https://flex-rsi.github.io/demos.html#robocasa) [Reasoning · ARC-AGI-3Learn a game by playing it](https://flex-rsi.github.io/demos.html#arc-agi-3) [Reconstruction · 3D TrackingTrack every object across views](https://flex-rsi.github.io/demos.html#3d-tracking) [Perception · Video QualityJudge AI-generated video](https://flex-rsi.github.io/demos.html#video-quality) [Action · RoboCasaSet the mug under the coffee machine](https://flex-rsi.github.io/demos.html#robocasa) [Reasoning · Ego-Exo MemoryWhere is the wrench usually kept?](https://flex-rsi.github.io/demos.html#ego-exo-memory) [![](https://flex-rsi.github.io/assets/demo/imageedit/E2-014-in.jpg)![](https://flex-rsi.github.io/assets/demo/imageedit/E2-014-after.jpg)Creation · Image EditingRemove the shadow](https://flex-rsi.github.io/demos.html#image-editing)

[![](https://flex-rsi.github.io/assets/reel/visual-search.jpg)Perception · Visual SearchFind small details in large photos](https://flex-rsi.github.io/demos.html#visual-search) [Action · RoboDojoInsert the tubes](https://flex-rsi.github.io/demos.html#robodojo) [![](https://flex-rsi.github.io/assets/demo/imageedit/G2-005-in.jpg)![](https://flex-rsi.github.io/assets/demo/imageedit/G2-005-after.jpg)Creation · Image EditingSwap in sunflowers](https://flex-rsi.github.io/demos.html#image-editing) [Action · RoboLabCube and banana into the bowl](https://flex-rsi.github.io/demos.html#robolab) [![](https://flex-rsi.github.io/assets/reel/arc-agi-2.svg)Reasoning · ARC-AGI-2Infer the rule from examples](https://flex-rsi.github.io/demos.html#arc-agi-2) [Action · RoboCasaA bun and a sausage on each plate](https://flex-rsi.github.io/demos.html#robocasa) [Action · RoboCasaOpen the cabinet](https://flex-rsi.github.io/demos.html#robocasa) [Reconstruction · 3D TrackingKeep each identity across views](https://flex-rsi.github.io/demos.html#3d-tracking) [Perception · Video QualityScore real user videos](https://flex-rsi.github.io/demos.html#video-quality) [Action · RoboDojoThrow the bottles into the dustbin](https://flex-rsi.github.io/demos.html#robodojo) [Reasoning · ARC-AGI-3Clear levels with no instructions](https://flex-rsi.github.io/demos.html#arc-agi-3)

Overview

## How far can a frontier agent improve itself?

Flex-RSI measures how well today's frontier agent systems improve on their own: given a downstream task, the agent
iteratively refines its own harness, from its solution to its tools and prompts, to raise its score within a fixed budget.
Tasks span visual perception and reasoning, robot control, 3D reconstruction and more.


We are actively expanding Flex-RSI with more tasks, tracks and models.

[**–** frontier models](https://flex-rsi.github.io/leaderboard.html) [**–** tasks](https://flex-rsi.github.io/leaderboard.html) [**–** model × task runs](https://flex-rsi.github.io/leaderboard.html) [**–** total RSI rounds](https://flex-rsi.github.io/leaderboard.html)

#### Shared starting point

Begin from a documented task setup and starter solution, then let the agent improve its own approach.

#### Declared budgets

Set limits for time, tokens, API spend or GPU hours, and report the budget with each run.

#### Held-out evaluation

Use validation to guide iteration and reserve test data for the final score.

#### Traceable progress

Record edits, experiments, model calls and outcomes so each run can be understood and repeated.

Tracks

## Where agents improve themselves

The current tasks span six areas, action, reasoning, creation, reconstruction, perception and infra: from robot control and memory over video to image and video generation, 3D scene reconstruction, visual search and a faster video decoder. Flex-RSI is designed to grow as contributors bring new tasks and domains.

7 tasks

### Action

Acting in physical and simulated worlds: planning, controlling robots and moving to gather the information a task needs.

- [Active Search](https://flex-rsi.github.io/leaderboard.html#results/action/active-search)
- [RoboLab](https://flex-rsi.github.io/leaderboard.html#results/action/robolab)
- [LIBERO-MAX](https://flex-rsi.github.io/leaderboard.html#results/action/libero-max)
- [LIBERO-PRO](https://flex-rsi.github.io/leaderboard.html#results/action/libero-pro)
- [RoboDojo](https://flex-rsi.github.io/leaderboard.html#results/action/robodojo)
- [RoboCasa](https://flex-rsi.github.io/leaderboard.html#results/action/robocasa)
- [Embodied-SWE](https://flex-rsi.github.io/leaderboard.html#results/action/embodied-swe)

7 tasks

### Reasoning

Drawing conclusions over several steps: spatial, temporal and logical reasoning about what is observed and what is known.

- [Ego-Exo Memory](https://flex-rsi.github.io/leaderboard.html#results/reasoning/ego-exo-memory)
- [Kinematics](https://flex-rsi.github.io/leaderboard.html#results/reasoning/quantiphy-kinematics)
- [Mass](https://flex-rsi.github.io/leaderboard.html#results/reasoning/quantiphy-mass)
- [ARC-AGI-1](https://flex-rsi.github.io/leaderboard.html#results/reasoning/arc-agi-1)
- [ARC-AGI-2](https://flex-rsi.github.io/leaderboard.html#results/reasoning/arc-agi-2)
- [ARC-AGI-3](https://flex-rsi.github.io/leaderboard.html#results/reasoning/arc-agi-3)
- [Spatial-VSI](https://flex-rsi.github.io/leaderboard.html#results/reasoning/spatial-vsi)

4 tasks

### Creation

Making and editing content: images, scenes and other media produced to precise instructions.

- [Image Editing](https://flex-rsi.github.io/leaderboard.html#results/creation/image-editing)
- [Multi-turn Editing](https://flex-rsi.github.io/leaderboard.html#results/creation/multi-turn-editing)
- [Video Generation](https://flex-rsi.github.io/leaderboard.html#results/creation/video-generation)
- [Text-to-Image](https://flex-rsi.github.io/leaderboard.html#results/creation/t2i)

3 tasks

### Reconstruction

Recovering the structure of the world: 3D and 4D geometry, correspondence and motion from images and video.

- [3D Tracking](https://flex-rsi.github.io/leaderboard.html#results/reconstruction/3d-tracking)
- [Scene from Photo](https://flex-rsi.github.io/leaderboard.html#results/reconstruction/scene-from-photo)
- [Scene from Video](https://flex-rsi.github.io/leaderboard.html#results/reconstruction/scene-from-video)

2 tasks

### Perception

Seeing and understanding: recognising objects, reading fine detail and making sense of whole scenes in images and video.

- [Visual Search](https://flex-rsi.github.io/leaderboard.html#results/perception/visual-search)
- [Video Quality](https://flex-rsi.github.io/leaderboard.html#results/perception/video-quality)

1 task

### Infra

Making the systems that run models faster without changing what they compute: kernels, decoders and serving.

- [VAE Decode](https://flex-rsi.github.io/leaderboard.html#results/infra/vae-decode)

[Leaderboard →](https://flex-rsi.github.io/leaderboard.html) [Bring a task →](https://flex-rsi.github.io/contribute.html)

Contribute

## We welcome more contributions!

Flex-RSI is an evolving benchmark, and it grows with the tasks, baselines and evaluators that the community brings. Contributions of any size are welcome, from a single reproducible run to an entirely new domain.

#### New tasks

A downstream task with a starter solution, data splits and an evaluator, in a domain the benchmark does not yet cover.

#### Model baselines

Runs of further models on existing tasks, under the declared budget and protocol, so that the leaderboard keeps up with new releases.

#### Evaluators and adapters

Stricter or more informative evaluators, and adapters that connect new agent systems to the harness.

#### Protocol feedback

Suggestions on budgets, splits and acceptance rules that make runs fairer and easier to reproduce.

[How to contribute →](https://flex-rsi.github.io/contribute.html) [People →](https://flex-rsi.github.io/people.html)

Affiliations

- ![Adobe](https://flex-rsi.github.io/assets/affiliations/adobe.svg)
- ![Carnegie Mellon University](https://flex-rsi.github.io/assets/affiliations/cmu.svg)
- ![Massachusetts Institute of Technology](https://flex-rsi.github.io/assets/affiliations/mit.svg)
- ![](https://flex-rsi.github.io/assets/affiliations/mit-ibm.svg)MIT-IBM Watson

AI Lab
- ![National University of Singapore](https://flex-rsi.github.io/assets/affiliations/nus.svg)
- ![NVIDIA](https://flex-rsi.github.io/assets/affiliations/nvidia.svg)
- ![Purdue University](https://flex-rsi.github.io/assets/affiliations/purdue.svg)
- ![Texas A&M University](https://flex-rsi.github.io/assets/affiliations/tamu.svg)
- ![University of Cambridge](https://flex-rsi.github.io/assets/affiliations/cambridge.svg)
- ![University of Pennsylvania](https://flex-rsi.github.io/assets/affiliations/upenn.svg)
- ![University of Southern California](https://flex-rsi.github.io/assets/affiliations/usc.svg)
- ![The University of Texas at Austin](https://flex-rsi.github.io/assets/affiliations/utaustin.svg)
- ![University of Toronto](https://flex-rsi.github.io/assets/affiliations/toronto.svg)

Citation

## BibTeX

```
@misc{zhang2026flexrsi,
  title         = {Flex-RSI: Benchmarking Recursive Self-Improvement
                   of Frontier Agents},
  author        = {Zhang, Jingdong and Wang, Jionghao and Yu, Zhengming and
                   Cai, Yancheng and Chow, Wei and Choy, Chris and Dou, Zhiyang and
                   Hua, Hang and Li, Jiachen and Liu, Zhixuan and Wang, Chen and
                   Wei, Songlin and Yang, Siyuan and Yuan, Yu and Zhan, Xiaohang and
                   Zhang, Yucheng and Zheng, Shuhong and Li, Xin and Liu, Lingjie and
                   Matusik, Wojciech and Tu, Zhengzhong and Wang, Wenping},
  year          = {2026},
  eprint        = {2611.08946},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  url           = {https://arxiv.org/abs/2611.08946}
}
```