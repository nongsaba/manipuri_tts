"""Deploy the private Manipuri VITS FastAPI service on Modal (Serverless T4 GPU).

Setup once:
    pip install modal
    modal setup
    modal volume create manipuri-tts-weights
    modal volume put manipuri-tts-weights ./exported_model/model_inference.pth /model_inference.pth
    modal volume put manipuri-tts-weights ./exported_model/config.json /config.json
    modal secret create manipuri-tts-secret API_KEY=<your-secret-key>

Deploy:
    modal deploy api/modal_app.py
"""

import os
import modal

_USE_GPU = os.getenv("MODAL_GPU", "0") == "1"

_TORCH_INSTALL = (
    "pip install --no-cache-dir torch==2.6.0 torchaudio==2.6.0"
    if _USE_GPU
    else "pip install --no-cache-dir torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu"
)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libsndfile1", "ffmpeg")
    .run_commands(
        _TORCH_INSTALL,
        "pip install --no-cache-dir 'fastapi>=0.111.0' 'uvicorn[standard]>=0.30.0' 'coqui-tts>=0.25.0' soundfile six",
        "python -c 'import torch; from TTS.utils.synthesizer import Synthesizer; print(\"Verified torch:\", torch.__version__)'",
    )
    .add_local_dir("manipuri_normalizer", remote_path="/root/manipuri_normalizer")
    .add_local_dir("api", remote_path="/root/api")
)

app = modal.App("manipuri-tts-api", image=image)
weights_vol = modal.Volume.from_name("manipuri-tts-weights", create_if_missing=True)


@app.function(
    gpu="T4" if _USE_GPU else None,
    cpu=4.0,
    memory=4096,
    volumes={"/app/model": weights_vol},
    secrets=[modal.Secret.from_name("manipuri-tts-secret")],
    scaledown_window=300,
)
@modal.asgi_app()
def fastapi_app():
    import os
    import sys

    if "/root" not in sys.path:
        sys.path.insert(0, "/root")
    os.environ["MODEL_DIR"] = "/app/model"
    from api.server import app as web_app

    return web_app
