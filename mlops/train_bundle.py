"""Build two separately trained immutable model bundles, with quality checks."""
import argparse
from src.models.neural import train_nn
from scripts.model_training.onnx_conversion import export_and_validate
from scripts.model_training.quantize_onnx import quantize_and_verify
from mlops.evaluate import evaluate


def build(train, test, output, epochs, seed, min_auc):
    train_nn(train, output, epochs, seed)
    export_and_validate(output)
    quantize_and_verify(output)
    return evaluate(output, test, min_auc)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--train",default="data/processed/train.csv")
    p.add_argument("--test",default="data/processed/test.csv")
    p.add_argument("--epochs",type=int,default=30)
    p.add_argument("--min-auc",type=float,default=.70)
    a=p.parse_args()
    for path,seed in [("models/neural",42),("models/challenger",43)]:
        build(a.train,a.test,path,a.epochs,seed,a.min_auc)
