# DNS & Ingress

## Overview

The homelab uses separate solutions for public and internal DNS to allow a gradual migration from the existing infrastructure.

Public DNS changes require explicit approval.

Internal DNS is currently managed manually by Unbound on OPNsense.

This allows existing services hosted behind Nginx Proxy Manager to continue operating while new services are migrated to Kubernetes.

---

## Public DNS

Public DNS is hosted by Cloudflare.

Ingress resources do not publish public addresses. Cloudflare DNS-01 challenges remain automated by cert-manager.

### Managed Domain

- `watworld.uk`

---

## Internal DNS

Internal DNS is provided by Unbound running on OPNsense.

Static overrides are currently used to direct Kubernetes applications to the Traefik ingress controller.

Example:

| Hostname | Destination |
|----------|-------------|
| argocd.watworld.uk | Traefik |
| grafana.watworld.uk | Traefik |
| longhorn.watworld.uk | Traefik |

NGINX remains a separate public path. The internal wildcard under apps.watworld.uk points at a planned VIP. Keep the three working overrides and existing WAN forwarding unchanged during bootstrap.

---

## Ingress

Traefik is the cluster ingress controller.

It is responsible for routing incoming HTTP(S) requests to Kubernetes Services based on hostname.

Example flow:

```
Client
    │
    ▼
Traefik
    │
    ▼
Ingress
    │
    ▼
Service
    │
    ▼
Pods
```

---

## TLS

TLS certificates are managed by cert-manager using a Cloudflare DNS-01 ClusterIssuer.

Certificates are requested automatically when a Certificate resource is deployed.

---

## Migration Strategy

The migration from the existing infrastructure is intentionally gradual.

Current production services continue to use Nginx Proxy Manager.

The target migration sequence is as follows.

1. Deploying the application to Kubernetes.
2. Creating an internal Unbound override pointing to Traefik.
3. Verifying functionality.
4. Keeping the service private unless a public route and DNS record are explicitly approved.
5. Retiring the previous Nginx Proxy Manager configuration.

This approach minimises disruption while allowing both platforms to coexist during the migration.

---

## Future Improvements

- Automate Kubernetes secrets using SOPS or External Secrets Operator.
- Keep existing overrides until the internal wildcard reaches a tested ingress VIP. Verify routing, access and TLS before switching names. Preserve Cloudflare DNS-01.
- Introduce a highly available ingress endpoint using a dedicated virtual IP.
- Review NGINX separately if its public services migrate.