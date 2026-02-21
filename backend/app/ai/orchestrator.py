from __future__ import annotations

from app.ai.client import OpenAIClient
from app.ai.schemas import AIOrchestrationOutput, DraftOutput, DraftRequest


class AIOrchestrator:
    def __init__(self) -> None:
        self.client = OpenAIClient()

    async def classify_extract_propose(
        self,
        normalized_text: str,
        sources: list[dict[str, str]] | None = None,
    ) -> AIOrchestrationOutput:
        raw = await self.client.run_structured_prompt(normalized_text, sources=sources)
        try:
            return AIOrchestrationOutput.model_validate(raw)
        except Exception:
            return AIOrchestrationOutput(
                classification="question",
                confidence=0.0,
                notes="needs_review",
            )

    async def generate_draft(self, request: DraftRequest) -> DraftOutput:
        return await self.client.generate_draft(request)
