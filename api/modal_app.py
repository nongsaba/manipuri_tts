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

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libsndfile1", "ffmpeg")
    .pip_install("fastapi>=0.111.0", "uvicorn[standard]>=0.30.0", "coqui-tts>=0.25.0")
    .add_local_python_source("manipuri_normalizer", "api")
)

app = modal.App("manipuri-tts-api", image=image)
weights_vol = modal.Volume.from_name("manipuri-tts-weights", create_if_missing=True)

_USE_GPU = os.getenv("MODAL_GPU", "0") == "1"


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

    os.environ["MODEL_DIR"] = "/app/model"
    from api.server import app as web_app

    return web_app
