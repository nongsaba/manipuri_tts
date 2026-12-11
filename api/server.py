"""Private low-latency FastAPI server for Manipuri VITS TTS."""

from __future__ import annotations

import io
import os
import re
import struct
import wave
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Iterator

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from manipuri_normalizer import ManipuriNormalizer, ValidationError

MODEL_DIR = Path(os.getenv("MODEL_DIR", "/app/model"))
MODEL_FILE = os.getenv("MODEL_FILE", "model_inference.pth")
CONFIG_FILE = os.getenv("CONFIG_FILE", "config.json")
API_KEY = os.getenv("API_KEY", "")
DEFAULT_NOISE_SCALE = float(os.getenv("NOISE_SCALE", "0.45"))
DEFAULT_NOISE_SCALE_W = float(os.getenv("NOISE_SCALE_W", "0.8"))
DEFAULT_LENGTH_SCALE = float(os.getenv("LENGTH_SCALE", "0.92"))
SAMPLE_RATE = 22050

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.?!,])\s+")

_state: dict = {"synth": None, "device": "cpu"}


def _verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


def _float_to_pcm16(wav: list[float]) -> bytes:
    clamped = [max(-32767, min(32767, int(float(s) * 32767.0))) for s in wav]
    return struct.pack(f"<{len(clamped)}h", *clamped)


def _pcm16_to_wav_bytes(pcm: bytes, sr: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm)
    return buf.getvalue()


def _chunk_text(text: str, max_chars: int = 120) -> list[str]:
    """Split normalized Meitei Mayek text into low-latency sentence/clause chunks."""
    raw_chunks = [c.strip() for c in _SENTENCE_SPLIT_RE.split(text) if c.strip()]
    merged: list[str] = []
    buf = ""
    for chunk in raw_chunks:
        if buf and len(buf) + len(chunk) + 1 <= max_chars:
            buf = f"{buf} {chunk}"
        else:
            if buf:
                merged.append(buf)
            buf = chunk
    if buf:
        merged.append(buf)
    return merged or [text]


def _load_synthesizer():
    import torch
    from TTS.utils.synthesizer import Synthesizer

    model_path = MODEL_DIR / MODEL_FILE
    if not model_path.exists():
        model_path = MODEL_DIR / "best_model.pth"
    config_path = MODEL_DIR / CONFIG_FILE

    if not model_path.exists() or not config_path.exists():
        raise FileNotFoundError(
            f"Model ({model_path}) or config ({config_path}) not found."
        )

    use_cuda = torch.cuda.is_available()

    # Allow loading lean inference checkpoints that have unused `disc.*` keys stripped
    from TTS.tts.models.vits import Vits

    orig_load = Vits.load_state_dict

    def _non_strict_load(self, state_dict, strict=True, assign=False):
        return orig_load(self, state_dict, strict=False, assign=assign)

    Vits.load_state_dict = _non_strict_load
    try:
        synth = Synthesizer(
            tts_checkpoint=str(model_path),
            tts_config_path=str(config_path),
            use_cuda=use_cuda,
        )
    finally:
        Vits.load_state_dict = orig_load

    synth.tts_model.inference_noise_scale = DEFAULT_NOISE_SCALE
    synth.tts_model.inference_noise_scale_dp = DEFAULT_NOISE_SCALE_W
    synth.tts_model.length_scale = DEFAULT_LENGTH_SCALE

    # Warm-up pass so first user request has minimal latency
    _ = synth.tts(text="ꯈꯨꯔꯨꯝꯖꯔꯤ.")
    _state["synth"] = synth
    _state["device"] = "cuda" if use_cuda else "cpu"


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("SKIP_MODEL_LOAD", "0") != "1":
        _load_synthesizer()
    yield


app = FastAPI(title="Manipuri TTS API", version="0.1.0", lifespan=lifespan)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    speaker: str | None = None
    romanized: bool = False
    noise_scale: float | None = Field(default=None, ge=0.1, le=1.0)
    noise_scale_w: float | None = Field(default=None, ge=0.1, le=1.5)
    length_scale: float | None = Field(default=None, ge=0.6, le=1.5)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "0.1.2",
        "model_loaded": _state["synth"] is not None,
        "device": _state["device"],
        "sample_rate": SAMPLE_RATE,
    }


def _prepare_text(req: TTSRequest) -> str:
    normalizer = ManipuriNormalizer(romanized_manipuri=req.romanized)
    try:
        res = normalizer.normalize_and_validate(req.text, strict=True)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not res.text:
        raise HTTPException(status_code=422, detail="Normalized text is empty.")
    return res.text


@app.post("/v1/tts", dependencies=[Depends(_verify_api_key)])
def synthesize(req: TTSRequest):
    synth = _state["synth"]
    if synth is None:
        raise HTTPException(status_code=503, detail="Model not loaded.")

    norm_text = _prepare_text(req)
    synth.tts_model.inference_noise_scale = (
        req.noise_scale if req.noise_scale is not None else DEFAULT_NOISE_SCALE
    )
    synth.tts_model.inference_noise_scale_dp = (
        req.noise_scale_w if req.noise_scale_w is not None else DEFAULT_NOISE_SCALE_W
    )
    synth.tts_model.length_scale = (
        req.length_scale if req.length_scale is not None else DEFAULT_LENGTH_SCALE
    )

    tts_kwargs = {"speaker_name": req.speaker} if req.speaker else {}
    wav = synth.tts(text=norm_text, **tts_kwargs)
    audio_bytes = _pcm16_to_wav_bytes(_float_to_pcm16(wav))
    return Response(content=audio_bytes, media_type="audio/wav")


@app.post("/v1/tts/stream", dependencies=[Depends(_verify_api_key)])
def synthesize_stream(req: TTSRequest):
    """Stream 22.05 kHz 16-bit mono PCM chunks sentence-by-sentence for low latency."""
    synth = _state["synth"]
    if synth is None:
        raise HTTPException(status_code=503, detail="Model not loaded.")

    norm_text = _prepare_text(req)
    chunks = _chunk_text(norm_text)

    synth.tts_model.inference_noise_scale = (
        req.noise_scale if req.noise_scale is not None else DEFAULT_NOISE_SCALE
    )
    synth.tts_model.inference_noise_scale_dp = (
        req.noise_scale_w if req.noise_scale_w is not None else DEFAULT_NOISE_SCALE_W
    )
    synth.tts_model.length_scale = (
        req.length_scale if req.length_scale is not None else DEFAULT_LENGTH_SCALE
    )

    tts_kwargs = {"speaker_name": req.speaker} if req.speaker else {}

    def _audio_generator() -> Iterator[bytes]:
        for chunk in chunks:
            wav = synth.tts(text=chunk, **tts_kwargs)
            yield _float_to_pcm16(wav)

    return StreamingResponse(
        _audio_generator(),
        media_type="audio/pcm",
        headers={
            "X-Sample-Rate": str(SAMPLE_RATE),
            "X-Channels": "1",
            "X-Sample-Width": "2",
        },
    )
