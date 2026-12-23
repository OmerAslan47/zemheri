"""Shared: paths and a VoxCPM2 loader that fits a 4 GB GPU (int8 linear layers)."""
import os, sys, time
from pathlib import Path

S = Path(os.environ.get("ZEMHERI_TTS_DIR",
         os.path.expanduser(r"~/zemheri_gecici/seslendirme").replace("\\", "/")))
os.environ.setdefault("HF_HOME", str(S / "hf"))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
ROOT = Path(os.path.expanduser(r"~/Desktop/Oyun").replace("\\", "/"))
OUT = ROOT / "proje/ses/diyalog"

import torch
from huggingface_hub import snapshot_download

QUANT = os.environ.get("ZEMHERI_QUANT", "nf4")

def _to_int8(module):
    import bitsandbytes as bnb
    for name, child in module.named_children():
        if type(child) is torch.nn.Linear and child.in_features >= 512 and QUANT == "nf4":
            new = bnb.nn.Linear4bit(child.in_features, child.out_features, bias=child.bias is not None,
                                    quant_type="nf4", compute_dtype=torch.bfloat16)
            new.weight = bnb.nn.Params4bit(child.weight.data, requires_grad=False, quant_type="nf4")
            if child.bias is not None:
                new.bias = torch.nn.Parameter(child.bias.data, requires_grad=False)
            setattr(module, name, new)
        elif type(child) is torch.nn.Linear and child.in_features >= 512:
            new = bnb.nn.Linear8bitLt(child.in_features, child.out_features,
                                      bias=child.bias is not None,
                                      has_fp16_weights=False, threshold=6.0)
            new.weight = bnb.nn.Int8Params(child.weight.data.float(), requires_grad=False,
                                           has_fp16_weights=False)
            if child.bias is not None:
                new.bias = torch.nn.Parameter(child.bias.data, requires_grad=False)
            setattr(module, name, new)
        else:
            _to_int8(child)

def load_tts():
    from voxcpm import VoxCPM
    from voxcpm.model.utils import get_dtype
    path = snapshot_download("openbmb/VoxCPM2")
    t = time.time()
    m = VoxCPM(path, enable_denoiser=False, optimize=False, device="cpu")
    tm = m.tts_model
    _to_int8(tm.base_lm)
    _to_int8(tm.residual_lm)
    tm.to("cuda")
    tm.device = tm.config.device = "cuda"
    tm.config.max_length = 2048
    dt = get_dtype(tm.config.dtype)
    tm.base_lm.setup_cache(1, 2048, "cuda", dt)
    tm.residual_lm.setup_cache(1, 2048, "cuda", dt)
    torch.cuda.empty_cache()
    print(f"tts loaded {time.time()-t:.0f}s, vram {torch.cuda.memory_allocated()/2**30:.2f} GB", flush=True)
    return m
