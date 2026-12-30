"""Render independent Argo sources in clean temporary directories, without cluster access."""
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import kubernetes_validate
import yaml


class ManifestLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    # CRD enums can contain a literal equals sign. Keep normal scalar typing.
    yaml_implicit_resolvers = {
        key: entries for key, entries in yaml.SafeLoader.yaml_implicit_resolvers.items()
        if key != "="
    }


def check_schema(obj):
    group = obj["apiVersion"].split("/")[0]
    if group in {"argoproj.io", "cert-manager.io", "monitoring.coreos.com"}:
        return
    kubernetes_validate.validate(obj, "1.35.0", strict=True)


def check_version(source):
    if "chart" in source or "version" in source:
        version = source.get("targetRevision", source.get("version", ""))
        if not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", str(version)):
            raise ValueError(f"Expected exact chart version, got {version}")
    elif source.get("targetRevision") != "main":
        raise ValueError("Git sources must track main")


ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = "https://github.com/olvandil/homelab-kubernetes.git"
CATEGORY = "homelab.watworld.uk/category"
LAYER = "homelab.watworld.uk/layer"
PART = "app.kubernetes.io/part-of"
EXPECTED = {
    "cert-manager": "security",
    "homelab": "bootstrap", "longhorn": "storage",
    "grafana": "observability", "prometheus-stack": "observability",
}


def render(*args):
    output = subprocess.check_output(args)
    objects = [obj for obj in yaml.load_all(output, Loader=ManifestLoader) if obj]
    for obj in objects:
        check_schema(obj)
    return objects


def check_labels(meta, category, layer):
    labels = meta.get("labels", {})
    if (labels.get(CATEGORY), labels.get(LAYER), labels.get(PART)) != (category, layer, "homelab"):
        raise ValueError(f"Unexpected labels on {meta['name']}")


LOCAL = "https://kubernetes.default.svc"
CHART_REPOS = {
    "grafana": "https://grafana-community.github.io/helm-charts",
    "cert-manager": "https://charts.jetstack.io",
    "kube-prometheus-stack": "https://prometheus-community.github.io/helm-charts",
    "prometheus-operator-crds": "https://prometheus-community.github.io/helm-charts",
}


def check_access(policy, app, obj=None):
    spec = app["spec"]
    if spec["destination"] not in policy["destinations"]:
        raise ValueError(f"Destination denied: {spec['destination']}")
    for src in spec.get("sources") or [spec["source"]]:
        if src["repoURL"] not in policy["sourceRepos"]:
            raise ValueError(f"Repository denied: {src['repoURL']}")
    if obj is None:
        return
    rule = {"group": obj["apiVersion"].rpartition("/")[0], "kind": obj["kind"]}
    namespace = obj["metadata"].get("namespace")
    if not namespace and rule in policy.get("clusterResourceWhitelist", []):
        return
    target = {"server": LOCAL, "namespace": namespace or spec["destination"]["namespace"]}
    if target not in policy["destinations"] or rule not in policy["namespaceResourceWhitelist"]:
        raise ValueError(f"Project denied {rule} in {target}")


