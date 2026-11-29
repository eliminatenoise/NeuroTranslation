"""Read verified participant recordings and form windows without crossing a recording boundary."""
from hashlib import file_digest
from pathlib import Path
import json
import numpy as np


def read_recordings(directory, split, supplemental=False):
    directory = Path(directory)
    manifest = json.loads((directory/"recordings.json").read_text())
    for row in manifest["recordings"]:
        if row["split"] != split or row["supplemental"] != supplemental:
            continue
        path = directory/row["file"]
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest() != row["sha256"]:
                raise ValueError("Recording checksum differs: "+path.name)
        with np.load(path,allow_pickle=False) as record:
            frames, eligible = record["frames"], record["eligible"]
            cursor = 0
            for segment in row["segments"]:
                end = cursor+segment["length"]
                yield tuple(segment["key"]),frames[cursor:end],eligible[cursor:end],row["start_frame"]
                cursor = end
            if cursor != len(frames):
                raise ValueError("Recording length differs: "+path.name)


def windows(recordings):
    histories=[]; outcomes=[]; available=[]; keys=[]; guards=[]
    for (domain,subject,series),frames,guard,first in recordings:
        end=np.arange(first+7,len(frames)-6,4)
        if not len(end):
            continue
        history=frames[end[:,None]+np.arange(-7,1)]
        future=frames[end+6]
        histories.append(history)
        outcomes.append(np.column_stack((future[:,:15],future[:,17])))
        available.append(np.column_stack((history[:,:,43].min(1)*future[:,43],history[:,:,44].min(1)*future[:,44])).astype(bool))
        keys.append(np.column_stack((np.full(len(end),domain),np.full(len(end),subject),
                                     np.full(len(end),series),end)).astype("i4"))
        guards.append(guard[end])
    return {k:np.concatenate(v) for k,v in (("x",histories),("y",outcomes),("mask",available),("key",keys),("guard",guards))}


def dataset(directory, split, supplemental=False):
    return windows(read_recordings(directory,split,supplemental))
