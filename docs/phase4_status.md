# Phase 4 status

## Implemented

- Provider-independent summarization service
- Ollama chat adapter
- Explicit OpenAI-compatible cloud endpoint adapter
- No-LLM fallback
- Role-specific summary types
- Grounded source context construction
- Summary source references
- Summary history storage
- User-scoped summary history
- Audit logging
- Professional-verification warnings

## Provider configuration

Default is `LLM_PROVIDER=none`. No model is contacted unless configured explicitly.

Ollama example:

```text
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:0.5b
```

Explicit cloud-compatible endpoint example:

```text
LLM_PROVIDER=cloud
CLOUD_LLM_BASE_URL=https://configured-compatible-endpoint.example/v1
CLOUD_LLM_API_KEY=<explicit-configuration>
CLOUD_LLM_MODEL=<explicit-model>
```

The cloud adapter never silently chooses a provider or paid API. Missing endpoints remain in no-provider or unavailable state.

## Safety

The service does not prescribe medication or independently recommend treatment. It sends only already-authorized retrieval context, and it explicitly requires source grounding and uncertainty preservation.
