# Argo CD application inventory

The five Applications below are declared in Git. Labels support filtering.
Open Application details to see the Purpose field. Projects govern permissions. A category has no effect on network access.

| Application | Category | Layer | Source and ownership |
|---|---|---|---|
| homelab | bootstrap | bootstrap | `bootstrap/argocd` declares itself, four platform Applications, all three projects, the workload generator, `argocd-cm`, server parameters, ingress and certificate |
| cert-manager | security | platform | `platform/cert-manager/` renders the pinned chart, six protected CRDs and ClusterIssuer |
| grafana | observability | platform | `platform/observability/grafana/` renders chart `12.7.1`, its PVC, ingress and RBAC |
| longhorn | storage | platform | Longhorn chart `1.12.0` with Git values, ingress and certificate from `platform/longhorn/` |
| prometheus-stack | observability | platform | `platform/observability/prometheus/` renders stack `87.3.0`, protected CRDs `30.0.0`, the monitoring namespace and Longhorn ServiceMonitor |

Filter Applications using `homelab.watworld.uk/category=observability` for
Grafana and the monitoring stack.
Use `homelab.watworld.uk/layer=platform` for all four platform services.
All five share `app.kubernetes.io/part-of=homelab`.

The root uses the default project. The four services use the platform
project. The applications ApplicationSet generates workload Applications in
the applications project with category `workloads` and layer `applications`.
Names and namespaces come from directory names. No workload directories are
tracked. Redis under examples is excluded. Review deletion effects before
renaming or removing any discovered directory.

## Project boundaries

- [default](../bootstrap/argocd/project-default.yaml) accepts this Git repository and the local argocd namespace. It allows ConfigMap, Application, ApplicationSet, AppProject, Certificate and Ingress. No cluster kinds are allowed. Treat bootstrap changes as administrative because the root can modify projects and Applications.
- [platform](../bootstrap/argocd/project-platform.yaml) accepts this repository and the Longhorn chart repository. Local destinations are cert-manager, grafana, longhorn-system, monitoring and kube-system. The last covers leader election permissions and CoreDNS monitoring. The shared kind lists include cluster RBAC, CRDs and hooks. Review them before chart upgrades. CI also checks chart URLs fetched indirectly by Kustomize.
- [applications](../bootstrap/argocd/project-applications.yaml) is closed pending the first workload. Project policy supplements Kubernetes RBAC and network controls. Services in the same project share permissions.

See the [roadmap](roadmap.md) for recovery and bootstrap sequencing.

## Workload onboarding

The applications project accepts only this Git repository. It currently has no
destinations and denies both cluster and namespaced resources. The generator
still watches `applications/*`. Before adding the first directory, provision a
dedicated namespace outside the workload project. Review and update the CI
policy test, allow that exact namespace on the local cluster and replace the
namespaced deny-all rule with an explicit allowlist of required kinds. Keep
cluster resources and Argo CD administration out of workload manifests.
Verify the generated Application can sync only its intended resources.

## Bootstrap and recovery checks

1. Verify k3s Traefik and Argo CD with Kustomize Helm support. Prepare the
   [cert-manager prerequisites](../platform/cert-manager/README.md) before
   certificate consumers. Child Application waves alone cannot ensure readiness.
   The root includes `../../platform` directly. Projects and `argocd-cm` use
   wave -2 before cert-manager at -1 and other children at 0. It also includes a Certificate in `bootstrap/argocd/server/`. On a
   blank cluster, stage all projects and cert-manager Application
   with Helm rendering enabled before reconciling the full root. Wait for the
   certificate API, webhook and issuer. Test this sequence on a disposable
   cluster before relying on it. Keep direct Kubernetes access for recovery.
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
