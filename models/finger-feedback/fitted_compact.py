"""Open either the published compact checkpoint or the output of train.py."""
from hashlib import file_digest
from pathlib import Path
import json
from safetensors.torch import load_file
from finger_model import FingerModel
from fit_kernels import VARIANTS

HERE=Path(__file__).resolve().parent


def open_fit(directory=None):
    config=json.loads((HERE/"model.json").read_text())
    name=config["variant"]
    weights=HERE/"attention.safetensors"
    if directory is not None:
        directory=Path(directory)
        fit=json.loads((directory/"fit.json").read_text())
        name=fit["variant"]
        if name not in VARIANTS:raise ValueError("Unrecognized compact model variant.")
        weights=directory/"weights.safetensors"
        expected=fit.get("weights_sha256")
        if expected is not None:
            with weights.open("rb") as f:
                if file_digest(f,"sha256").hexdigest()!=expected:raise ValueError("The fitted weights changed.")
    _,_,indexed,loops=VARIANTS[name]
    state=load_file(str(weights),device="cpu")
    net=FingerModel(state["prior"],loops=loops,indexed=indexed)
    net.load_state_dict(state)
    return config,net.eval(),state["prior"],name
