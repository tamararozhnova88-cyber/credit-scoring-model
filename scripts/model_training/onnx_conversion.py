"""Export neural model to ONNX; validate logits and CPU probabilities."""
import argparse
import json
from pathlib import Path
import numpy as np
import onnx
import onnxruntime as ort
import torch

from src.models.neural import CreditMLP


def export_and_validate(model_dir="models/neural", atol=1e-5, rtol=1e-4):
    directory = Path(model_dir)
    checkpoint = torch.load(directory / "model.pt", map_location="cpu", weights_only=True)
    model = CreditMLP(checkpoint["input_dim"])
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    torch.set_num_threads(1)
    sample = torch.from_numpy(
        np.random.default_rng(42).normal(size=(128, checkpoint["input_dim"])).astype(np.float32)
    )
    path = directory / "model.onnx"
    torch.onnx.export(
        model, sample, str(path),
        input_names=["features"], output_names=["logits"],
        dynamic_axes={"features": {0: "batch"}, "logits": {0: "batch"}},
        opset_version=17,
        dynamo=False,
    )
    onnx.checker.check_model(onnx.load(str(path)))
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    with torch.no_grad():
        expected = model(sample).numpy()
    actual = session.run(["logits"], {"features": sample.numpy()})[0]
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol)
    result = {"onnx_path": str(path), "max_abs_logit_difference": float(np.max(np.abs(actual - expected)))}
    (directory / "onnx_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default="models/neural")
    args = parser.parse_args()
    export_and_validate(args.model_dir)
