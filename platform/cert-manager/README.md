# Certificate management

Argo CD renders the Jetstack chart via Kustomize with the original release
name and namespace. The Git source includes the issuer from ../cluster-issuers.
The Helm release record is historical. Do not run Helm upgrade, rollback or
uninstall against these resources while Argo CD owns them.

## Bootstrap and verification

Prepare the cert-manager namespace and DNS-01 credential outside Git. Recover
the ACME account key when restoring an existing installation. Preserve the
webhook CA and allow chart RBAC in kube-system. Do not transform all namespaces.
The six CRDs run at wave -2 with retention and prune protection. Controllers
and webhook run at wave 0, the protected issuer at wave 1. The startup API
check uses Helm post-install hooks which Argo CD runs at PostSync.

Wait for Established CRDs, ready deployments, a working webhook and Ready
issuer before relying on certificates. Test issuance separately. App creation
order alone is insufficient. Verify existing TLS Secrets and renewal times.

## Upgrades and recovery

Pin chart versions and review upstream CRD changes before each upgrade.
Automatic pruning is disabled. Review obsolete resources manually. Before
reversing adoption, pause the parent and child, preserve the live issuer,
CRDs, credentials and certificates, then transfer ownership without cascading
deletion. Verify object identities and webhook readiness before resuming
one controller. Never use Helm uninstall as an ownership transfer.
