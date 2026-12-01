"""Validate a camera or multichannel finger history."""
import numpy as np


def observation(data):
    x = np.asarray(data, dtype=np.float32)
    if x.shape == (8, 15):
        if not np.isfinite(x).all() or (x < 0).any() or (x > 180).any():
            raise ValueError("Finger bends must be finite and between 0 and 180 degrees.")
        packed = np.zeros((8, 46), np.float32)
        packed[:, :15] = x
        packed[:, 43] = 1
        x = packed
    if x.shape != (8, 46) or not np.isfinite(x).all() or not np.isin(x[:,43:], (0,1)).all():
        raise ValueError("Expected eight rows of fifteen camera angles or 46 prepared sensor values.")
    present=x[x[:,43]==1,:15]
    if (present<0).any() or (present>180).any():
        raise ValueError("Camera-present finger bends must lie between 0 and 180 degrees.")
    return x


def available(x,flags):
    return all(not required or np.any(x[:,43+i]) for i,required in enumerate(flags))
