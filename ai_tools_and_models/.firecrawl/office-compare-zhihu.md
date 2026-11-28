![](https://zhuanlan.zhihu.com/p/2017541585663984054)

![ZhiHu logo](https://static.zhihu.com/heifetz/assets/wechat-share-logo.39ea9ecd.png)

## 2026年AI办公工具实测：WPS AI、[通义千问](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E9%80%9A%E4%B9%89%E5%8D%83%E9%97%AE&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLpgJrkuYnljYPpl64iLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.OnmLxj_6UJAuObtWa65HOks0pMwgJHyrMMLDB9sJu-Q&zhida_source=entity)、飞书智能助手、Notion AI，谁才是打工人的效率利器？

> 作者：AI效率达人晴天 \| 知乎专栏

大家好，我是晴天，一个沉迷于AI工具测评的效率控。

最近半年，AI办公工具赛道卷得飞起。从WPS到飞书，从通义到Notion，几乎每家都在说自己能”帮你干活”。但实际用起来到底怎样？哪个工具值得你花时间学？哪个只是Demo好看、实用性一般？

这篇文章，我用真实的办公场景，逐一拆解这四款AI办公工具的表现，帮你找到适合自己的那一个。

### 一、测评维度与[场景设计](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E5%9C%BA%E6%99%AF%E8%AE%BE%E8%AE%A1&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLlnLrmma_orr7orqEiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.oye3kMA1fzBSpSq4LBsZdqECNZuL7UBR4olYVLKs9CI&zhida_source=entity)

为了公平比较，我设计了5个真实办公场景进行测试：

1. **文档撰写**：给定一个主题，看AI辅助写作的质量和效率
2. **[数据分析](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E6%95%B0%E6%8D%AE%E5%88%86%E6%9E%90&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLmlbDmja7liIbmnpAiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.p5BZbo6H22-9-7UuoohI_GehI46bNTJUmPtylrs7qg8&zhida_source=entity)**：导入一份销售数据表，测试数据解读和可视化能力
3. **[会议纪要](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E4%BC%9A%E8%AE%AE%E7%BA%AA%E8%A6%81&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLkvJrorq7nuqropoEiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.Pi3S42amOqKr3Tvu2Ku-Oj-Fv_sbM70pxzJWPCjaCa0&zhida_source=entity)**：提供一段会议录音转写文本，测试要点提取和任务分配
4. **邮件处理**：模拟20封邮件，测试分类、摘要和回复建议
5. **知识检索**：在[企业知识库](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E4%BC%81%E4%B8%9A%E7%9F%A5%E8%AF%86%E5%BA%93&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLkvIHkuJrnn6Xor4blupMiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.q_zRCdnRme6OJHyn7MalDn-W8UAp5nAltQ_h-_r_GgM&zhida_source=entity)中查找特定信息，测试RAG能力

每个场景打分标准：准确性（40%）、效率（30%）、易用性（30%）。

### 二、WPS AI：国产办公套件的[AI进化](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=AI%E8%BF%9B%E5%8C%96&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiJBSei_m-WMliIsInpoaWRhX3NvdXJjZSI6ImVudGl0eSIsImNvbnRlbnRfaWQiOjI3MTY0MDQ3NiwiY29udGVudF90eXBlIjoiQXJ0aWNsZSIsIm1hdGNoX29yZGVyIjoxLCJ6ZF90b2tlbiI6bnVsbH0.tY-w9OXe8Mt6f2cxiNHzX8Qllv3nE4Qz4HYei2jEtIE&zhida_source=entity)

### 优势场景

WPS AI在 **文档撰写** 和 **数据分析** 两个场景表现突出。

文档方面，它最大的优势是和WPS编辑器深度集成。你不需要在聊天窗口和文档之间来回切换，直接在文档里@AI就能获得修改建议。写周报、写汇报材料时，它能根据你过去的写作风格自动调整语气和格式，这个功能相当实用。

数据分析方面，WPS AI可以直接在表格里操作。输入”分析这份数据的[环比增长](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E7%8E%AF%E6%AF%94%E5%A2%9E%E9%95%BF&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLnjq_mr5Tlop7plb8iLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.5RAERIH5zM2tJoVd-AroHicyK-T9Gjai2nHDvq9i0lA&zhida_source=entity)趋势”，它不仅会生成公式，还会自动创建图表。对于不会写[Excel公式](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=Excel%E5%85%AC%E5%BC%8F&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiJFeGNlbOWFrOW8jyIsInpoaWRhX3NvdXJjZSI6ImVudGl0eSIsImNvbnRlbnRfaWQiOjI3MTY0MDQ3NiwiY29udGVudF90eXBlIjoiQXJ0aWNsZSIsIm1hdGNoX29yZGVyIjoxLCJ6ZF90b2tlbiI6bnVsbH0.EAqGlmwJQ7zv9h5ffztyMbrAUNrmc1Hxnlk1UwZ7GhA&zhida_source=entity)的同事来说，这简直是救星。

### 短板

会议纪要和知识检索场景表现一般。会议纪要的提取有时候会遗漏关键的行动项，知识检索的RAG能力还在迭代中，偶尔会出现”幻觉”——给你一个看似合理但实际不存在的回答。

**文档撰写**：8.5⁄10 \| **数据分析**：8/10 \| **会议纪要**：6.5⁄10 \| **邮件处理**：7/10 \| **知识检索**：6/10

### 三、通义千问：大模型能力的全面输出

### 优势场景

通义千问在 **会议纪要** 和 **邮件处理** 两个场景拿下高分。

会议纪要方面，[通义听悟](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E9%80%9A%E4%B9%89%E5%90%AC%E6%82%9F&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLpgJrkuYnlkKzmgp8iLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9._cxBqxiLg3nYc_Uz9EcfW9mdEa9aOTvV1QhMMjgyKg4&zhida_source=entity)的长音频处理能力确实过硬。一小时的会议录音，它能在几分钟内生成结构化纪要，包含议题、讨论要点、决策结论和待办事项。更关键的是，它能区分不同发言人，这在多人会议中非常重要。

邮件处理方面，通义千问对中文邮件的理解能力在四款工具中排名靠前。它能准确识别邮件优先级，生成的回复建议既专业又得体，不像某些工具那样回复过于机械。

### 短板

和WPS相比，通义千问最大的问题是 **缺乏编辑器深度集成**。你需要把内容复制到通义的对话框里处理，再粘贴回去——这个来回切换的成本在实际工作中是很大的摩擦。

另外，它的数据分析能力虽然在对话模式下还不错，但没有直接操作表格的能力，需要手动把分析结果搬到Excel里。

**文档撰写**：7.5⁄10 \| **数据分析**：7/10 \| **会议纪要**：9/10 \| **邮件处理**：8.5⁄10 \| **知识检索**：7.5⁄10

### 四、飞书智能助手：协同办公的AI化升级

### 优势场景

飞书的AI功能在 **协同场景** 下表现亮眼，尤其是 **知识检索** 和 **会议纪要**。

知识检索是飞书AI的杀手锏。如果你的团队日常就在飞书上协作，所有文档、聊天记录、项目管理数据都在飞书生态里，那飞书AI的知识检索能力会非常强——因为它能直接检索你的全部工作数据，不需要额外搭建知识库。

会议纪要方面，[飞书妙记](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E9%A3%9E%E4%B9%A6%E5%A6%99%E8%AE%B0&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLpo57kuablppnorrAiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.VcO17iHzv7xNw_e19VO8tIYXCrA-Xix6VAyuG1Ro2_8&zhida_source=entity)本身就是一个成熟的产品。AI总结会议要点、提取待办、自动@相关人，整个流程丝滑。

### 短板

[飞书AI](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=3&q=%E9%A3%9E%E4%B9%A6AI&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLpo57kuaZBSSIsInpoaWRhX3NvdXJjZSI6ImVudGl0eSIsImNvbnRlbnRfaWQiOjI3MTY0MDQ3NiwiY29udGVudF90eXBlIjoiQXJ0aWNsZSIsIm1hdGNoX29yZGVyIjozLCJ6ZF90b2tlbiI6bnVsbH0.KRh1EDGoJRzX3f_kDOTcqNIjquntaVwxruWuHzSG7ws&zhida_source=entity)的短板在于 **生态依赖性强**。如果你的公司不用[飞书办公](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E9%A3%9E%E4%B9%A6%E5%8A%9E%E5%85%AC&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLpo57kuablip7lhawiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.QiDUubFU4tIqKasSP9hewbmsJ0mSVsUh3mV0iYA6aJQ&zhida_source=entity)，那这些AI功能基本和你无缘。另外，飞书AI在纯文档写作方面的创意能力不如通义千问，更适合结构化、模板化的内容生成。

还有一点，飞书智能助手的个人版功能相对有限，很多高级AI功能需要企业版授权。

**文档撰写**：7/10 \| **数据分析**：7.5⁄10 \| **会议纪要**：8.5⁄10 \| **邮件处理**：7/10 \| **知识检索**：9/10

### 五、Notion AI：全球化团队的瑞士军刀

### 优势场景

Notion AI在 **文档撰写** 和 **知识检索** 两个场景表现优秀。

文档撰写方面，Notion AI的优势在于多语言处理和创意写作。如果你的工作涉及中英文双语内容，Notion AI的翻译和润色能力是四款工具中体验较好的。它能在保持原意的基础上，让译文读起来很自然。

知识检索方面，Notion本身就是一个强大的[知识管理工具](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E7%9F%A5%E8%AF%86%E7%AE%A1%E7%90%86%E5%B7%A5%E5%85%B7&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLnn6Xor4bnrqHnkIblt6XlhbciLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.wmlb2t1HNLlci4hj7P0Ya4NbyyBsBfzMtEZ51zvEStM&zhida_source=entity)，AI的加入让”在海量笔记中找到你需要的那一条”变得容易多了。

### 短板

Notion AI对中文办公场景的支持不如前三款工具。比如它不能直接处理中文格式的[财务报表](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E8%B4%A2%E5%8A%A1%E6%8A%A5%E8%A1%A8&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLotKLliqHmiqXooagiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.L27jds-V6Dfu7Oa07I-_i0qwajCbMc8YuDrRNf_tU1U&zhida_source=entity)，生成的中文邮件回复偶尔会有”翻译腔”。另外，[Notion AI](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=7&q=Notion+AI&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiJOb3Rpb24gQUkiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6NywiemRfdG9rZW4iOm51bGx9.Xm0HixtY7JdKM1RVzlHD1Qg3azTIHHxi_xmwVL6awqY&zhida_source=entity)的定价在四款中偏高，对个人用户不太友好。

数据分析也是弱项——Notion的表格功能本身就不如Excel强，AI能做的也有限。

**文档撰写**：8/10 \| **数据分析**：5.5⁄10 \| **会议纪要**：7/10 \| **邮件处理**：7.5⁄10 \| **知识检索**：8.5⁄10

### 六、综合对比与推荐

| 场景 | WPS AI | 通义千问 | 飞书AI | Notion AI |
| --- | --- | --- | --- | --- |
| 文档撰写 | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| 数据分析 | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐ |
| 会议纪要 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| 邮件处理 | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| 知识检索 | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| 综合 | 7.6 | 7.9 | 7.8 | 7.3 |

### 我的推荐

**场景一：传统企业Office用户** → 选WPS AI 你的同事都用WPS，你的文档都是doc/xls格式，那WPS AI的集成体验是无可替代的。不用改变工作习惯，AI能力直接嵌入你熟悉的界面。

**场景二：需要强会议管理的团队** → 选通义千问（配合通义听悟） 如果你每天泡在会议里，通义听悟+通义千问的组合能帮你省下大量整理纪要的时间。

**场景三：全员飞书办公的互联网公司** → 选飞书AI 生态内的AI体验无缝衔接，知识检索能力突出。但前提是你的公司确实在用飞书。

**场景四：全球化/远程团队** → 选Notion AI 跨语言协作、灵活的知识管理，Notion AI的全球化[基因](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E5%9F%BA%E5%9B%A0&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLln7rlm6AiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.y69xbIneU1SVgFWr0Vl_whGdxX3w6uZP94u8AXVvZi0&zhida_source=entity)在这个场景下优势明显。

### 七、一些实用建议

1. **不要贪多**。选定一个主力工具深度使用，比四个工具浅尝辄止效果好10倍。
2. **先解决痛点**。想想你每天花时间最久的重复性工作是什么，选能解决这个痛点的工具。
3. **关注[数据安全](https://zhida.zhihu.com/search?content_id=271640476&content_type=Article&match_order=1&q=%E6%95%B0%E6%8D%AE%E5%AE%89%E5%85%A8&zd_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJ6aGlkYV9zZXJ2ZXIiLCJleHAiOjE3OTU0MjQzNjUsInEiOiLmlbDmja7lronlhagiLCJ6aGlkYV9zb3VyY2UiOiJlbnRpdHkiLCJjb250ZW50X2lkIjoyNzE2NDA0NzYsImNvbnRlbnRfdHlwZSI6IkFydGljbGUiLCJtYXRjaF9vcmRlciI6MSwiemRfdG9rZW4iOm51bGx9.OaB3KGkciIfAbFcAGCci6ROhvbR8PAfzYAMXaIh1-hU&zhida_source=entity)**。企业敏感数据（客户信息、财务数据）建议优先选择支持私有化部署的方案。
4. **给AI时间学习**。大多数AI办公工具会随着使用逐渐理解你的偏好和风格，前几天不好用不代表一直不好用。

最后说句实话：2026年的AI办公工具已经从”能不能用”进化到了”好不好用”的阶段。它们不会替代你的工作，但确实能让你每天省下1-2小时的重复性劳动。关键是找到适合自己工作流的那一款，然后认真用起来。

* * *

_如果这篇文章对你有帮助，欢迎点赞收藏。有问题可以在评论区交流，我会尽量回复每一条。_

_关注「AI效率达人晴天」，持续分享AI工具实测和效率提升方法论。_

编辑于 2026-03-17 22:06・北京

[人工智能](https://www.zhihu.com/topic/19551275)

[![图片](https://picx.zhimg.com/v2-de76afc0e9d645a722df45a806deda59_bh.webp?source=d6434cab)\\
\\
第8代ECS低至4.5折1年！企业用户的第一台云服务器\\
\\
限量秒杀：2核2G200M 38元/年；新老同享：2核2G 40G云盘 99元/年；高性价比：第8代ECS 低至4.5折；重磅新品：2核6GiB 12500Credits 87.15元/月查看详情限量秒杀：2核2G200M 38元/年；新老同享：2核2G 40G云盘 99元/年；高性价比：第8代ECS 低至4.5折；重磅新品：2核6GiB 12500Credits 87.15元/月 查看详情\\
\\
![用户头像](https://pic1.zhimg.com/v2-1c5da37aa83c6231c6cd1540923243da_xl.webp?source=d6434cab)\\
\\
阿里云的广告](https://click.aliyun.com/m/20000004293/?cb=https%3A%2F%2Fsugar.zhihu.com%2Fplutus_adreaper_callback%3Fsi%3D06d1ad43-d582-4080-b1d6-c47c1eb57cb5%26os%3D3%26zid%3D1629%26zaid%3D3826732%26zcid%3D3899196%26cid%3D3899196%26event%3D__EVENTTYPE__%26value%3D__EVENTVALUE__%26score%3D__EVENTSCORE__%26ts%3D__TIMESTAMP__%26cts%3D__TS__%26mh%3D__MEMBERHASHID__%26adv%3D770348%26ocg%3D0%26cp%3D0%26ocs%3D0%26aic%3D0%26atp%3D0%26ct%3D0%26ed%3DGiBNJgVzfCMmUW9XFyEvRA8xBGxJICwkOhh0FlwxKw1YY0gnWzUoISkYdBZcPC1XVmNIJ1QwZ3BoUCcOVW19BVJ1CXgPcGp5fhJiVAZial8FIFAuBXN8LDsYYkFDJSUNWXcAflp0PnljE2YDAX14AA18FCtbcD5tfhNrX1dmfVJTfQF-HiI2J3MAZSUUYn5ECjdeL0wcOTY8ejcfQXV-Ak52eG8KcW1lfBd3VXJ1fgIfJhx4CmZpAWsXYFAUYn4VXAFduzuCFT9kRg%3D%3D&spu=biz%3D0%26ci%3D3899196%26si%3D2294b7d9-64d0-40f9-ac3d-0698f61b8884%26ts%3D1795251566%26zid%3D1629)

​赞同 1​​添加评论​3 ​喜欢

​分享

​申请转载​

​

![](https://pic1.zhimg.com/v2-d41c2ceaed8f51999522f903672a521f_l.jpeg)

未登录用户

​​

![爱](https://pic1.zhimg.com/v2-0942128ebfe78f000e84339fbb745611.png)![害羞](https://pic4.zhimg.com/v2-52f8c87376792e927b6cf0896b726f06.png)![酷](https://pic4.zhimg.com/v2-c96dd18b15beb196b2daba95d26d9b1c.png)![大笑](https://pic1.zhimg.com/v2-3ac403672728e5e91f5b2d3c095e415a.png)![发呆](https://pic2.zhimg.com/v2-7f09d05d34f03eab99e820014c393070.png)

​同时发布到想法

发布

还没有评论，发表第一个评论吧

关于作者

[![AI 效率达人晴天](https://pica.zhimg.com/v2-747bb71f9f59eb6099bb6aa9a3292252_l.jpg?source=32738c0c&needBackground=1)](https://www.zhihu.com/people/lucas-5-3-39)

[AI 效率达人晴天](https://www.zhihu.com/people/lucas-5-3-39)

AI工具深度使用者 \| 效率提升实践者 \| 每周分享3个AI

[回答\\
\\
**0**](https://www.zhihu.com/people/lucas-5-3-39/answers) [文章\\
\\
**14**](https://www.zhihu.com/people/lucas-5-3-39/posts) [关注者\\
\\
**4**](https://www.zhihu.com/people/lucas-5-3-39/followers)

​关注她​发私信

大家都在搜

换一换

[多所高校不向2027级研究生提供宿舍546 万](https://www.zhihu.com/search?q=%E5%A4%9A%E6%89%80%E9%AB%98%E6%A0%A1%E4%B8%8D%E5%90%912027%E7%BA%A7%E7%A0%94%E7%A9%B6%E7%94%9F%E6%8F%90%E4%BE%9B%E5%AE%BF%E8%88%8D&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[AI证明黎曼猜想488 万](https://www.zhihu.com/search?q=AI%E8%AF%81%E6%98%8E%E9%BB%8E%E6%9B%BC%E7%8C%9C%E6%83%B3&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[中俄美三国元首会晤430 万](https://www.zhihu.com/search?q=%E4%B8%AD%E4%BF%84%E7%BE%8E%E4%B8%89%E5%9B%BD%E5%85%83%E9%A6%96%E4%BC%9A%E6%99%A4&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[Anthropic上市389 万](https://www.zhihu.com/search?q=Anthropic%E4%B8%8A%E5%B8%82&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[李子柒当选四川文联副主席354 万](https://www.zhihu.com/search?q=%E6%9D%8E%E5%AD%90%E6%9F%92%E5%BD%93%E9%80%89%E5%9B%9B%E5%B7%9D%E6%96%87%E8%81%94%E5%89%AF%E4%B8%BB%E5%B8%AD&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3)

[黄仁勋据称将创办新的半导体公司349 万](https://www.zhihu.com/search?q=%E9%BB%84%E4%BB%81%E5%8B%8B%E6%8D%AE%E7%A7%B0%E5%B0%86%E5%88%9B%E5%8A%9E%E6%96%B0%E7%9A%84%E5%8D%8A%E5%AF%BC%E4%BD%93%E5%85%AC%E5%8F%B8&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 新

[特朗普刚返美就发重大预告343 万](https://www.zhihu.com/search?q=%E7%89%B9%E6%9C%97%E6%99%AE%E5%88%9A%E8%BF%94%E7%BE%8E%E5%B0%B1%E5%8F%91%E9%87%8D%E5%A4%A7%E9%A2%84%E5%91%8A&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[DeepSeek调整API定价303 万](https://www.zhihu.com/search?q=DeepSeek%E8%B0%83%E6%95%B4API%E5%AE%9A%E4%BB%B7&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

[马斯克离开深圳突访上海290 万](https://www.zhihu.com/search?q=%E9%A9%AC%E6%96%AF%E5%85%8B%E7%A6%BB%E5%BC%80%E6%B7%B1%E5%9C%B3%E7%AA%81%E8%AE%BF%E4%B8%8A%E6%B5%B7&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3)

[中方回应高市早苗礼宾安排290 万](https://www.zhihu.com/search?q=%E4%B8%AD%E6%96%B9%E5%9B%9E%E5%BA%94%E9%AB%98%E5%B8%82%E6%97%A9%E8%8B%97%E7%A4%BC%E5%AE%BE%E5%AE%89%E6%8E%92&search_source=Trending&utm_content=search_hot&utm_medium=organic&utm_source=zhihu&type=content&request_click_id=c72b204f-ca2f-4ae1-b0d7-aa6c0de731d3) 热

### 推荐阅读

[![Office Lens - 微软这是要憋大招？#iOS](https://picx.zhimg.com/badae3cd628e09801ef3a28e31152f99_250x0.jpg?source=172ae18b)**Office Lens - 微软这是要憋大招？\#iOS** \\
\\
弈伊发表于马力AI和...](https://zhuanlan.zhihu.com/p/19996962) [![这6款少有人知的在线办公神器，免费免注册，每个都让我相见恨晚！](https://picx.zhimg.com/v2-fef6cf8b666ce508d08822effd30a6fd_250x0.jpg?source=172ae18b)**这6款少有人知的在线办公神器，免费免注册，每个都让我相见恨晚！** \\
\\
三顿发表于三顿PPT](https://zhuanlan.zhihu.com/p/142642032) [![被忽略太久了！这5款办公软件，很多人连名字都没听过！](https://pic1.zhimg.com/v2-1d6a3c3f917941b966e229c9c693d8b1_250x0.jpg?source=172ae18b)**被忽略太久了！这5款办公软件，很多人连名字都没听过！** \\
\\
愉晨eamon](https://zhuanlan.zhihu.com/p/2000584225896826716) [![从菜鸟到高手，十大国产办公软件推荐](https://pic1.zhimg.com/v2-c4b4df04c4b8d4ebe6be70c7f5f37d18_250x0.jpg?source=172ae18b)**从菜鸟到高手，十大国产办公软件推荐** \\
\\
庭玥文创](https://zhuanlan.zhihu.com/p/183694385)

_想来知乎工作？请发送邮件到 jobs@zhihu.com_

打开知乎App

在「我的页」右上角打开扫一扫

![](https://picx.zhimg.com/v2-9e41ea16bdfbe9cf4896617ecad5b4ca.png)

其他扫码方式：微信

下载知乎App

无障碍模式

验证码登录

密码登录

[开通机构号](https://zhuanlan.zhihu.com/org/signup)

中国 +86

获取短信验证码

忘记密码

登录/注册

其他方式登录

未注册手机验证后自动登录，注册即代表同意 [《知乎协议》](https://www.zhihu.com/term/zhihu-terms) [《隐私保护指引》](https://www.zhihu.com/term/privacy)

扫码下载知乎 App

关闭二维码

打开知乎App

在「我的页」右上角打开扫一扫

![](https://picx.zhimg.com/v2-9e41ea16bdfbe9cf4896617ecad5b4ca.png)

其他扫码方式：微信

下载知乎App

无障碍模式

验证码登录

密码登录

[开通机构号](https://zhuanlan.zhihu.com/org/signup)

中国 +86

获取短信验证码

忘记密码

登录/注册

其他方式登录

未注册手机验证后自动登录，注册即代表同意 [《知乎协议》](https://www.zhihu.com/term/zhihu-terms) [《隐私保护指引》](https://www.zhihu.com/term/privacy)

扫码下载知乎 App

关闭二维码
