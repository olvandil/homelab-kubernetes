"""Render independent Argo sources in clean temporary directories, without cluster access."""
import os
import pathlib
import shutil
import subprocess
import tempfile

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = "https://github.com/olvandil/homelab-kubernetes.git"
CATEGORY = "homelab.watworld.uk/category"
LAYER = "homelab.watworld.uk/layer"
PART = "app.kubernetes.io/part-of"
EXPECTED = {
    "homelab": "bootstrap", "platform": "bootstrap", "longhorn": "storage",
    "external-dns": "networking", "prometheus-stack": "observability",
    "prometheus-operator-crds": "observability",
}


def render(*args):
    output = subprocess.check_output(args)
    return [obj for obj in yaml.load_all(output, Loader=getattr(yaml, "CBaseLoader", yaml.BaseLoader)) if obj]


def check_labels(meta, category, layer):
    labels = meta.get("labels", {})
    if (labels.get(CATEGORY), labels.get(LAYER), labels.get(PART)) != (category, layer, "homelab"):
        raise ValueError(f"Unexpected labels on {meta['name']}")


def validate(root):
    owners = {}
    apps = {}
    template = []

    def record(owner, objects):
        if not objects:
            raise ValueError(f"Empty render for {owner}")
        print(owner, len(objects), flush=True)
        for obj in objects:
            meta = obj["metadata"]
            key = (obj["apiVersion"].split("/")[0], obj["kind"],
                   meta.get("namespace", ""), meta["name"])
            if key in owners:
                raise ValueError(f"Duplicate {key} in {owner} and {owners[key]}")
            owners[key] = owner
            if obj["kind"] == "Application":
                apps[meta["name"]] = obj
            if obj["kind"] == "ApplicationSet":
                template.append(obj["spec"]["template"]["metadata"])
            if obj["kind"] == "CustomResourceDefinition" and meta["name"].endswith(".monitoring.coreos.com") and owner != "prometheus-operator-crds":
                raise ValueError("Monitoring CRDs must have a dedicated owner")

    def build(path):
        return render("kubectl", "kustomize", str(root / path), "--enable-helm")

    record("homelab", build("bootstrap/argocd"))
    record("platform", build(apps["platform"]["spec"]["source"]["path"]))
    if set(apps) != EXPECTED.keys() or len(template) != 1:
        raise ValueError("Review the Application inventory")
    check_labels(template[0], "workloads", "applications")
    for name, obj in apps.items():
        check_labels(obj["metadata"], EXPECTED[name], "bootstrap" if name == "homelab" else "platform")
        if name in ("homelab", "platform"):
            continue
        spec = obj["spec"]
        sources = spec.get("sources") or [spec["source"]]
        source = sources[0]
        if source["repoURL"] == REPO:
            record(name, build(source["path"]))
            continue
        version = str(source["targetRevision"])
        if name == "external-dns" and version == "1.*":
            # Validate the observed release while the live source still floats.
            version = "1.24.0"
        args = ["helm", "template", name, source["chart"], "--repo", source["repoURL"],
                "--version", version, "--include-crds"]
        if "namespace" in spec["destination"]:
            args.extend(["--namespace", spec["destination"]["namespace"]])
        for path in source.get("helm", {}).get("valueFiles", []):
            if not path.startswith("$values/") or not any(s.get("ref") == "values" and s["repoURL"] == REPO for s in sources):
                raise ValueError("Check Helm value source")
            args.extend(["-f", str(root / path.removeprefix("$values/"))])
        record(name, render(*args))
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
