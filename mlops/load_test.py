import argparse
import concurrent.futures
import json
import time
from pathlib import Path
import os
import numpy as np
import requests


def run(url,concurrency,requests_count):
    d={"LIMIT_BAL":100000,"SEX":1,"EDUCATION":2,"MARRIAGE":1,"AGE":35}
    d.update({f"PAY_{i}":0 for i in [0,2,3,4,5,6]})
    d.update({f"BILL_AMT{i}":1000 for i in range(1,7)})
    d.update({f"PAY_AMT{i}":100 for i in range(1,7)})
    def call(i):
        start=time.perf_counter()
        try:
            r=requests.post(url,json=d,headers={"X-Experiment-ID":str(i),
                "Authorization":"Bearer "+os.getenv("SCORING_API_TOKEN","")},timeout=10)
            valid=r.ok and 0<=r.json()["default_probability"]<=1
        except (requests.RequestException,ValueError,KeyError):
            valid=False
        return (time.perf_counter()-start)*1000,valid
    start=time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        results=list(pool.map(call,range(requests_count)))
    elapsed=time.perf_counter()-start
    good=[t for t,ok in results if ok]
    return {"concurrency":concurrency,"attempts":requests_count,"successful":len(good),
            "error_rate":1-len(good)/requests_count,"requests_per_second":len(good)/elapsed,
            "p95_ms":float(np.percentile(good,95)) if good else None}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--url",default="http://localhost:8000/predict")
    p.add_argument("--instance",required=True)
    p.add_argument("--requests",type=int,default=300)
    a=p.parse_args()
    output={"instance":a.instance,"results":[run(a.url,n,a.requests) for n in (1,8,32)]}
    dest=Path("reports/benchmarks"); dest.mkdir(parents=True,exist_ok=True)
    (dest/"http_load.json").write_text(json.dumps(output,indent=2)); print(json.dumps(output,indent=2))
