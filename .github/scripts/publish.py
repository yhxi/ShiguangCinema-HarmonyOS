"""Only run from a trusted main-branch manual dispatch after a successful build."""
import hashlib, json, os, pathlib, re, subprocess, sys, time

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()

version = os.environ["RELEASE_VERSION"]
sha, repo = os.environ["GITHUB_SHA"], os.environ["GITHUB_REPOSITORY"]
assert os.environ["GITHUB_REF"] == "refs/heads/main"
assert os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch"
assert re.fullmatch(r"(0|[1-9]\d*)(\.(0|[1-9]\d*)){2,3}", version)
assert re.fullmatch(r"[0-9a-f]{40}", sha)
tag = f"v{version}"
names = [f"ShiguangCinema-HarmonyOS-v{version}-unsigned.hap"]
out = pathlib.Path("ci-output")
assert sorted(p.name for p in out.iterdir()) == sorted(names), "Unexpected release files"
digests = {n: "sha256:" + hashlib.sha256((out / n).read_bytes()).hexdigest() for n in names}
assert all((out/n).stat().st_size > 0 for n in names)
# Do not create a downgrade or overwrite any existing tag/release.
pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"))
releases = [dict(tagName=r["tag_name"], isDraft=r["draft"], isPrerelease=r["prerelease"], assets=r["assets"]) for page in pages for r in page]
for r in releases:
    m = re.fullmatch(r"v(\d+\.\d+\.\d+(?:\.\d+)?)", r["tagName"])
    if r["tagName"] == tag:
        raise SystemExit(f"Release {tag} already exists; no changes made.")
    # Shared old tags can be for either platform, so compare platform-specific releases.
    if m and not r["isPrerelease"] and not r["isDraft"]:
        assert tuple(map(int, version.split("."))) > tuple(map(int, m.group(1).split("."))), "Release version must increase"
refs = json.loads(gh("api", f"repos/{repo}/git/matching-refs/tags/{tag}"))
assert not any(r["ref"] == f"refs/tags/{tag}" for r in refs), "Tag already exists"
# Create a draft first; the updater cannot observe an incomplete upload.
notes = os.environ.get("RELEASE_NOTES", "").strip() or f"HarmonyOS {version}: GitHub Actions build and regression tests passed. Device/interactive verification is not implied."
subprocess.run(["gh", "release", "create", tag, *[str(out/n) for n in names], "--repo", repo, "--target", sha,
                "--title", f"时光影院鸿蒙版 {tag}", "--notes", notes, "--draft"], check=True)
# Drafts need not be returned by the public release-by-tag endpoint.
pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"))
matches = [r for page in pages for r in page if r["tag_name"] == tag]
assert len(matches) == 1 and matches[0]["draft"] and matches[0]["target_commitish"] == sha, "Expected exact draft"
release_id = int(matches[0]["id"])
for _ in range(12):
    pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases/{release_id}/assets?per_page=100"))
    assets = [a for page in pages for a in page]
    if ({a["name"]: a.get("digest") for a in assets} == digests
            and all(a["state"] == "uploaded" and a["size"] == (out/a["name"]).stat().st_size for a in assets)):
        break
    time.sleep(5)
else:
    raise SystemExit("Release asset SHA-256 verification failed; left draft unpublished.")
subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{repo}/releases/{release_id}",
                "-F", "draft=false", "-f", "make_latest=true", "--silent"], check=True)
result = json.loads(gh("api", f"repos/{repo}/releases/{release_id}"))
assert not result["draft"] and not result["prerelease"] and result["tag_name"] == tag
assert {a["name"]: a.get("digest") for a in result["assets"]} == digests
print(result["html_url"])
