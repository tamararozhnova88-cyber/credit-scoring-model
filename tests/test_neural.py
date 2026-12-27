import numpy as np
import torch

from src.models.neural import CreditMLP


def test_neural_network_shapes_and_gradient():
    model = CreditMLP(31)
    x = torch.from_numpy(np.random.default_rng(42).normal(size=(8, 31)).astype("float32"))
    logits = model(x)
    assert logits.shape == (8,)
    logits.sum().backward()
    assert all(parameter.grad is not None for parameter in model.parameters())
