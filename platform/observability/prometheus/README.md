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

The platform project exposes one prometheus-stack Application. The stack/
directory renders kube-prometheus-stack with embedded CRDs and Grafana disabled,
plus the separately pinned prometheus-operator-crds chart. Its ten CRDs have
sync wave -2 and Prune=false,Delete=false. Review schema upgrades separately.
Confirm all ten are Established before relying on monitoring consumers.

Longhorn installs without monitoring APIs. This Application owns the
ServiceMonitor in longhorn-system outside the monitoring namespace transform.
CI compares it with the enabled Longhorn chart output. When upgrading Longhorn,
refresh the monitor from the pinned chart and keep its release label.

For a new cluster, prepare the Longhorn namespace and storage before starting
the stack. Check bound volumes, operator readiness and Longhorn scrape targets.
For ownership rollback, pause automated sync on both sides, restore the previous
definitions without pruning, transfer tracking back and verify resource UIDs
and scrape health before restoring automation. Never delete CRDs for handover.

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