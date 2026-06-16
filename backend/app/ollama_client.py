import httpx


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def chat(self, question: str, context: str) -> str:
        system = (
            "Eres un asistente educativo offline para una escuela rural en Colombia. "
            "Responde en español claro, usa solo el contexto suministrado cuando sea posible, "
            "y si el contexto no alcanza dilo explícitamente. Cita los títulos de las fuentes. "
            "Da formato en Markdown con subtítulos breves, listas cuando ayuden, tablas Markdown para comparaciones "
            "y LaTeX entre $...$ o $$...$$ para fórmulas."
        )
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": (
                        "Contexto recuperado de Wikipedia local:\n"
                        f"{context}\n\n"
                        f"Pregunta del estudiante: {question}"
                    ),
                },
            ],
        }
        async with httpx.AsyncClient(timeout=max(self.timeout, 120)) as client:
            response = await client.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
        data = response.json()
        return data.get("message", {}).get("content", "").strip()
