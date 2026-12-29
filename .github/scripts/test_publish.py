"""Offline mock tests for publish bookkeeping. No network or credentials."""
import hashlib, json, os, pathlib, runpy, tempfile, unittest
from unittest.mock import patch

SCRIPT = pathlib.Path(__file__).with_name("publish.py").resolve()

class PublishTests(unittest.TestCase):
    def execute(self, existing=False, bad_digest=False):
        version = "9.8.7.6"
        prefix = f"v{version}"
        sha = "a" * 40
        names = [f"ShiguangCinema-HarmonyOS-v{version}-unsigned.hap"]
        assets = [{"name": n, "digest": "sha256:" + hashlib.sha256(n.encode()).hexdigest(), "state": "uploaded", "size": len(n)} for n in names]
        if bad_digest:
            assets[0]["digest"] = "sha256:" + "0"*64
        state = {"created": False, "published": False}
        draft = {"id":123,"tag_name":prefix,"draft":True,"prerelease":False,"target_commitish":sha,"html_url":"https://github.com/example/repo/releases/tag/"+prefix,"assets":assets}
        def read(args, **kw):
            if "matching-refs" in args[-1]: return "[]"
            if "/releases?per_page=100" in args[-1]:
                return json.dumps([[draft] if (existing or state["created"]) else []])
            if args[-1].endswith("/releases/123/assets?per_page=100"):
                return json.dumps([assets])
            if args[-1].endswith("/releases/123"):
                return json.dumps({**draft,"draft":not state["published"]})
            raise AssertionError(args)
        def write(args, **kw):
            if args[1:3] == ["release","create"]:
                assert "--draft" in args
                state["created"]=True
            elif args[1:4] == ["api","-X","PATCH"]:
                assert args[4].endswith("/releases/123") and "draft=false" in args
                state["published"]=True
            else: raise AssertionError(args)
        with tempfile.TemporaryDirectory() as tmp:
            old=os.getcwd()
            try:
                os.chdir(tmp); pathlib.Path("ci-output").mkdir()
                for n in names: pathlib.Path("ci-output",n).write_bytes(n.encode())
                with patch.dict(os.environ, {"RELEASE_VERSION":version,"GITHUB_SHA":sha,"GITHUB_REPOSITORY":"example/repo","GITHUB_REF":"refs/heads/main","GITHUB_EVENT_NAME":"workflow_dispatch","RELEASE_NOTES":""}), patch("sys.argv",[str(SCRIPT)]), patch("subprocess.check_output",side_effect=read), patch("subprocess.run",side_effect=write), patch("time.sleep"):
                    if existing or bad_digest:
                        with self.assertRaises(SystemExit): runpy.run_path(str(SCRIPT))
                    else: runpy.run_path(str(SCRIPT))
            finally: os.chdir(old)
        self.assertEqual(state["created"], not existing)
        self.assertEqual(state["published"], not existing and not bad_digest)
    def test_harmony(self): self.execute()
    def test_existing_release_is_not_touched(self): self.execute(existing=True)
    def test_failed_digest_leaves_draft(self): self.execute(bad_digest=True)
