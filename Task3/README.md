# Task 3 — OpenTelemetry + Jaeger в Kubernetes

MVP трассировки: `order-service` вызывает `calculation-service`, оба span попадают в один trace в Jaeger.

Сервисы используют **OTLP exporter** (`opentelemetry-exporter-otlp-proto-grpc`), не устаревший `JaegerExporter` (thrift) из примера урока — на Python 3.12 он часто падает с `ModuleNotFoundError: deprecated`.

## Требования

- Minikube
- kubectl
- Docker

## Установка

Все команды выполняйте из каталога `Task3`.

### 1. Запуск Minikube

```bash
minikube start --addons=ingress
```

### 2. Jaeger (рекомендуется: all-in-one)

Самый надёжный способ для локального MVP — без Jaeger Operator:

```bash
kubectl apply -f k8s/jaeger-all-in-one.yaml
kubectl wait --for=condition=available deployment/simplest --timeout=120s
```

### 3. Сборка и деплой сервисов

```bash
minikube image build -t order-service:latest services/order-service/
minikube image build -t calculation-service:latest services/calculation-service/

kubectl apply -f k8s/services.yaml
```

## Проверка

```bash
kubectl wait --for=condition=ready pod -l app=order-service --timeout=120s
kubectl wait --for=condition=ready pod -l app=calculation-service --timeout=120s

# Pod может стать Ready до старта Flask — подождите пару секунд
sleep 3

# Вызов order-service (в образе python:3.12-slim нет wget)
kubectl exec $(kubectl get pods -l app=order-service --field-selector=status.phase=Running -o jsonpath='{.items[0].metadata.name}') -- \
  python -c "import urllib.request; print(urllib.request.urlopen('http://order-service:8080').read().decode())"

# Jaeger UI
kubectl port-forward svc/simplest-query 16686:16686
```

Откройте http://localhost:16686, выберите сервис `order-service` и откройте последний trace.

## Альтернатива: Jaeger Operator (из задания)

Если нужен путь через Operator + CR `jaeger-instance.yaml`:

```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.3/cert-manager.yaml
kubectl wait --for=condition=Available deployment/cert-manager-webhook -n cert-manager --timeout=120s

kubectl create namespace observability --dry-run=client -o yaml | kubectl apply -f -
kubectl create -f https://github.com/jaegertracing/jaeger-operator/releases/download/v1.51.0/jaeger-operator.yaml -n observability

# Патч: образ kube-rbac-proxy:v0.13.1 отсутствует в registry
kubectl set image deployment/jaeger-operator -n observability \
  kube-rbac-proxy=quay.io/brancz/kube-rbac-proxy:v0.18.0
kubectl rollout status deployment/jaeger-operator -n observability --timeout=120s

# WATCH_NAMESPACE из OLM-аннотации пустой — operator не reconciles CR
kubectl patch deployment jaeger-operator -n observability --type=json -p='[
  {"op":"replace","path":"/spec/template/spec/containers/0/env/0","value":{"name":"WATCH_NAMESPACE","value":""}}
]'
kubectl rollout status deployment/jaeger-operator -n observability --timeout=120s

kubectl apply -f k8s/jaeger-instance.yaml -n default
kubectl wait --for=condition=available deployment/simplest --timeout=180s
```

Если pod Jaeger так и не появился — используйте `k8s/jaeger-all-in-one.yaml` (раздел 2 выше).

## Структура

- `services/order-service/` — сервис заказов (GET /), OTLP -> `simplest-collector:4317`
- `services/calculation-service/` — сервис расчёта (GET /)
- `k8s/jaeger-all-in-one.yaml` — Jaeger all-in-one (рекомендуется для MVP)
- `k8s/jaeger-instance.yaml` — Jaeger Operator CR (альтернатива)
- `k8s/services.yaml` — Deployments и Services
