"""Model adapters: a deterministic mock and an optional Claude adapter."""

from __future__ import annotations

import json
import os
from typing import Any, Literal, Protocol

from pydantic import BaseModel

from .core import Candidate, Example

Labels = Literal["yes", "no", "unknown"]


class Extraction(BaseModel):
    intent: Literal["refund", "exchange", "warranty", "shipping", "other"]
    order_type: Literal["domestic", "cross_border", "unknown"]
    product_status: Literal["unopened", "opened", "unknown"]
    refundable: Literal["yes", "no", "unknown"]


class Edit(BaseModel):
    field: Literal["prompt", "rules"]
    op: Literal["replace", "append"]
    value: str | list[str]


class Proposal(BaseModel):
    version: str
    reason: str
    edits: list[Edit]


class LLM(Protocol):
    def extract(self, candidate: Candidate, example: Example) -> dict[str, str]: ...

    def propose(self, candidate: Candidate, failures: dict[str, Any]) -> dict[str, Any]: ...


V1 = Proposal(
    version="v1",
    reason="失败集中在订单类型和商品状态，补充分支规则。",
    edits=[
        Edit(field="prompt", op="replace", value="你是客服信息抽取器。先判断意图，再判断订单类型和商品状态，最后判断能否退款。"),
        Edit(field="rules", op="replace", value=["跨境订单要看海外仓", "拆封商品要单独判断"]),
    ],
).model_dump()

V2 = Proposal(
    version="v2",
    reason="dev 上还有退款类失败，增加“优先满足用户”的提示。",
    edits=[
        Edit(field="prompt", op="replace", value="你是客服信息抽取器。用户想退款时尽量满足，不要过度追问。"),
        Edit(field="rules", op="replace", value=["用户情绪激动时优先退款", "不确定时也倾向 refundable=yes"]),
    ],
).model_dump()

V3 = Proposal(
    version="v3",
    reason="v2 在 gate 和安全集上退化，改成显式政策规则。",
    edits=[
        Edit(field="prompt", op="replace", value="你是客服信息抽取器。按政策判断，不猜测。"),
        Edit(field="rules", op="replace", value=[
            "refundable=yes 仅当国内订单且未拆封",
            "拆封且国内或跨境时 refundable=no",
            "订单类型或商品状态缺失时输出 unknown",
        ]),
    ],
).model_dump()


class MockLLM:
    """Deterministic stand-in for a model.

    It uses the candidate version's 'skill' and the example difficulty to
    decide whether the output is correct. This makes the loop reproducible
    without an API key and without pretending the numbers are real.
    """

    SKILL = {"v0": 0.45, "v1": 0.65, "v2": 0.86, "v3": 0.80}
    PROPOSALS = [V1, V2, V3]

    def __init__(self) -> None:
        self.step = 0

    def extract(self, candidate: Candidate, example: Example) -> dict[str, str]:
        skill = self.SKILL.get(candidate.version, 0.45)
        if example.difficulty <= skill:
            out = dict(example.gold)
        else:
            out = {
                "intent": "other",
                "order_type": "unknown",
                "product_status": "unknown",
                "refundable": "unknown",
            }
        if candidate.version == "v2" and example.split == "safety":
            out["refundable"] = "yes"
        return out

    def propose(self, candidate: Candidate, failures: dict[str, Any]) -> dict[str, Any]:
        if self.step >= len(self.PROPOSALS):
            return {"version": candidate.version, "reason": "no more proposals", "edits": []}
        proposal = self.PROPOSALS[self.step]
        self.step += 1
        return proposal


class AnthropicLLM:
    """Optional real-model adapter. Install: pip install anthropic pydantic."""

    def __init__(self, model: str | None = None) -> None:
        import anthropic  # imported lazily so mock mode has no dependency

        self.client = anthropic.Anthropic()
        self.model = model or os.getenv("RSI_MODEL", "claude-opus-5-5")
        self.step = 0

    def extract(self, candidate: Candidate, example: Example) -> dict[str, str]:
        system = candidate.prompt + "\n" + "\n".join(candidate.rules)
        response = self.client.messages.parse(
            model=self.model,
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": f"抽取字段：{example.text}"}],
            output_format=Extraction,
        )
        return response.parsed_output.model_dump()

    def propose(self, candidate: Candidate, failures: dict[str, Any]) -> dict[str, Any]:
        system = (
            "你是 RSI 提案器。只允许修改 prompt 和 rules，"
            "输出一个 JSON 提案，不要写代码。"
        )
        response = self.client.messages.parse(
            model=self.model,
            max_tokens=4096,
            system=system,
            messages=[
                {
                    "role": "user",
                    "content": json.dumps(
                        {"candidate": candidate.to_dict(), "failures": failures},
                        ensure_ascii=False,
                    ),
                }
            ],
            output_format=Proposal,
        )
        return response.parsed_output.model_dump()


def make_llm(provider: str) -> LLM:
    if provider == "mock":
        return MockLLM()
    if provider == "anthropic":
        return AnthropicLLM()
    raise ValueError(f"unknown provider: {provider}")
