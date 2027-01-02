"""Synthetic provider authorization, resource verification and scope checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
import json
import os
import sys
import unittest
from unittest.mock import patch

from odgi import experience, service_links, workspace
from odgi.initiatives import Library
from odgi.store import Refusal


class FakeVault:
    def __init__(self, file=None):
        self.file = file
        self.data = json.loads(file.read_text()) if file and file.exists() else {}

    def access(self, account, action="get", value=None):
        if action == "get":
            return self.data.get(account)
        if action == "remove":
            self.data.pop(account, None)
        else:
            self.data[account] = value
        if self.file:
            self.file.write_text(json.dumps(self.data))


class Provider:
    def __init__(self):
        self.read_only = True
        self.calls = []
        self.repo = True

    def __call__(self, host, path, **q):
        self.calls.append((host, path, q))
        method = q.get("method", "GET")
        if path.startswith("/app-manifests/"):
            assert method == "POST"
            return dict(id=7, client_id="Iv1.synthetic", client_secret="fictional-client-secret",
                        slug="odgi-fictional", permissions=service_links.GH_PERMISSIONS,
                        pem="never keep the generated private key")
        if path == "/login/oauth/access_token":
            assert method == "POST"
            return dict(expires_in=28800, scope="", access_token="ghu_synthetic_test_only",
                        refresh_token="ghr_synthetic_test_only")
        if path.startswith("/applications/"):
            assert method == "DELETE" and q["basic"]
            return {}
        if path == "/user":
            return dict(id=9, login="fictional-owner")
        if path == "/user/installations":
            return dict(installations=[dict(id=51, app_id=7, permissions=service_links.GH_PERMISSIONS)])
        if path == "/user/installations/51/repositories":
            return dict(repositories=[dict(id=101, full_name="example/garden", private=True)] if self.repo else [])
        if path.endswith("/branches"):
            return [{"name": "case/read"}, {"name": "main"}, {"name": "stage"}]
        if path.endswith("/pulls"):
            return [dict(number=11, title="Fictional review",
                         head=dict(ref="case/read", repo=dict(full_name="example/garden")))]
        if path.endswith("/pulls/11"):
            return dict(head=dict(ref="case/read", sha="b"*40, repo=dict(full_name="example/garden")),
                        base=dict(ref="main"), merged=False)
        if path == "/v2/oauth/access_token":
            assert method == "POST"
            if q["fields"].get("grant_type") == "client_credentials":
                return dict(installation_id="icfg_garden", access_token="fictional-short-lived-vercel-token",
                            expires_in=3600, scope=" ".join(sorted(service_links.VERCEL_SCOPES)) if self.read_only
                            else "write:project read:deployment")
            return dict(installation_id="icfg_garden", team_id="team_example",
                        access_token="NeverUseThisExchangeToken", user_id="owner-vercel")
        if path == "/v1/integrations/configuration/icfg_garden":
            assert q["token"] == "fictional-short-lived-vercel-token"
            return dict(id="icfg_garden", teamId="team_example", slug="fictional-team",
                        scopes=list(service_links.VERCEL_SCOPES), projects=["prj_garden"])
        project = dict(id="prj_garden", name="garden", accountId="team_example",
                       link=dict(type="github", org="example", repo="garden", productionBranch="main"))
        if path == "/v10/projects":
            assert q["ids"] == "prj_garden"
            return dict(projects=[project, dict(project, id="prj_foreign", name="foreign")])
        if path == "/v9/projects/prj_garden":
            return project
        if path == "/v6/deployments":
            assert q["projectId"] == "prj_garden" and method == "GET"
            branch = q.get("meta-githubCommitRef", "case/read")
            return dict(deployments=[dict(projectId="prj_garden", uid="dpl_garden", url="garden-case.vercel.app",
                state="READY", target=None, meta=dict(githubOrg="example", githubRepo="garden",
                githubCommitRef=branch, githubCommitSha="b"*40))])
        raise AssertionError((host, path))


def state(url):
    return parse_qs(urlsplit(url).query)["state"][0]


class Connections(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        scope = patch.dict(os.environ, HOME=str(self.home))
        scope.start()
        self.addCleanup(scope.stop)
        self.lib = Library()
        self.addCleanup(self.lib.close)
        self.api = Provider()
        self.vault = FakeVault()
        self.service = service_links.Connections(self.lib, "127.0.0.1:3881", self.api, self.vault)
        self.product = self.lib.call(dict(action="product", name="Garden"))["at"]
        self.at = self.lib.call(dict(action="initiative", at=self.product, name="Reading", type="Research"))["at"]
        self.second = self.lib.call(dict(action="initiative", at=self.product, name="Another case", type="Research"))["at"]

    def call(self, action, at=None, **params):
        return self.service.call(dict(action=action, at=at or self.at, **params))

    def setup_github(self):
        started = self.call("serviceStart", provider="github")
        csrf = state(started["url"])
        manifest = self.service.manifest(csrf)
        self.assertFalse(manifest["public"])
        self.assertEqual(manifest["default_permissions"], service_links.GH_PERMISSIONS)
        with self.assertRaisesRegex(service_links.ConnectionProblem, "state"):
            self.service.finish("github", "register", dict(state="wrong", code="callback-code"))
        self.assertEqual("registered", self.service.finish("github", "register", dict(state=csrf, code="callback-code")))
        self.assertNotIn("pem", self.service.read("github"))
        with self.assertRaisesRegex(service_links.ConnectionProblem, "state"):
            self.service.finish("github", "register", dict(state=csrf, code="callback-code"))
        oauth = self.call("serviceStart", provider="github")
        self.assertIn("code_challenge_method=S256", oauth["url"])
        self.assertEqual("connected", self.service.finish("github", "authorize",
                                                           dict(state=state(oauth["url"]), code="callback-code")))

    def setup_vercel(self):
        start = self.call("serviceStart", provider="vercel", slug="fictional-vercel", client="oac_fictional",
                          secret="fictional-vercel-secret", confirmed=True)
        return self.service.finish("vercel", "authorize", dict(state=state(start["url"]), code="callback-code"))

    def test_connections_require_scoped_authorization_and_keep_secrets_out_of_workspace(self):
        self.setup_github()
        self.assertEqual("connected", self.setup_vercel())
        gh = self.call("serviceList", provider="github")
        vc = self.call("serviceList", provider="vercel")
        self.assertEqual([dict(id="101", name="example/garden")], gh["items"])
        self.assertEqual([dict(id="prj_garden", name="garden")], vc["items"])
        self.assertNotIn("access_token", self.vault.data["vercel"])
        self.assertNotIn("NeverUseThisExchangeToken", json.dumps(self.api.calls))
        versions = self.call("services")
        self.assertEqual({}, versions["bindings"])
        github = self.call("serviceBind", provider="github", resource="101", pull=11, previewBranch="case/read",
                           serviceVersion=versions["serviceVersion"])
        both = self.call("serviceBind", provider="vercel", resource="prj_garden",
                         serviceVersion=github["serviceVersion"])
        self.assertEqual({"github", "vercel"}, set(both["bindings"]))
        self.assertEqual({}, self.call("services", self.second)["bindings"])
        with self.assertRaises(Refusal):
            self.call("serviceUnbind", provider="github", serviceVersion=versions["serviceVersion"])
        workspace_text = self.lib.path.read_text()
        self.assertNotIn("serviceBindings", self.lib.call(dict(action="open", at=self.at))["work"])
        self.assertNotIn("fictional-client-secret", workspace_text)
        self.assertNotIn("ghu_", workspace_text)
        self.assertNotIn("access_token", json.dumps(self.call("services")))
        restarted = service_links.Connections(self.lib, "127.0.0.1:3881", self.api, self.vault)
        self.assertEqual("connected", restarted.status("github")["state"])
        read, failures = restarted.reader(both["bindings"])
        self.assertFalse(failures)
        self.assertTrue(read("github", "/repos/example/garden/branches"))
        self.service.revoke("github")
        _, failures = restarted.reader(both["bindings"])
        self.assertEqual("restricted", failures["github"])
        self.assertEqual({}, self.call("services", self.second)["bindings"])

    def test_cannot_reuse_arbitrary_repository_or_accept_write_scopes(self):
        self.setup_github()
        version = self.call("services")["serviceVersion"]
        denied = self.call("serviceBind", provider="github", resource="arbitrary", serviceVersion=version)
        self.assertEqual({"state": "restricted"}, denied)
        self.api.read_only = False
        self.assertEqual("permissions", self.setup_vercel())
        self.assertEqual({}, self.service.read("vercel"))
        self.assertFalse(any(call[1] in ("/v10/projects", "/v6/deployments") for call in self.api.calls))

    def test_scope_discovery_only_and_denial_keeps_manual_link(self):
        self.setup_github()
        self.setup_vercel()
        initial = self.call("services")
        child = self.call("serviceBind", provider="github", resource="101", pull=11,
                          serviceVersion=initial["serviceVersion"])
        self.call("serviceBind", provider="vercel", resource="prj_garden", serviceVersion=child["serviceVersion"])
        runtime = experience.Experience(self.lib, services=self.service)
        config = self.lib.call(dict(action="experience", at=self.at))
        runtime.call(dict(action="experienceSettings", at=self.at, versionExperience=config["version"],
            settings=dict(path="/work/reading", links={"preview": dict(url="http://127.0.0.1:8000/work")})))
        rows = runtime.call(dict(action="experience", at=self.at))["rows"]
        self.assertEqual("http://127.0.0.1:8000/work", rows["preview"]["link"]["url"])
        self.assertEqual("https://garden-case.vercel.app/work/reading", rows["preview"]["observed"]["url"])
        self.api.repo = False
        rows = runtime.call(dict(action="experience", at=self.at))["rows"]
        self.assertNotIn("link", rows["repository"])
        self.assertEqual("http://127.0.0.1:8000/work", rows["preview"]["link"]["url"])
        self.assertEqual("missing", runtime.call(dict(action="experience", at=self.second))["rows"]["preview"]["state"])


def fixture_host():
    factory = service_links.Connections
    fake = Provider()
    vault = FakeVault(Path.home() / "fixture-vault")
    with patch.object(service_links, "Connections", side_effect=lambda library, host: factory(library, host, fake, vault)):
        workspace.serve(SimpleNamespace(port=0, allow=[], model=None))


if __name__ == "__main__":
    if sys.argv[1:] == ["--serve-fixture"]:
        fixture_host()
    else:
        unittest.main()
