"""Reading knee crops in a fixed orientation."""
import cv2
import numpy as np


def oriented_crop(crop_file: str, knee: str) -> np.ndarray:
    """16-bit crop as float32, mirrored for left knees so the medial side is always on the right."""
    a = cv2.imread(crop_file, cv2.IMREAD_UNCHANGED)
    if a is None:
        raise FileNotFoundError(crop_file)
    a = a.astype(np.float32)
    return np.ascontiguousarray(a[:, ::-1]) if knee == "L" else a
