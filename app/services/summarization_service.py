from __future__ import annotations

import httpx

from app.core.config import get_settings


SYSTEM_PROMPT = """You are an educational medical-record summarization assistant.
Use only the supplied authorized source excerpts.
Do not invent diagnoses, treatments, prescriptions, medication recommendations,
patient facts, dates, units, or missing information.
Preserve uncertainty and conflicting records.
Identify missing information clearly.
Do not prescribe medication or recommend treatment.
Label the response as AI-generated.
Include source identifiers and the exact supporting excerpts by reference number.
End with a professional-verification warning.
"""


ROLE_INSTRUCTIONS = {
    "GENERAL": "Summarize available authorized medical history, laboratory information, prescriptions, discharge summaries, and allergies.",
    "DOCTOR": "Produce a doctor-oriented summary of relevant authorized clinical records.",
    "NURSE": "Produce a nursing-oriented summary of authorized vitals, permitted care records, history, and medication information.",
    "PHARMACIST": "Produce a pharmacist-oriented summary of authorized medication records, prescriptions, and allergy information.",
    "INSURANCE": "Summarize only authorized insurance and billing records.",
}


class SummarizationResult:
    def __init__(self, text: str, model_name: str, provider: str) -> None:
        self.text = text
        self.model_name = model_name
        self.provider = provider


class SummarizationService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def summarize(
        self,
        summary_type: str,
        authorized_context: str,
        source_count: int,
    ) -> SummarizationResult:
        provider = self.settings.llm_provider.strip().lower()
        if source_count == 0:
            return SummarizationResult(
                "No authorized source records were retrieved. An AI summary was not generated.",
                "none",
                "NO_AUTHORIZED_SOURCES",
            )

        if provider in {"none", "", "disabled"}:
            return SummarizationResult(
                "AI summarization is unavailable because no LLM provider is configured. "
                "Authorized original records and excerpts remain available below.",
                "none",
                "NO_LLM_CONFIGURED",
            )

        instruction = ROLE_INSTRUCTIONS.get(summary_type, ROLE_INSTRUCTIONS["GENERAL"])
        user_prompt = (
            f"{instruction}\n\n"
            "Create an AI-generated summary grounded only in these sources:\n\n"
            f"{authorized_context}\n\n"
            "Do not claim information that is absent."
        )

        if provider == "ollama":
            return self._summarize_ollama(user_prompt)
        if provider == "cloud":
            return self._summarize_cloud(user_prompt)

        return SummarizationResult(
            f"AI summarization is unavailable because provider '{provider}' is not supported.",
            "none",
            "UNSUPPORTED_PROVIDER",
        )

    def _summarize_ollama(self, user_prompt: str) -> SummarizationResult:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    url,
                    json={
                        "model": self.settings.ollama_model,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        "stream": False,
                        "options": {"temperature": 0.1},
                    },
                )
                response.raise_for_status()
                message = response.json().get("message", {})
                content = str(message.get("content", "")).strip()
        except (httpx.HTTPError, ValueError) as exc:
            return SummarizationResult(
                f"AI summarization is unavailable because Ollama could not be reached or returned invalid data: {exc}",
                self.settings.ollama_model,
                "OLLAMA_UNAVAILABLE",
            )
        if not content:
            return SummarizationResult(
                "AI summarization is unavailable because Ollama returned no summary text.",
                self.settings.ollama_model,
                "OLLAMA_EMPTY",
            )
        return SummarizationResult(content, self.settings.ollama_model, "OLLAMA")

    def _summarize_cloud(self, user_prompt: str) -> SummarizationResult:
        if not self.settings.cloud_llm_base_url or not self.settings.cloud_llm_model:
            return SummarizationResult(
                "AI summarization is unavailable because an explicit cloud endpoint and model are not configured.",
                "none",
                "CLOUD_NOT_CONFIGURED",
            )
        headers = {"Content-Type": "application/json"}
        if self.settings.cloud_llm_api_key:
            headers["Authorization"] = f"Bearer {self.settings.cloud_llm_api_key}"
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    f"{self.settings.cloud_llm_base_url.rstrip('/')}/chat/completions",
                    headers=headers,
                    json={
                        "model": self.settings.cloud_llm_model,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.1,
                    },
                )
                response.raise_for_status()
                choices = response.json().get("choices", [])
                content = str(choices[0].get("message", {}).get("content", "")).strip()
        except (httpx.HTTPError, ValueError, IndexError, KeyError) as exc:
            return SummarizationResult(
                f"AI summarization is unavailable because the configured cloud endpoint failed: {exc}",
                self.settings.cloud_llm_model,
                "CLOUD_UNAVAILABLE",
            )
        if not content:
            return SummarizationResult(
                "AI summarization is unavailable because the configured cloud endpoint returned no summary text.",
                self.settings.cloud_llm_model,
                "CLOUD_EMPTY",
            )
        return SummarizationResult(content, self.settings.cloud_llm_model, "CLOUD")
