"""Neural credit risk model: training on train only, reproducible artifact."""
from pathlib import Path
import argparse
import json
import random

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from torch import nn

from src.data.validation import TARGET
from src.models.pipeline import create_pipeline


class CreditMLP(nn.Module):
    def __init__(self, input_dim: int):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def forward(self, x):
        return self.layers(x).flatten()


def train_nn(
    train_csv="data/processed/train.csv",
    output_dir="models/neural",
    epochs=30,
    seed=42,
):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    df = pd.read_csv(train_csv)
    X = df.drop(columns=[TARGET])
    y = df[TARGET].to_numpy(dtype=np.float32)
    train_idx, val_idx = train_test_split(
        np.arange(len(df)), test_size=0.2, random_state=seed, stratify=y
    )
    # Reuse the production feature engineering / preprocessing.
    processor = create_pipeline()
    features = processor.named_steps["features"]
    preprocessing = processor.named_steps["preprocessor"]
    X_train = preprocessing.fit_transform(features.transform(X.iloc[train_idx]))
    X_val = preprocessing.transform(features.transform(X.iloc[val_idx]))
    train_tensor = torch.from_numpy(np.asarray(X_train, dtype=np.float32))
    val_tensor = torch.from_numpy(np.asarray(X_val, dtype=np.float32))
    y_train = torch.from_numpy(y[train_idx])
    y_val = torch.from_numpy(y[val_idx])
    net = CreditMLP(train_tensor.shape[1])
    optimizer = torch.optim.Adam(net.parameters(), lr=1e-3)
    positive = float(y_train.sum())
    negative = len(y_train) - positive
    criterion = nn.BCEWithLogitsLoss(
        pos_weight=torch.tensor(negative / max(positive, 1.0))
    )
    ds = torch.utils.data.TensorDataset(train_tensor, y_train)
    loader = torch.utils.data.DataLoader(
        ds, batch_size=256, shuffle=True, generator=torch.Generator().manual_seed(seed)
    )
    best_auc, best_state = -1.0, None
    for epoch in range(epochs):
        net.train()
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            loss = criterion(net(batch_x), batch_y)
            loss.backward()
            optimizer.step()
        net.eval()
        with torch.no_grad():
            validation_scores = torch.sigmoid(net(val_tensor)).numpy()
        auc = float(roc_auc_score(y_val.numpy(), validation_scores))
        if auc > best_auc:
            best_auc = auc
            best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
        print(f"epoch={epoch+1} validation_roc_auc={auc:.5f}")
    net.load_state_dict(best_state)
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({"input_dim": train_tensor.shape[1], "state_dict": net.state_dict()}, dest / "model.pt")
    joblib.dump({"features": features, "preprocessor": preprocessing}, dest / "preprocessor.joblib")
    (dest / "training_metrics.json").write_text(
        json.dumps({"validation_roc_auc": best_auc, "epochs": epochs, "seed": seed}, indent=2)
    )
    return best_auc


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="data/processed/train.csv")
    parser.add_argument("--output", default="models/neural")
    parser.add_argument("--epochs", type=int, default=30)
    args = parser.parse_args()
    train_nn(args.train, args.output, args.epochs)
