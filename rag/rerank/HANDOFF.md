# HANDOFF — RAG 重排工程实践

## 一句话

把检索系列第九章「重排」扩写成一篇可独立发布的单篇深度文章，配套公众号版、5 张配图和构建脚本。

## 交付物

| 文件 | 用途 | 状态 |
| --- | --- | --- |
| `RAG-重排工程实践.md` | 技术长文，8412 汉字 / 22 表 / 16 代码块 / 24 文献 | 完成 |
| `wechat/article.md` | 公众号单篇，3964 汉字 / 14 表 / 6 代码块 / 5 图 / 17 文献 | 完成 |
| `wechat/article.html` | 内联样式 HTML，430px 已验证 | 生成物 |
| `wechat/images/fig01–05.png` | 5 张 1500px 2x 配图 | 完成 |
| `wechat/build_wechat.py` | Markdown → HTML | 完成 |
| `wechat/make_diagrams.py` | 生成 5 张 SVG | 完成 |
| `wechat/render_diagrams.py` | SVG → PNG | 完成 |

## 文章结构

长文 13 章：

1. 引言：重排是排序问题，不是召回问题
2. 基本概念：相关性、候选集与排序质量
3. Cross-encoder
4. Late interaction 与多向量重排
5. LLM rerank
6. 训练一个重排模型
7. 选型：模型、语言与文档类型
8. 级联重排与工程实现
9. 分数校准、阈值与多样性
10. 评估与上线
11. 常见误区
12. 趋势
13. 总结：默认方案

公众号版 6 节：

1. 重排救不回没召回的文档
2. 三类重排器
3. 训练重排器，难点在数据
4. 级联
5. 分数校准
6. 评估与默认方案

## 验证结果

430px 视口检查：

```text
images: [1500, 1500, 1500, 1500, 1500]
tableOverflow: 0
links: 0
classes: 0
bodyScroll: 430
h1: 1
darkBlocks: 6
pre: 0
code: 0
tables: 14
```

配图已逐张检查：无文字重叠、文本溢出、箭头压框。

## 未完成

1. 真实公众号编辑器粘贴测试；
2. 封面图（建议 2.35:1）；
3. 真实手机预览；
4. Git 提交；
5. 可选：在检索系列 README 或根目录索引中加入本文链接。

## 如何继续

```bash
cd rag/rerank/wechat
python3 build_wechat.py       # 重新生成 HTML
python3 make_diagrams.py      # 重新生成 SVG
python3 render_diagrams.py    # 重新生成 PNG
```

修改原则：

- 长文只改 `RAG-重排工程实践.md`；
- 公众号只改 `wechat/article.md`，再跑构建；
- 不要直接改 HTML 和 PNG；
- 改字数、图表数、文献数后，同步更新 `README.md`、`CLAUDE.md` 和本文件。