def validate(root):
    owners = {}
    monitoring_crds = set()
    certificate_crds = set()
    monitors = []
    expected_monitor = []
    apps = {}
    template = []

    def record(owner, objects):
        if not objects:
            raise ValueError(f"Empty render for {owner}")
        print(owner, len(objects), flush=True)
        for obj in objects:
            if owner in EXPECTED and owner != "homelab":
                check_access(policies[apps[owner]["spec"]["project"]], apps[owner], obj)
            meta = obj["metadata"]
            key = (obj["apiVersion"].split("/")[0], obj["kind"],
                   meta.get("namespace", ""), meta["name"])
            if key in owners:
                raise ValueError(f"Duplicate {key} in {owner} and {owners[key]}")
            owners[key] = owner
            if obj["kind"] == "Application":
                spec = obj["spec"]
                for source in spec.get("sources") or [spec["source"]]:
                    check_version(source)
                apps[meta["name"]] = obj
            if obj["kind"] == "ApplicationSet":
                check_version(obj["spec"]["template"]["spec"]["source"])
                for generator in obj["spec"]["generators"]:
                    check_version({"targetRevision": generator["git"]["revision"]})
                template.append(obj["spec"]["template"]["metadata"])
            if obj["kind"] == "CustomResourceDefinition" and meta["name"].endswith(".monitoring.coreos.com"):
                annotations = meta.get("annotations", {})
                options = set(annotations.get("argocd.argoproj.io/sync-options", "").split(","))
                if (owner != "prometheus-stack" or
                        annotations.get("argocd.argoproj.io/sync-wave") != "-2" or
                        not {"Prune=false", "Delete=false"} <= options):
                    raise ValueError(f"Check monitoring CRD ownership and protection: {key}")
                monitoring_crds.add(meta["name"])
            if obj["kind"] == "CustomResourceDefinition" and meta["name"].endswith(".cert-manager.io"):
                annotations = meta.get("annotations", {})
                if (owner != "cert-manager" or annotations.get("helm.sh/resource-policy") != "keep" or
                        annotations.get("argocd.argoproj.io/sync-wave") != "-2" or
                        annotations.get("argocd.argoproj.io/sync-options") != "Prune=false,Delete=false"):
                    raise ValueError(f"Check certificate CRD ownership and protection: {key}")
                certificate_crds.add(meta["name"])
            if obj["kind"] == "ClusterIssuer":
                annotations = meta.get("annotations", {})
                if (owner != "cert-manager" or annotations.get("argocd.argoproj.io/sync-wave") != "1" or
                        annotations.get("argocd.argoproj.io/sync-options") != "Prune=false,Delete=false"):
                    raise ValueError("Check issuer ownership, ordering and protection")
            if obj["kind"] == "ServiceMonitor" and meta["name"] == "longhorn-prometheus-servicemonitor":
                if owner != "prometheus-stack":
                    raise ValueError("Longhorn monitoring must be owned by prometheus-stack")
                monitors.append(obj)

    def build(path):
        return render("kubectl", "kustomize", str(root / path), "--enable-helm")

    for path in root.rglob("kustomization.yaml"):
        for chart in yaml.safe_load(path.read_bytes()).get("helmCharts", []):
            check_version({"version": chart.get("version")})
            if chart.get("name") not in CHART_REPOS or chart.get("repo") != CHART_REPOS[chart["name"]]:
                raise ValueError(f"Unapproved chart source in {path}")
    bootstrap = build("bootstrap/argocd")
    policies = {o["metadata"]["name"]: o["spec"] for o in bootstrap if o["kind"] == "AppProject"}
    platform = policies["platform"]
    if (set(platform["sourceRepos"]) != {REPO, "https://charts.longhorn.io"} or
            any(d["server"] != LOCAL or d["namespace"] not in {
                "monitoring", "longhorn-system", "grafana", "cert-manager", "kube-system"
            } for d in platform["destinations"]) or "*" in str(platform)):
        raise ValueError("Review platform access")
    default = policies["default"]
    if (default["sourceRepos"] != [REPO] or default.get("clusterResourceWhitelist") or
            default["destinations"] != [{"namespace": "argocd", "server": LOCAL}] or
            "*" in str(default)):
        raise ValueError("Review root access")
    record("homelab", bootstrap)
    for resource in bootstrap:
        check_access(default, apps["homelab"], resource)
    workload = next(obj["spec"] for obj in bootstrap
                    if obj["kind"] == "AppProject" and obj["metadata"]["name"] == "applications")
    if (workload.get("sourceRepos") != [REPO] or workload.get("destinations") or
            workload.get("clusterResourceWhitelist") or
            workload.get("namespaceResourceBlacklist") != [{"group": "*", "kind": "*"}]):
        raise ValueError("Review workload permissions before enabling deployment")
    generator = next(obj["spec"]["template"]["spec"] for obj in bootstrap
                     if obj["kind"] == "ApplicationSet" and obj["metadata"]["name"] == "applications")
    if (generator["project"] != "applications" or generator["source"]["repoURL"] != REPO or
            "CreateNamespace=true" in generator.get("syncPolicy", {}).get("syncOptions", [])):
        raise ValueError("Workloads must use the restricted project and existing namespaces")
    prerequisites = {("AppProject", "default"), ("AppProject", "platform"), ("AppProject", "applications"),
                     ("ConfigMap", "argocd-cm")}
    waves = {(obj["kind"], obj["metadata"]["name"]):
             int(obj["metadata"].get("annotations", {}).get("argocd.argoproj.io/sync-wave", 0))
             for obj in bootstrap}
    if not prerequisites <= waves.keys() or max(waves[k] for k in prerequisites) >= min(
            wave for (kind, name), wave in waves.items() if kind in ("Application", "ApplicationSet")):
        raise ValueError("Bootstrap projects and settings must precede Applications")
    for group, kind, name in (("v1", "ConfigMap", "argocd-cmd-params-cm"),
                              ("networking.k8s.io", "Ingress", "argocd-server"),
                              ("cert-manager.io", "Certificate", "argocd")):
        if owners.get((group, kind, "argocd", name)) != "homelab":
            raise ValueError(f"Bootstrap must own {kind}/{name}")
    if set(apps) != EXPECTED.keys() or len(template) != 1:
        raise ValueError("Review the Application inventory")
    check_labels(template[0], "workloads", "applications")
    for name, obj in apps.items():
        check_labels(obj["metadata"], EXPECTED[name], "bootstrap" if name == "homelab" else "platform")
        if obj["spec"]["project"] != ("default" if name == "homelab" else "platform"):
            raise ValueError(f"Unexpected project for {name}")
        if name == "homelab":
            continue
        spec = obj["spec"]
        check_access(policies[spec["project"]], obj)
        sources = spec.get("sources") or [spec["source"]]
        source = sources[0]
        if source["repoURL"] == REPO:
            record(name, build(source["path"]))
            continue
        version = str(source["targetRevision"])

        args = ["helm", "template", name, source["chart"], "--repo", source["repoURL"],
                "--version", version, "--include-crds"]
        if "namespace" in spec["destination"]:
            args.extend(["--namespace", spec["destination"]["namespace"]])
        for path in source.get("helm", {}).get("valueFiles", []):
            if not path.startswith("$values/") or not any(s.get("ref") == "values" and s["repoURL"] == REPO for s in sources):
                raise ValueError("Check Helm value source")
            args.extend(["-f", str(root / path.removeprefix("$values/"))])
        rendered = render(*args)
        record(name, rendered)
        for extra in sources[1:]:
            if extra.get("path"):
                if extra["repoURL"] != REPO:
                    raise ValueError("Cannot validate an external Git overlay locally")
                record(name, build(extra["path"]))
        if name == "longhorn":
            # Compare the transferred monitor against the same pinned chart.
            expected_monitor = [obj for obj in render(*args, "--set", "metrics.serviceMonitor.enabled=true")
                                if obj["kind"] == "ServiceMonitor"]
    if owners.get(("v1", "PersistentVolumeClaim", "grafana", "grafana")) != "grafana":
        raise ValueError("The Grafana Application must own its existing PVC")
    for group, kind in (("networking.k8s.io", "Ingress"), ("cert-manager.io", "Certificate")):
        if owners.get((group, kind, "longhorn-system", "longhorn")) != "longhorn":
            raise ValueError(f"Longhorn must own its {kind}")
    if (len(certificate_crds) != 6 or
            owners.get(("cert-manager.io", "ClusterIssuer", "", "letsencrypt-cloudflare")) != "cert-manager"):
        raise ValueError("Review cert-manager APIs and issuer")
    if len(monitoring_crds) != 10:
        raise ValueError("Review the monitoring CRD inventory")
    if len(monitors) != 1 or monitors != expected_monitor:
        raise ValueError("Longhorn ServiceMonitor differs from the pinned chart")
    for path in sorted((root / "applications").glob("*")):
        if path.is_dir() and not path.name.startswith("."):
            record(path.name, build(path))
    print("Redis example", len(build("examples/redis")))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for folder in ("bootstrap", "platform", "applications", "examples"):
            if (ROOT / folder).exists():
                shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns("charts"))
        os.environ["HELM_REPOSITORY_CONFIG"] = str(root / "repositories.yaml")
        os.environ["HELM_REPOSITORY_CACHE"] = str(root / "cache")
        validate(root)
