"""Synthetic fixture for integration tests only; not credit model evidence."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


def generate(destination="data/demo", n=1200):
    rng = np.random.default_rng(42)
    d = {"LIMIT_BAL":rng.integers(10000,500000,n), "SEX":rng.integers(1,3,n),
         "EDUCATION":rng.integers(1,5,n), "MARRIAGE":rng.integers(1,4,n),
         "AGE":rng.integers(21,70,n)}
    for k in [0,2,3,4,5,6]:
        d[f"PAY_{k}"] = rng.integers(-2,4,n)
    for k in range(1,7):
        d[f"BILL_AMT{k}"] = rng.integers(0,200000,n)
        d[f"PAY_AMT{k}"] = rng.integers(0,20000,n)
    p = 1/(1+np.exp(-(.8*d["PAY_0"]+.4*d["PAY_2"]-1)))
    d["default.payment.next.month"] = rng.binomial(1,p)
    df = pd.DataFrame(d)
    train,test = train_test_split(df,test_size=.2,random_state=42,stratify=df.iloc[:,-1])
    path = Path(destination); path.mkdir(parents=True,exist_ok=True)
    train.to_csv(path/"train.csv",index=False); test.to_csv(path/"test.csv",index=False)


if __name__ == "__main__":
    generate()
