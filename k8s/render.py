"""Render environment-specific image digests and hostname without storing secrets."""
import argparse
from pathlib import Path
import yaml


def render(backend,frontend,host,percent):
    if not 0 <= percent <= 100:
        raise ValueError("Invalid A/B percentage")
    docs=list(yaml.safe_load_all(Path("k8s/base.yaml").read_text()))
    for doc in docs:
        if doc["kind"]=="Deployment":
            name=doc["metadata"]["name"]
            doc["spec"]["template"]["spec"]["containers"][0]["image"] = backend if name=="backend" else frontend
        elif doc["kind"]=="Ingress":
            doc["spec"]["rules"][0]["host"]=host
            doc["spec"]["tls"][0]["hosts"]=[host]
        elif doc["kind"]=="ConfigMap":
            doc["data"]["AB_PERCENT"]=str(percent)
    return docs


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("backend","frontend","host"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--percent",type=int,default=0)
    a=p.parse_args()
    print(yaml.safe_dump_all(render(a.backend,a.frontend,a.host,a.percent),sort_keys=False))
