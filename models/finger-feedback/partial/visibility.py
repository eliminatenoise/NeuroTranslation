"""Map 21 camera landmarks to 15 bend measurements and create reproducible missing-input tests."""
import numpy as np

CONDITIONS = ("single-tip", "two-tips", "last-two-landmarks", "whole-digit",
              "loss-last-three", "return-last-three")
PALM = (0, 1, 5, 9, 13, 17)
DEPENDENCIES = [(0, 1, 2), (1, 2, 3), (2, 3, 4)]
for start in (5, 9, 13, 17):
    DEPENDENCIES.extend([(*PALM, start+1), (start, start+1, start+2),
                         (start+1, start+2, start+3)])

def visibility(landmarks):
    return np.stack([np.all(landmarks[..., list(indices)], axis=-1)
                     for indices in DEPENDENCIES], axis=-1)

def configurations():
    result = np.empty((len(CONDITIONS), 5, 8, 15), dtype=bool)
    for i, condition in enumerate(CONDITIONS):
        for digit in range(5):
            points = np.ones((8, 21), dtype=bool)
            tip = 4+4*digit
            if condition == "two-tips":
                points[:, [tip, 4+4*((digit+1)%5)]] = False
            elif condition == "whole-digit":
                points[:, tip-3:tip+1] = False
            elif condition == "last-two-landmarks":
                points[:, tip-1:tip+1] = False
            elif condition == "loss-last-three":
                points[-3:, tip] = False
            elif condition == "return-last-three":
                points[:-3, tip] = False
            else:
                points[:, tip] = False
            result[i,digit] = visibility(points)
    return result

def assigned(keys):
    """Determine which mask to apply from the recording and issue time alone."""
    keys = np.asarray(keys, dtype=np.int64)
    group, person, recording, end = keys.T
    step = end//4 + 7*person + 13*recording + 19*group
    return step % len(CONDITIONS), (step//len(CONDITIONS) + person + recording) % 5
