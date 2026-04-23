from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .llm import LLMClient
from .schemas import (
    AnalyzeStyleRequest,
    AnalyzeStyleResponse,
    GeneratePostRequest,
    GeneratePostResponse,
    StyleProfile,
)

app = FastAPI(title="LinkedIn Style Post Generator API", version="0.2.0")
llm = LLMClient()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "mode": "mock" if llm.mock_mode else "openai", "model": llm.model}


@app.post("/analyze-style", response_model=AnalyzeStyleResponse)
def analyze_style(payload: AnalyzeStyleRequest) -> AnalyzeStyleResponse:
    try:
        style_dict = llm.analyze_style(payload.posts)
        profile = StyleProfile(**style_dict)
        return AnalyzeStyleResponse(style_profile=profile)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Style analysis failed: {exc}") from exc


@app.post("/generate-post", response_model=GeneratePostResponse)
def generate_post(payload: GeneratePostRequest) -> GeneratePostResponse:
    try:
        post = llm.generate_post(
            topic=payload.topic,
            tone=payload.tone,
            length=payload.length,
            style_profile=payload.style_profile,
        )
        return GeneratePostResponse(post=post)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Post generation failed: {exc}") from exc
