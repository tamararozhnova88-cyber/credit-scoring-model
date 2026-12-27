"""Dynamic INT8 quantization and ONNX inference sanity checks."""
import argparse
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import QuantType, quantize_dynamic


def quantize_and_verify(model_dir="models/neural"):
    directory = Path(model_dir)
    fp32 = directory / "model.onnx"
    int8 = directory / "model.int8.onnx"
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)
    base_session = ort.InferenceSession(str(fp32), providers=["CPUExecutionProvider"])
    opt_session = ort.InferenceSession(str(int8), providers=["CPUExecutionProvider"])
    dimension = base_session.get_inputs()[0].shape[1]
    sample = np.random.default_rng(13).normal(size=(256, dimension)).astype("float32")
    original = base_session.run(None, {"features": sample})[0]
    optimized = opt_session.run(None, {"features": sample})[0]
    result = {
        "fp32_bytes": fp32.stat().st_size,
        "int8_bytes": int8.stat().st_size,
        "size_ratio": int8.stat().st_size / fp32.stat().st_size,
        "max_abs_logit_difference": float(np.max(np.abs(original - optimized))),
    }
    (directory / "quantization_metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default="models/neural")
    args = parser.parse_args()
    quantize_and_verify(args.model_dir)
