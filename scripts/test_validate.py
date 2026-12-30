import unittest

import kubernetes_validate
import yaml

from validate import LOCAL, REPO, ROOT, ManifestLoader, check_access, check_schema, check_version


class ValidationTests(unittest.TestCase):
    def test_revision_policy(self):
        check_version({"version": "v1.20.2"})
        for source in ({"version": "v1.20.*"},
                       {"targetRevision": "HEAD"},
                       {"chart": "external-dns", "targetRevision": "1.*"},
                       {"version": None}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                check_version(source)

    def test_project_boundaries(self):
        def policy(name):
            return yaml.safe_load((ROOT / f"bootstrap/argocd/project-{name}.yaml").read_bytes())["spec"]

        def application(ns, repo=REPO):
            return {"spec": {"destination": {"namespace": ns, "server": LOCAL},
                             "source": {"repoURL": repo}}}

        for project, ns, repo in (("platform", "argocd", REPO), ("default", "grafana", REPO),
                                  ("default", "argocd", "https://charts.longhorn.io"),
                                  ("applications", "argocd", REPO), ("applications", "redis", REPO)):
            with self.subTest(project=project, ns=ns), self.assertRaises(ValueError):
                check_access(policy(project), application(ns, repo))
        for project, ns, api, kind in (("default", "argocd", "rbac.authorization.k8s.io/v1", "ClusterRole"),
                                       ("platform", "monitoring", "argoproj.io/v1alpha1", "Application")):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                check_access(policy(project), application(ns), {"apiVersion": api, "kind": kind, "metadata": {}})

    def test_schema_and_scalar_types(self):
        obj = yaml.load("""
apiVersion: apps/v1
kind: Deployment
metadata: {name: test}
spec:
  replicas: 1
  selector: {matchLabels: {app: test}}
  template:
    metadata: {labels: {app: test}}
    spec:
      containers: [{name: test, image: example, args: [=]}]
""", Loader=ManifestLoader)
        check_schema(obj)
        for key, value in (("repilcas", 2), ("replicas", "two")):
            with self.subTest(key=key), self.assertRaises(kubernetes_validate.ValidationError):
                check_schema({**obj, "spec": {**obj["spec"], key: value}})
