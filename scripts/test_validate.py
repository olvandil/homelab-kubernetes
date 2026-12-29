import unittest

import kubernetes_validate
import yaml

from validate import ManifestLoader, check_schema, check_version


class ValidationTests(unittest.TestCase):
    def test_revision_policy(self):
        check_version({"version": "v1.20.2"})
        for source in ({"version": "v1.20.*"},
                       {"targetRevision": "HEAD"},
                       {"chart": "external-dns", "targetRevision": "1.*"},
                       {"version": None}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                check_version(source)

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
