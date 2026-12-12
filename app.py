"""Hugging Face entry point for the free Gradio-SDK Space (ZeroGPU hardware).

The full MATIVEO web app (FastAPI server, UI and CPU engines) is served at the Space root.
The Gradio SDK requires a Gradio app, so a small information page is mounted at /gradio.
MATIVEO computes on CPU only; ZeroGPU needs one registered GPU function, so a no-op placeholder
is registered and never called. Local use is unchanged: run `python server.py`.
"""
import os
import subprocess
import sys
from pathlib import Path

# Hugging Face sets GRADIO_SSR_MODE=true, which starts a Node.js server on port 7860
# and collides with uvicorn ("address already in use"). MATIVEO serves its own page: SSR off.
os.environ['GRADIO_SSR_MODE'] = 'False'

# ZeroGPU: `spaces` must be imported before torch, and needs one registered GPU function.
try:
    import spaces

    @spaces.GPU
    def _zerogpu_placeholder():
        """Never called: MATIVEO engines run on CPU."""
        return None
except ImportError:  # not running on Hugging Face
    pass

ROOT = Path(__file__).resolve().parent
CONFIG = Path.home() / 'engine-config.json'

# Public-demo settings must be set before the server modules are imported.
os.environ.setdefault('MATIVEO_PUBLIC', '1')
os.environ.setdefault('MATIVEO_RUNS', '/tmp/mativeo-runs')
os.environ.setdefault('MATIVEO_ENGINE_CONFIG', str(CONFIG))

# Download the MACE-MP small checkpoint (first start only) and point MATIVEO at it.
from mace.calculators import mace_mp  # noqa: E402
mace_mp(model='small', device='cpu')
subprocess.run([sys.executable, str(ROOT / 'deploy' / 'make_engine_config.py'), '--out', str(CONFIG)], check=True)

import gradio as gr  # noqa: E402
import uvicorn  # noqa: E402
from server import app as mativeo  # noqa: E402

with gr.Blocks(title='MATIVEO') as info:
    gr.Markdown('## MATIVEO\nThe interactive laboratory runs at the root of this Space: [open MATIVEO](/).')

app = gr.mount_gradio_app(mativeo, info, path='/gradio', ssr_mode=False)

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=int(os.getenv('PORT', '7860')), proxy_headers=True, forwarded_allow_ips='*')
