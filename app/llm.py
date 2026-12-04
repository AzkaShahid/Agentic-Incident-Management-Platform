import httpx

from pydantic import BaseModel

from app.config import (
    OLLAMA_URL,
    LLM_MODEL,
    LLM_TIMEOUT,
)


class LocalLLM:

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
    ) -> BaseModel:

        payload = {
            "model": LLM_MODEL,
            "stream": False,
            "think": False,

            "format": schema.model_json_schema(),

            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],

            "options": {
                "temperature": 0,
                "num_ctx": 8192,
                "num_predict": 1024,
            },
        }

        async with httpx.AsyncClient(
            timeout=LLM_TIMEOUT
        ) as client:

            response = await client.post(
                f"{OLLAMA_URL}/api/chat",
                json=payload,
            )

            response.raise_for_status()

            data = response.json()

        content = data["message"]["content"]

        return schema.model_validate_json(
            content
        )