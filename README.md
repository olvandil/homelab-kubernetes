# Homelab Kubernetes Platform

This repository contains the declarative configuration for my self-hosted
k3s platform.

Argo CD reconciles platform services and Kubernetes resources from Git,
providing version-controlled, repeatable and auditable cluster configuration.

The repository forms the Kubernetes and GitOps layer of a wider homelab
platform built around Proxmox, Terraform, Ansible and OPNsense.

## Platform Overview

The platform currently includes:

- Argo CD for GitOps reconciliation
- Traefik for Kubernetes ingress
- cert-manager for automated TLS certificate management
- ExternalDNS for public DNS automation through Cloudflare
- Longhorn for distributed persistent storage
- Prometheus and Grafana for platform observability
- OPNsense Unbound for internal DNS resolution

Infrastructure provisioning is managed separately using Terraform.

Ansible-based operating-system configuration and k3s bootstrap automation
are currently being developed.

## Architecture

```text
GitHub
   |
   v
Argo CD
   |
   v
Kubernetes / k3s
   |
   +-- Traefik
   +-- cert-manager
   +-- ExternalDNS
   +-- Longhorn
   +-- Prometheus / Grafana
```

Public DNS records are currently managed by ExternalDNS through Cloudflare.

Internal DNS is provided by Unbound on OPNsense, with static host overrides
used to direct internal application traffic to Kubernetes ingress.

See [Architecture](docs/architecture.md) and
[DNS and Ingress](docs/dns-and-ingress.md) for more detail.

## Repository Structure

| Path | Purpose |
|---|---|
| `bootstrap/argocd/` | Resources used to bootstrap Argo CD |
| `platform/` | Cluster-wide platform services managed through GitOps |
| `examples/redis/` | Example application deployment |
| `docs/` | Architecture, networking and security design notes |

The `platform/` directory currently contains configuration for:

- Argo CD
- Cluster issuers
- ExternalDNS
- Longhorn
- Observability

## Application ownership

See the [Application inventory](docs/application-inventory.md) for the six
Applications, label filters and installation prerequisites. The root configures
an existing Argo CD installation. k3s supplies Traefik and a separate Helm
release supplies cert-manager.

## GitOps Workflow

1. Platform configuration is changed in Git.
2. The change is reviewed and committed.
3. Argo CD detects the desired-state update.
4. Argo CD reconciles the Kubernetes cluster.
5. Application health and synchronisation status are monitored through
   Argo CD and the observability platform.

## DNS and Ingress

Traefik provides hostname-based routing to Kubernetes services.

cert-manager uses a Cloudflare DNS-01 ClusterIssuer to request and renew TLS
certificates automatically.

ExternalDNS monitors Kubernetes ingress resources and manages the
corresponding public DNS records in Cloudflare.

Internal DNS is currently managed through static Unbound overrides on
OPNsense.

Future work will evaluate:

- Moving applications to the existing internal wildcard once the ingress VIP is operational
- Retiring public ExternalDNS records for private services after verification
- Integration between internal DNS, HAProxy and Kubernetes ingress

The final approach will be selected as the highly available ingress design
is implemented.

## Secrets Management

Secrets are currently created manually using `kubectl` and are not committed
to Git in plaintext.

This provides a safe initial approach while a declarative secrets-management
workflow is being designed.

Planned improvements include:

- SOPS with age encryption
- Evaluation of External Secrets Operator
- Elimination of manual secret creation during bootstrap
- Periodic credential rotation and permissions review

See [Secrets Management](docs/secrets.md) for the current design and planned
direction.

## Current Status

### Implemented

- Argo CD bootstrap and GitOps reconciliation
- Traefik ingress
- Automated TLS with cert-manager and Cloudflare DNS-01
- Public DNS automation with ExternalDNS and Cloudflare
- Longhorn persistent storage
- Prometheus and Grafana observability
- Internal DNS resolution through OPNsense Unbound

### In Progress

- Reusable Terraform virtual-machine provisioning
- Ansible operating-system configuration and k3s bootstrap
- Highly available ingress using HAProxy and virtual IPs
- Automated or wildcard internal DNS
- GitOps-compatible encrypted secrets management
- Migration of additional applications into Kubernetes

## Related Documentation

- [Architecture](docs/architecture.md)
- [DNS and Ingress](docs/dns-and-ingress.md)
- [Secrets Management](docs/secrets.md)

## Security

No plaintext credentials, private keys or API tokens should be committed to
this repository.

Secrets are currently created outside Git while encrypted GitOps secret
management is being developed.

## Local validation

Run `python scripts/validate.py` from the repository root with Python 3.12,
dependencies from `pip install -r scripts/requirements.txt`, kubectl v1.36.2 and Helm v4.2.2. GitHub Actions runs the same
check for pull requests and pushes to main. No cluster credentials are required.
The script downloads charts in temporary directories, checks Application labels,
detects duplicate rendered identities and checks monitoring CRD ownership.
CI requires exact chart versions and Git revision `main`. It validates built-in
resources against strict Kubernetes 1.35 schemas. Argo CD, cert-manager and
monitoring custom resources have separate APIs and are excluded from schema
checks. Review chart compatibility and runtime readiness before rollout.
