# Prometheus

This application deploys kube-prometheus-stack using Kustomize Helm rendering.

Embedded Grafana is disabled. The parent `platform` Application renders `platform/observability/grafana` separately.

## Components

- Prometheus Operator
- Prometheus
- Alertmanager
- node-exporter
- kube-state-metrics

## CRD ownership

The separate `prometheus-operator-crds` Application supplies monitoring CRDs.
Keep CRD installation disabled in the stack and verify these APIs are
established before deploying consumers, including the Longhorn ServiceMonitor.

- ServiceMonitor / PodMonitor CRDs
- PrometheusRule CRDs

## Storage

Prometheus and Alertmanager use Longhorn-backed persistent volumes.

## k3s Notes

Some kube-prometheus-stack scrape targets are disabled because k3s packages several control-plane components differently from a standard kubeadm cluster.

Disabled targets:

- kubeEtcd
- kubeControllerManager
- kubeScheduler
- kubeProxy

These can be revisited later once the core monitoring stack is working.