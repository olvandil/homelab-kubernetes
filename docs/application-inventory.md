# Argo CD application inventory

The five Applications below are declared in Git. Labels support filtering.
Projects govern permissions. A category has no effect on network access.

| Application | Category | Layer | Source and ownership |
|---|---|---|---|
| homelab | bootstrap | bootstrap | `bootstrap/argocd` declares itself, platform, both custom projects, the workload generator and `argocd-cm` |
| platform | bootstrap | platform | `platform/` declares three child Applications, the issuer, Argo CD server parameters, and Argo CD ingress and certificate |
| grafana | observability | platform | `platform/observability/grafana/` renders chart `12.7.1`, its PVC, ingress and RBAC |
| longhorn | storage | platform | Longhorn chart `1.12.0` with Git values, ingress and certificate from `platform/longhorn/` |
| prometheus-stack | observability | platform | `platform/observability/prometheus/` renders stack `87.3.0`, protected CRDs `30.0.0`, the monitoring namespace and Longhorn ServiceMonitor |

Filter Applications using `homelab.watworld.uk/category=observability` for
Grafana and the monitoring stack.
Use `homelab.watworld.uk/layer=platform` for the parent and its three children.
All five share `app.kubernetes.io/part-of=homelab`.

The root uses the default project. Platform and its children use the platform
project. The applications ApplicationSet generates workload Applications in
the applications project with category `workloads` and layer `applications`.
Names and namespaces come from directory names. No workload directories are
tracked. Redis under examples is excluded. Review deletion effects before
renaming or removing any discovered directory.

## Bootstrap and recovery checks

1. Verify k3s Traefik, the independent cert-manager Helm release and its CRDs,
   and an existing Argo CD installation with Kustomize Helm support.
2. Prepare the Grafana namespace and [manual credentials](secrets.md).
   Longhorn creates its namespace via CreateNamespace. Its Git source supplies both
   chart values and a Kustomize overlay for ingress and TLS. The parent declares
   only the Longhorn Application. Keep application.yaml out of the overlay.
   Verify the Certificate CRD is Established before syncing Longhorn. Verify
   the ClusterIssuer and its credential before expecting a Ready certificate.
   Test storage provisioning separately from HTTPS and confirm both before
   considering bootstrap complete. The Longhorn ServiceMonitor remains in
   prometheus-stack to avoid a monitoring dependency during storage setup.
3. Check that monitoring CRDs are Established before the stack and Longhorn
   ServiceMonitor reconcile. Wave -2 orders the CRDs inside prometheus-stack.
   Check Longhorn storage readiness separately.
4. Verify Longhorn capacity and bound volumes before testing monitoring.
   The grafana Application renders Grafana chart `12.7.1` with release name `grafana`.
   Preserve its PVC and cluster RBAC. Require tested recovery before any transfer.

Before publishing metadata changes, compare Application specs with the previous
revision. After approved reconciliation, verify five healthy, synced Applications,
the filters above and unchanged PVC identities. Revert only the label additions
if needed. Keep sync policy and resource ownership unchanged.
