"""Repeatable CPU latency and throughput benchmark. GPU only when available."""
import argparse
import json
import time
import platform
from pathlib import Path
import numpy as np
import onnxruntime as ort
import torch

from src.models.neural import CreditMLP


def benchmark(fn, data, rounds=300, warmup=30):
    for _ in range(warmup):
        fn(data)
    durations = []
    for _ in range(rounds):
        start = time.perf_counter()
        fn(data)
        durations.append((time.perf_counter() - start) * 1000)
    durations = np.asarray(durations)
    return {
        "mean_ms": float(durations.mean()),
        "p50_ms": float(np.percentile(durations, 50)),
        "p95_ms": float(np.percentile(durations, 95)),
        "throughput_samples_per_second": float(len(data) * rounds / (durations.sum() / 1000)),
    }


def run(model_dir="models/neural", batch_sizes=(1, 32, 128)):
    root = Path(model_dir)
    checkpoint = torch.load(root / "model.pt", weights_only=True, map_location="cpu")
    model = CreditMLP(checkpoint["input_dim"]).eval()
    model.load_state_dict(checkpoint["state_dict"])
    torch.set_num_threads(1)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    sessions = {
        "onnx_fp32_cpu": ort.InferenceSession(str(root / "model.onnx"), sess_options=opts, providers=["CPUExecutionProvider"])
    }
    if (root / "model.int8.onnx").is_file():
        sessions["onnx_int8_cpu"] = ort.InferenceSession(
            str(root / "model.int8.onnx"), sess_options=opts, providers=["CPUExecutionProvider"]
        )
    results = []
    for batch in batch_sizes:
        data = np.random.default_rng(batch).normal(
            size=(batch, checkpoint["input_dim"])
        ).astype("float32")
        with torch.inference_mode():
            result = benchmark(lambda d: model(torch.from_numpy(d)).numpy(), data)
        results.append({"engine": "pytorch_cpu", "batch_size": batch, **result})
        for name, session in sessions.items():
            result = benchmark(lambda d, s=session: s.run(None, {"features": d}), data)
            results.append({"engine": name, "batch_size": batch, **result})
    if torch.cuda.is_available():
        gpu = model.to("cuda")
        def gpu_fn(d):
            with torch.inference_mode():
                out = gpu(torch.from_numpy(d).to("cuda")).cpu().numpy()
                torch.cuda.synchronize()
                return out
        for batch in batch_sizes:
            data = np.random.default_rng(batch).normal(
                size=(batch, checkpoint["input_dim"])
            ).astype("float32")
            results.append({"engine": "pytorch_cuda_including_transfer",
                            "batch_size": batch, **benchmark(gpu_fn, data)})
    metadata = {"platform": platform.platform(), "cpu": platform.processor(),
                "torch": torch.__version__, "ort": ort.__version__,
                "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                "results": results}
    output = Path("reports/benchmarks")
    output.mkdir(parents=True, exist_ok=True)
    (output / "cpu.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", default="models/neural")
    args = parser.parse_args()
    run(args.model_dir)

