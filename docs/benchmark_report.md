# Benchmark report — protocol and evidence
Baseline (previous repository README): Gradient Boosting holdout ROC-AUC 0.7736.
Not an ONNX speed or neural quality measurement.
 
Run on each instance (record instance name, vCPU, RAM, GPU, OS, Python and versions):
```powershell
python -m mlops.train_bundle
python -m scripts.benchmarks.inference
python -m mlops.load_test --instance local-cpu
```
 
* CPU: one CPU thread each for PyTorch and ORT, batch 1/32/128;
  30 warmup and 300 timed repetitions, mean/p50/p95, samples/s.
* GPU: when CUDA is available the benchmark measures PyTorch with host-device transfers
  and synchronization. Run on a GPU-capable PyTorch installation; GPU comparison otherwise absent.
* INT8: compare file size, logits on random inputs, and AUC/F1/Brier on same held-out UCI data.
* HTTP load: 1/8/32 concurrency, successful requests/s, p95 and error rate.
* Starting resource hypothesis: 250m CPU/256Mi request, 1 CPU/768Mi limit and minimum two replicas.
  Increase if measured p95 > 250 ms or CPU > 65%. GPU not assumed faster for small MLP.
 
| Experiment | Status | Evidence |
|---|---|---|
| UCI FP32/INT8 | Not run here | models/neural/evaluation.json |
| CPU latency | Not run here | reports/benchmarks/cpu.json |
| GPU | Not run here | same report includes CUDA only if available |
| HTTP concurrency | Not run here | reports/benchmarks/http_load.json |
 
Synthetic CI results only verify wiring, not UCI model accuracy or production capacity.
No invented metrics; fill actual measurements by executing the supplied scripts.
