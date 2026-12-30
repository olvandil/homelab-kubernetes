# Retiring ExternalDNS for private ingress

Retirement completed in Phase 2. The controller, obsolete public records and dedicated token were removed. Preserve the separate cert-manager DNS-01 credential. The steps below document the retirement procedure and rollback.

Obtain separate approval for each live change. Keep the existing
Unbound overrides, wildcard, public proxy routes and cert-manager DNS-01
credential intact. The internal migration does not require a firewall webhook.

1. Export the zone privately and record TTLs, provider settings, ownership TXT
   markers and every consumer. Compare all eligible Ingress names against the
   live controller arguments and logs. Exclude shared, ACME and unowned records.
2. Verify internal A and AAAA answers, TLS, login and required services from
   trusted clients, VPN and cluster DNS. Check public proxy backends for
   dependencies. Test DNS-01 renewal with a disposable name. Stop on any gap.
3. Save the resolved chart version, values and tracked resource inventory.
   Check the chart supports zero replicas. Render a Git change to stop the
   controller without removing its Application. Verify zero running replicas
   and no alternate writers before editing DNS. Do not narrow a sync filter
   while deletion reconciliation is active.
4. Remove one approved private service's public records and matching ownership
   markers. Wait out prior TTLs and verify authoritative and recursive answers,
   private HTTPS, proxy routes and certificate status. Repeat per service.
5. After an observation period, review finalizers, hooks, shared CRDs and RBAC
   before removing the Application. Plan explicit cleanup for orphaned resources.
   Update the validation inventory and documentation in the same change.
   Revoke only the dedicated controller token after confirming no other use.

## Rollback

Keep reconciliation stopped. Restore affected records and ownership markers
from the export with original TTL and proxy settings. Verify DNS and HTTPS.
Compare the saved controller configuration against the restored zone in dry
run before re-enabling it through Git. If already removed, restore the reviewed
chart and values with reconciliation paused and a valid dedicated credential.
