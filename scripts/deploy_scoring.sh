#!/usr/bin/env bash
set -euo pipefail
: "${KUBE_CONFIG_B64:?}" "${NAMESPACE:?}" "${BACKEND_IMAGE:?}" "${FRONTEND_IMAGE:?}" "${SCORING_HOST:?}" "${SCORING_API_TOKEN:?}"
export KUBECONFIG="$(mktemp)"
trap 'rm -f "$KUBECONFIG" "${MANIFEST:-}"' EXIT
printf '%s' "$KUBE_CONFIG_B64" | base64 -d > "$KUBECONFIG"
MANIFEST="$(mktemp)"
python k8s/render.py --backend "$BACKEND_IMAGE" --frontend "$FRONTEND_IMAGE" --host "$SCORING_HOST" --percent "${AB_PERCENT:-0}" > "$MANIFEST"
kubectl get namespace "$NAMESPACE"
kubectl -n "$NAMESPACE" get secret scoring-tls
# Secret supplied by the approved environment; never echoed.
kubectl -n "$NAMESPACE" create secret generic scoring-secret --from-literal=api-token="$SCORING_API_TOKEN" --dry-run=client -o yaml | kubectl -n "$NAMESPACE" apply -f -
previous_backend="$(kubectl -n "$NAMESPACE" get deploy backend -o jsonpath='{.spec.template.spec.containers[0].image}' --ignore-not-found)"
previous_frontend="$(kubectl -n "$NAMESPACE" get deploy frontend -o jsonpath='{.spec.template.spec.containers[0].image}' --ignore-not-found)"
rollback() {
  if [[ -n "$previous_backend" ]]; then kubectl -n "$NAMESPACE" set image deployment/backend backend="$previous_backend"; else kubectl -n "$NAMESPACE" delete deployment backend --ignore-not-found; fi
  if [[ -n "$previous_frontend" ]]; then kubectl -n "$NAMESPACE" set image deployment/frontend frontend="$previous_frontend"; else kubectl -n "$NAMESPACE" delete deployment frontend --ignore-not-found; fi
  kubectl -n "$NAMESPACE" rollout status deployment/backend --timeout=120s || true
}
trap 'rollback; exit 1' ERR
kubectl -n "$NAMESPACE" apply -f "$MANIFEST"
kubectl -n "$NAMESPACE" rollout status deployment/backend --timeout=300s
kubectl -n "$NAMESPACE" rollout status deployment/frontend --timeout=300s
curl --fail --silent --show-error --retry 5 "https://$SCORING_HOST/" >/dev/null
# Health and a real prediction via the ingress (no personal data).
python - <<'PY'
import os, requests
d={"LIMIT_BAL":100000,"SEX":1,"EDUCATION":2,"MARRIAGE":1,"AGE":35}
d.update({f"PAY_{i}":0 for i in [0,2,3,4,5,6]})
d.update({f"BILL_AMT{i}":1000 for i in range(1,7)})
d.update({f"PAY_AMT{i}":100 for i in range(1,7)})
r=requests.post("https://"+os.environ["SCORING_HOST"]+"/api/predict",json=d,
                headers={"Authorization":"Bearer "+os.environ["SCORING_API_TOKEN"]},timeout=15)
r.raise_for_status()
assert 0<=r.json()["default_probability"]<=1
PY
trap - ERR
