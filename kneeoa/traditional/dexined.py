"""DexiNed edge detector used zero-shot, as in the reference paper.

Model: kornia 0.8.1 port (Apache-2.0) of the official DexiNed code (xavysp/DexiNed, MIT), with the
BIPED epoch-10 weights (DexiNed_BIPED_10.pth). Pre/post-processing follows the official test script:
BGR input minus the BIPED mean pixel, sigmoid of the fused output, min-max scaled to 0..255 and
inverted, so edges are dark lines on a white background.
"""
import numpy as np
import torch
from kornia.filters import DexiNed

MEAN_BGR = (103.939, 116.779, 123.68)


def load_dexined(weights_path: str, device: str) -> torch.nn.Module:
    model = DexiNed(pretrained=False)
    model.load_state_dict(torch.load(weights_path, map_location="cpu", weights_only=True), strict=True)
    return model.to(device).eval()


@torch.no_grad()
def dexined_edges(model: torch.nn.Module, img_u8: np.ndarray) -> np.ndarray:
    x = np.repeat(img_u8.astype(np.float32)[..., None], 3, axis=2) - np.array(MEAN_BGR, np.float32)
    t = torch.from_numpy(x.transpose(2, 0, 1)).unsqueeze(0).to(next(model.parameters()).device)
    e = torch.sigmoid(model(t))[0, 0].float().cpu().numpy()
    e = (e - e.min()) / max(float(e.max() - e.min()), 1e-12) * 255.0
    return (255 - e).astype(np.uint8)
