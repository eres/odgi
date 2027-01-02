"""Synthetic version sources and contract tests. No external calls or credentials."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from odgi import experience, store, workspace

OLD, CHANGE, MERGE, LIVE = (c * 40 for c in "abcd")
GRANT = dict(repo="example/garden", project="prj_garden", team="team_example",
             previewBranch="case/reading", stagingBranch="staging", pull=3,
             restricted=["preview"])


def deploy(revision=OLD, branch="case/reading", *, state="READY", target=None, uid="dpl_old", **extra):
    return dict(uid=uid, projectId="prj_garden", name="garden", state=state, target=target,
                url=f"{uid.lower().replace('_', '-')}.vercel.app", created=1,
                meta=dict(githubOrg="example", githubRepo="garden", githubCommitRef=branch,
                          githubCommitSha=revision), **extra)


class ProviderFixture:
    def __init__(self, mode="failed", restricted=()):
        self.mode = mode
        self.restricted = restricted
        self.calls = []

    def __call__(self, provider, path, **query):
        self.calls.append((provider, path, query))
        if provider in self.restricted:
            raise experience.Unavailable("restricted")
        if provider == "github":
            if "/pulls/" in path:
                ref = "other" if self.mode == "mismatch" else "case/reading"
                return dict(head=dict(repo=dict(full_name="example/garden"), ref=ref, sha=CHANGE),
                            base=dict(ref="main"), merged=True, merge_commit_sha=MERGE)
            if "/commits/" in path:
                return dict(sha=CHANGE)
            if "/compare/" in path:
                return dict(status="ahead" if self.mode == "promoted" else "behind")
        if path == "/v9/projects/prj_garden":
            if self.mode == "restricted":
                raise experience.Unavailable("restricted")
            return dict(id="prj_garden", accountId="team_example",
                        link=dict(type="github", org="example", repo="garden", repoId=123),
                        ssoProtection=dict(deploymentType="preview"),
                        targets=dict(production=dict(id="dpl_live")) if self.mode != "unaliased" else {})
        if path == "/v13/deployments/dpl_live":
            return deploy(LIVE, "main", target="production", uid="dpl_live", readySubstate="PROMOTED")
        if path == "/v6/deployments":
            assert query["projectId"] == "prj_garden"
            ref = query["meta-githubCommitRef"]
            if ref == "main":
                return dict(deployments=[deploy(MERGE, ref, target="production", uid="dpl_pending", state="READY")])
            if ref == "staging":
                return dict(deployments=[deploy(LIVE, ref, target="staging", uid="dpl_stage")])
            wrong_project = deploy(CHANGE, uid="dpl_wrong")
            wrong_project.update(projectId="prj_other", created=20)
            wrong_repo = deploy(CHANGE, uid="dpl_wrongrepo")
            wrong_repo.update(created=19)
            wrong_repo["meta"]["githubRepo"] = "other"
            wrong_branch = deploy(CHANGE, "other", uid="dpl_branch")
            wrong_branch.update(created=18)
            custom = deploy(CHANGE, uid="dpl_custom", customEnvironmentId="env_staging")
            custom.update(created=17)
            latest = deploy(CHANGE, uid="dpl_next",
                            state={"promoted": "READY", "pending": "QUEUED"}.get(self.mode, "ERROR"))
            latest.update(created=16)
            return dict(deployments=[wrong_branch, custom, wrong_repo, wrong_project, deploy(), latest])
        raise AssertionError((provider, path, query))


class ExperienceTests(unittest.TestCase):
    def test_separate_attempt_from_ready_and_match_scope(self):
        read = ProviderFixture()
        rows = experience.resolve(read, GRANT, "/work/reading")
        self.assertEqual("failed", rows["preview"]["state"])
        self.assertEqual(CHANGE, rows["preview"]["change"])
        self.assertEqual(OLD, rows["preview"]["link"]["revision"])
        self.assertTrue(rows["preview"]["link"]["restricted"])
        self.assertEqual("https://dpl-old.vercel.app/work/reading", rows["preview"]["link"]["url"])
        self.assertEqual("undeployed", rows["production"]["state"])
        self.assertEqual(LIVE, rows["production"]["link"]["revision"])
        self.assertEqual("https://dpl-stage.vercel.app/work/reading", rows["staging"]["link"]["url"])
        self.assertTrue(all(call[0] in ("github", "vercel") for call in read.calls))

    def test_pending_then_promoted_and_production_ready_without_promotion(self):
        for mode, preview, production in (("pending", "pending", "undeployed"),
                                          ("promoted", "ready", "ready"),
                                          ("unaliased", "failed", "undeployed")):
            with self.subTest(mode=mode):
                rows = experience.resolve(ProviderFixture(mode), GRANT, "/work/reading")
                self.assertEqual(preview, rows["preview"]["state"])
                self.assertEqual(production, rows["production"]["state"])
                if mode == "unaliased":
                    self.assertNotIn("link", rows["production"])

    def test_release_sha_alone_with_staged_substate_is_not_active(self):
        read = ProviderFixture("promoted")

        def staged(provider, path, **query):
            response = read(provider, path, **query)
            if "/v13/" in path:
                response.update(readySubstate="STAGED")
            return response

        rows = experience.resolve(staged, GRANT, "/work/reading")
        self.assertEqual({"state": "unverified", "change": MERGE}, rows["production"])

    def test_denied_and_wrong_pr_never_offer_unrelated_preview(self):
        for read, state in ((ProviderFixture("restricted"), "restricted"), (ProviderFixture("mismatch"), "mismatch")):
            rows = experience.resolve(read, GRANT, "/work/reading")
            self.assertEqual(dict(state=state), rows["preview"])

    def test_read_api_uses_fixed_get_and_distinguishes_denial_from_missing_metadata(self):
        with patch.dict("os.environ", {"ODGI_EXPERIENCE_VERCEL_TOKEN": "fictional"}):
            read = experience.ReadAPI()
        for status, state in ((403, "restricted"), (404, "notFound"), (302, "unverified")):
            with self.subTest(status=status):
                reply = Mock(status=status)
                with patch.object(experience, "HTTPSConnection") as connect:
                    connection = connect.return_value
                    connection.getresponse.return_value = reply
                    with self.assertRaisesRegex(experience.Unavailable, state):
                        read("vercel", "/v9/projects/prj_garden")
                    connect.assert_called_once_with("api.vercel.com", timeout=3)
                    self.assertEqual(("GET", "/v9/projects/prj_garden"), connection.request.call_args.args)
                    connection.close.assert_called_once_with()

    def test_settings_reject_unsafe_and_ambiguous_targets(self):
        for value in ("javascript:alert(1)", "file:///etc/hosts", "https://a@b.test/", "https://example.test/?key=abc",
                      "https://example.test/#token", "https://example.test/hi%0a", "http://example.test/case",
                      "https://example.test/%2e%2e", "https://example.test//else"):
            with self.subTest(value=value), self.assertRaises(store.Refusal):
                experience.valid_url(value)
        for value in ("http://127.0.0.1:9000/work", "http://[::1]/work", "https://example.test/a%20b"):
            self.assertEqual(value, experience.valid_url(value))
        for value in ("//elsewhere.test", "/a/../b", "/%2Felse", "/%255Celse", "work"):
            with self.subTest(value=value), self.assertRaises(store.Refusal):
                experience.normalize({"path": value}, False)

    def test_manual_priority_and_no_production_fallback(self):
        config = experience.normalize(dict(path="/work/reading",
            links=dict(preview=dict(url="http://127.0.0.1:9000/work/reading", revision="local-v2"))), False)
        serv = experience.Experience(None, ProviderFixture())
        snapshot = dict(settings=config, base="https://garden.example", grant=GRANT, version="a", history=[])
        rows = serv.view(snapshot)["rows"]
        self.assertEqual("local-v2", rows["preview"]["link"]["revision"])
        self.assertEqual(OLD, rows["preview"]["observed"]["revision"])
        self.assertEqual("https://garden.example/work/reading", rows["production"]["link"]["url"])
        self.assertEqual(LIVE, rows["production"]["observed"]["revision"])
        rows = serv.view(dict(snapshot, grant={}, settings={"path": "/work/reading"}))["rows"]
        self.assertEqual(dict(state="missing"), rows["preview"])
        self.assertIn("link", rows["production"])
        config["links"]["preview"]["url"] = "https://garden.example/work/reading"
        rows = serv.view(dict(snapshot, grant={}))["rows"]
        self.assertEqual("same", rows["preview"]["state"])
        self.assertIsNone(rows["preview"]["link"])

    def test_history_retains_exact_revision_and_requires_current_grant_to_show(self):
        grant = GRANT.copy()
        v = dict(role="preview", url="https://dpl-old.vercel.app/work/reading", source="vercel", revision=OLD,
                 grant=store.digest(store.encode(grant)), deployment="dpl_old", restricted=True)
        snapshot = dict(settings={"path": "/work/reading"}, base="", grant=grant, version="", history=[v])
        server = experience.Experience(None, ProviderFixture("promoted"))
        self.assertEqual([v], server.view(snapshot)["history"])
        self.assertEqual("https://dpl-next.vercel.app/work/reading",
                         server.view(snapshot)["rows"]["preview"]["link"]["url"])
        self.assertEqual([], server.view(dict(snapshot, grant={}))["history"])
        self.assertEqual([], server.view(dict(snapshot, grant=dict(grant, previewBranch="another")))["history"])

    def test_bad_grant_permissions_cannot_activate_lookups(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            f = home / "experience-grants.json"
            f.write_text(json.dumps({"p": {"i": GRANT}}))
            f.chmod(0o644)
            p = dict(contexts={"product": {}}, identity="id")
            snapshot = experience.local(SimpleNamespace(home=home), p, {}, "p", "i", dict(action="experience"))
            self.assertEqual({"invalid": True}, snapshot["grant"])


def fixture_host():
    def response(_self, provider, path, **query):
        mode_file = Path.home() / "fixture-mode"
        mode = mode_file.read_text().strip() if mode_file.exists() else "failed"
        return ProviderFixture(mode)(provider, path, **query)

    with patch.object(experience.ReadAPI, "__call__", response):
        workspace.serve(SimpleNamespace(port=0, allow=[], model=None))


if __name__ == "__main__":
    if sys.argv[1:] == ["--serve-fixture"]:
        fixture_host()
    else:
        unittest.main()
