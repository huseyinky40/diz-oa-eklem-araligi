"""Fixed subject-level splits and subject-level folds for cross-fitting."""
import os
from typing import Iterable

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_splits(path=os.path.join(ROOT, "data/processed/splits_v00.csv")) -> pd.DataFrame:
    return pd.read_csv(path)[["src_subject_id", "split"]]


def subject_folds(subject_ids: Iterable[int], k: int = 5, seed: int = 2026) -> dict:
    """Assign each subject to one of k folds; independent of input order, sizes differ by at most one."""
    ids = np.array(sorted(set(int(s) for s in subject_ids)))
    perm = np.random.default_rng(seed).permutation(len(ids))
    return {int(ids[j]): int(i % k) for i, j in enumerate(perm)}
