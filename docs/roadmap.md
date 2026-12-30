# Kubernetes roadmap

## Phase 2 - Ownership and policy (complete)

The live migration and policy review are complete. The isolated rebuild moved to Phase 4.

| Milestone | Outcome |
|---|---|
| 1-3 | Reviewed ownership, added filter labels and introduced CI with pinned charts. |
| 4 | [Retired ExternalDNS](external-dns-retirement.md). Internal overrides and certificate automation remain independent. |
| 6 | Rehearsed Grafana recovery and transferred chart resources and storage to its own Application. |
| 7 | Consolidated monitoring under prometheus-stack with ten protected CRDs and the Longhorn ServiceMonitor. Embedded Grafana stays disabled. |
| 8A-B | Longhorn owns its ingress and certificate. cert-manager owns its chart, six protected CRDs and issuer. Leave historical Helm metadata alone. |
| 8C-D | Moved Argo CD server configuration into bootstrap and removed the intermediate platform Application. The project remains. |
| 8E | Added Purpose fields, closed workload permissions and scoped platform and default. See the [inventory](application-inventory.md). |

On 30 December 2026 the three live project specs matched Git. All five Applications were Synced and Healthy after refresh. The policy rollout preserved Application and ApplicationSet identities and specs. All three certificates were Ready and three volumes healthy. CI exercises denied cases offline.

## Policy recovery

Keep direct Kubernetes access and private pre-change project specs. If a project blocks reconciliation, restore the affected spec through Kubernetes if necessary, then reconcile the matching reviewed Git correction. The default project has prune and delete protection. Removing its file alone will leave the policy in place. Avoid deleting projects, Applications or CRDs. Refresh and check conditions, unexpected pruning, certificates and volume identities.

## Phase 4 - Milestone 5 cold-start rehearsal (pending)

Phase 3 must first deliver repeatable disposable guests, verified SSH and inventory for Ansible. Run this test before adopting automation on existing hosts or starting Phase 5 network failover work.

1. Use an isolated cluster, test domain, staging issuer and separate credentials. Keep production DNS, state and traffic untouched. Prepare the OS, Longhorn prerequisites, k3s, Traefik and Argo CD via Ansible.
2. Stage projects and argocd-cm at wave -2. Confirm Kustomize Helm rendering works. Supply the DNS credential and stage cert-manager at -1. Verify six Established CRDs, webhook readiness and a Ready issuer before the full root creates its Certificate. Waves alone cannot prove child readiness.
3. Prepare the Grafana namespace and admin Secret. Stage Longhorn, test dynamic volume provisioning and check ingress TLS. Reconcile the root and verify ten monitoring CRDs at wave -2 before consumers. Check the Longhorn scrape target, Prometheus, Alertmanager and Grafana data source.
4. Require five healthy synced Applications, expected test certificates and a second run without unexpected changes or replacements. Record failures and retry from the failed prerequisite. On failure stop adoption and tear down only reviewed test resources and DNS entries. Repeat from clean state before closing Milestone 5.

Phase 5 covers HAProxy, Keepalived and private wildcard cutover. Phase 6 covers hardening and recovery. Phase 7 covers workload migration.
