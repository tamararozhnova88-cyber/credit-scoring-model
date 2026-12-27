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

## Observed synthetic smoke results (CI run 52106445631)

Commit 75af067e7266174bb58437c6a456184a6e452722; 960 train / 240 test synthetic
records; 5 epochs; this is a measured regression/sanity benchmark, **not UCI**.

| Variant A | FP32 | INT8 |
|---|---:|---:|
| ONNX bytes | 20,565 | 10,682 |
| ROC-AUC | 0.706742 | 0.707104 |
| F1 at 0.5 | 0.348485 | 0.348485 |
| Brier | 0.238755 | 0.238704 |

Export maximum absolute logit difference PyTorch–ONNX: 5.96e-8.
INT8 file reduction: 48.06%. INT8 discrepancy in logits on random vectors: 0.05314.
Variant B FP32 AUC 0.730035, INT8 AUC 0.726924 (drop 0.003111).
Both pass synthetic quality gate. Variant B F1 at threshold 0.5 = 0.020619,
so these scores do not imply a useful classification threshold or eligibility for deployment.

| Batch | PyTorch mean ms | ONNX FP32 mean ms | ONNX INT8 mean ms |
|---:|---:|---:|---:|
| 1 | 0.037197 | 0.011470 | 0.015201 |
| 32 | 0.048065 | 0.015787 | 0.020287 |
| 128 | 0.060948 | 0.028777 | 0.036012 |

Batch=1 p95: 0.042594, 0.012199, 0.015620 ms respectively.
FP32 approximately 3.24x faster than PyTorch in this microbenchmark, INT8 2.45x.
INT8 saves space but is slower than FP32 on this runner. Prefer FP32 if latency
is the only objective, INT8 if artifact size matters; select in a target-host
HTTP benchmark, with preprocessing included. The initial CPU-only environment
remains a hypothesis until real UCI and load tests. No GPU result on this runner.
 
Source: [CI logs and uploaded synthetic artifacts](https://github.com/tamararozhnova88-cyber/credit-scoring-model/actions/runs/52106445631).

## Measured HTTP load smoke (run 52107189848)
Backend Docker container, synthetic fixture, 30 requests per concurrency setting. No cloud instance provisioned.

| Concurrency | Success | Requests/s | P95 ms | Error rate |
|---:|---:|---:|---:|---:|
| 1 | 30/30 | 112.31 | 9.85 | 0% |
| 8 | 30/30 | 112.34 | 97.46 | 0% |
| 32 | 30/30 | 107.14 | 265.00 | 0% |

P95 at concurrency 32 exceeds the provisional 250 ms target. Further capacity tests should profile preprocessing and replica scaling on the intended hardware; microbenchmark alone does not demonstrate an end-to-end SLA.
[CI evidence](https://github.com/tamararozhnova88-cyber/credit-scoring-model/actions/runs/52107189848).
