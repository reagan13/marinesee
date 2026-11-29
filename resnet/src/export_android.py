"""Export the selected MarineSee checkpoint and compare CPU logits on held-out photos."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from torch import nn
from torchvision.models import resnet18

from train_resnet18 import LABELS, MEAN, STD, Photos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run = json.loads((args.run / "run.json").read_text(encoding="utf-8"))
    split = (args.dataset / "incoming-split-with-test.json").read_bytes()
    prep = run["preprocessing"]
    expected = {
        "exif_transpose": True, "color": "RGB", "resize": [160, 160],
        "interpolation": "bilinear", "antialias": True, "pixel_scale": "1/255",
        "mean": list(MEAN), "std": list(STD), "augmentation": [],
    }
    if (run["model"] != "resnet18" or run["labels"] != LABELS or prep != expected
            or sha256(split).hexdigest() != run["incoming_split_sha256"]):
        raise ValueError("Unexpected model, preprocessing, or test split")

    torch.set_num_threads(2)
    model = resnet18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(LABELS))
    checkpoint = args.run / "best.pt"
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    model.eval()

    args.output.mkdir(parents=True, exist_ok=True)
    pending = args.output / "resnet18.pending.onnx"
    with torch.no_grad():
        torch.onnx.export(
            model, torch.zeros(1, 3, 160, 160), str(pending),
            input_names=["image"], output_names=["logits"], opset_version=17,
            dynamo=False, external_data=False,
        )
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(pending), options, providers=["CPUExecutionProvider"])
    test = [row for row in json.loads(split)["photos"] if row["split"] == "test"]
    sample = [row for label in LABELS for row in [r for r in test if r["species"] == label][:3]]
    delta = 0.0
    for image, _ in Photos(sample, args.dataset, 160):
        x = image.unsqueeze(0)
        with torch.inference_mode():
            expected_logits = model(x).numpy()
        actual = session.run(["logits"], {"image": x.numpy()})[0]
        np.testing.assert_allclose(actual, expected_logits, atol=1e-4, rtol=1e-4)
        if actual.argmax() != expected_logits.argmax():
            raise ValueError("ONNX top class differs from the checkpoint")
        delta = max(delta, float(np.abs(actual - expected_logits).max()))
    del session
    model_path = args.output / "resnet18.onnx"
    pending.replace(model_path)
    contract = {
        "input": "image", "output": "logits", "size": 160,
        "mean": list(MEAN), "std": list(STD),
        "slugs": [label.lower().replace(" ", "_") for label in LABELS],
        "checkpoint_sha256": sha256(checkpoint.read_bytes()).hexdigest(),
        "model_sha256": sha256(model_path.read_bytes()).hexdigest(),
        "parity": {"photos": len(sample), "top1_matches": len(sample), "max_logit_error": delta},
    }
    (args.output / "contract.json").write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(contract["parity"]))


if __name__ == "__main__":
    main()
