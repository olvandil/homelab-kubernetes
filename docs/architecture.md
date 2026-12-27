# Homelab Kubernetes Architecture

## Overview

This repository defines the desired state of the Kubernetes platform and applications running in the homelab.

The cluster follows a GitOps model using ArgoCD.

## Responsibility Split

| Area | Tool |
|---|---|
| Infrastructure provisioning | Terraform |
| Kubernetes cluster | k3s |
| GitOps reconciliation | ArgoCD |
| Ingress routing | Traefik |
| TLS certificates | cert-manager |
| Public DNS automation | ExternalDNS |
| DNS provider | Cloudflare |
| Internal DNS | OPNsense Unbound |

## Repositories

| Repository | Purpose |
|---|---|
| `homelab-terraform` | Proxmox VM provisioning and infrastructure lifecycle |
| `homelab-kubernetes` | Kubernetes platform and application configuration |
| `homelab-ansible` | Future OS and k3s bootstrap automation |

## GitOps Flow

```text
homelab
  bootstrap configuration and projects
  platform
    external-dns
    longhorn
    prometheus-operator-crds
    prometheus-stack
    Grafana resources, issuer and ingress configuration
  applications (ApplicationSet)
    one Application per applications/* directory
```

See the [Application inventory](application-inventory.md) for ownership and
bootstrap dependencies. Terraform provisions machines. The planned Ansible
workflow will prepare hosts, bootstrap k3s and install Argo CD before handing
reconciliation to the root Application.

## Ingress

Existing service names remain in place during migration. The target is a
private wildcard pointing to a floating address managed by Keepalived on two
HAProxy hosts. HAProxy forwards to worker Traefik endpoints. Public access
requires separate review. See [DNS and ingress](dns-and-ingress.md).
