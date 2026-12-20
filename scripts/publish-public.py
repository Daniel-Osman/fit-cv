"""Dual-publish export engine: derived one-way public export of this repo.

The private repo (where this script lives) is the only source of truth.
This script archives private HEAD into a fresh staging dir outside the
project, deletes every privatePath / safety-floor path from staging only,
scrubs references to the excluded corpus out of shipped text files,
verifies the result, and — only with an explicit --push in an approved
run — force-with-lease pushes the staging repo's single squashed commit
to the public repo's publicBranch.

It never pushes this private repo itself: no push command ever targets
the project root (whose origin may be the public URL). Configuration is
read from publish.json in the working tree, so uncommitted config
changes govern; uncommitted file changes are reported and left
unpublished (only HEAD is archived).

Dry-run is the default: mode prints, verify runs, and no push happens.
"""

from __future__ import annotations

import argparse
import fnmatch
import io
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path

BINARY_EXTS = {
    ".pdf",
    ".gif",
    ".png",
    ".jpg",
    ".jpeg",
    ".ico",
    ".woff",
    ".woff2",
    ".zip",
    ".gz",
    ".pyc",
    ".dll",
    ".exe",
    ".pdb",
}
COMMIT_NAME = "fit-cv dual-publish"
COMMIT_EMAIL = "dual-publish@local"


def run(cmd, cwd=None, env_extra=None, binary=False):
    """Run a command, capturing output as text (or bytes if binary)."""
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=not binary,
        check=False,
    )


def git(repo, *args, binary=False):
    return run(["git", "-C", str(repo), *args], binary=binary)


def matches_any(rel: str, patterns) -> bool:
    """True if posix rel path matches a private/safety/public pattern.

    A trailing-slash pattern matches that directory and everything under
    it; glob patterns match the full path, any suffix, or any single
    path component (so "__pycache__/" and "*.pem" bite at any depth).
    """
    parts = rel.split("/")
    for pat in patterns:
        p = pat.rstrip("/")
        if rel == p or rel.startswith(p + "/"):
            return True
        if fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, p):
            return True
        if "/" in p and fnmatch.fnmatch(rel, "*/" + p):
            return True
        if any(fnmatch.fnmatch(part, p) for part in parts):
            return True
    return False


def classify(rel: str, cfg) -> str:
    """private / safety / public / unclassified for a posix rel path."""
    if matches_any(rel, cfg.get("privatePaths", [])):
        return "private"
    if matches_any(rel, cfg.get("safetyFloorPaths", [])):
        return "safety"
    if matches_any(rel, cfg.get("publicPaths", [])):
        return "public"
    return "unclassified"


def tracked_at_head(root: Path) -> list[str]:
    out = git(root, "ls-tree", "-r", "--name-only", "HEAD")
    if out.returncode != 0:
        raise RuntimeError(f"git ls-tree HEAD failed: {out.stderr.strip()}")
    return [ln for ln in out.stdout.splitlines() if ln.strip()]


def distinctive_basenames(tracked, cfg) -> list[str]:
    """Basenames only the private corpus owns (kept basenames excluded)."""
    private_names = {
        Path(f).name for f in tracked if classify(f, cfg) in ("private", "safety")
    }
    kept_names = {Path(f).name for f in tracked if classify(f, cfg) == "public"}
    return sorted(private_names - kept_names)


def scrub_needles(cfg, private_tracked) -> list[str]:
    """Literal path strings (longest first) for scrub and verify greps."""
    needles = set(private_tracked)
    for pat in cfg.get("privatePaths", []):
        needles.add(pat)
    return sorted(needles, key=len, reverse=True)


def is_text_file(path: Path) -> bool:
    if path.suffix.lower() in BINARY_EXTS:
        return False
    try:
        with path.open("rb") as fh:
            return b"\0" not in fh.read(8192)
    except OSError:
        return False


def _cleanup_line(line: str) -> str:
    line = re.sub(r"[ \t]*\(contract\s*\)", "", line)
    line = re.sub(r";\s*contract\s*\)", ")", line)
    line = re.sub(r"[ \t]+\(\s*\)", "", line)
    for _ in range(3):
        new = re.sub(r",\s*,", ",", line)
        new = re.sub(r":\s*,", ": ", new)
        if new == line:
            break
        line = new
    line = re.sub(r"(?<=\S)[ \t]{2,}", " ", line)
    line = re.sub(r"[ \t]+([,.;!?])", r"\1", line)
    return line.rstrip()


def scrub_text(text: str, cfg, private_tracked, basenames) -> str:
    """Remove references to excluded paths/basenames from shipped text.

    Generic, config-driven: markdown links to excluded targets keep
    their link text; excluded path strings are deleted; excluded-only
    basenames degrade to their stem (``spec.md`` -> ``spec``); lines
    touched by a deletion get punctuation cleanup. No claim rewrites.
    """
    original = text
    needles = scrub_needles(cfg, private_tracked)
    base_set = set(basenames)

    def link_repl(m: re.Match) -> str:
        target = m.group(2).strip()
        hit = (
            any(target == n or target.startswith(n.rstrip("/") + "/") for n in needles)
            or Path(target).name in base_set
        )
        return m.group(1) if hit else m.group(0)

    text = re.sub(r"\[([^\]]*)\]\(([^)]+)\)", link_repl, text)
    for needle in needles:
        if "/" in needle:
            text = text.replace(needle, "")
    for pat in cfg.get("privatePaths", []):
        if pat.endswith("/"):
            text = re.sub(re.escape(pat) + r"[\w./-]*", "", text)
    text = re.sub(r"[\w.-]+/todo\.md", "", text)
    for base in sorted(basenames, key=len, reverse=True):
        stem = base.rsplit(".", 1)[0] if "." in base else base
        text = text.replace(base, stem)
    text = re.sub(r"\bspecs/(\d+)", r"spec \1", text)

    cleaned = []
    pairs = zip(original.split("\n"), text.split("\n"))
    for original_line, line in pairs:
        cleaned.append(_cleanup_line(line) if line != original_line else line)
    return "\n".join(cleaned)


def scrub_tree(staging: Path, cfg, private_tracked, basenames) -> list[str]:
    changed = []
    for path in sorted(staging.rglob("*")):
        if not path.is_file() or not is_text_file(path):
            continue
        try:
            with path.open(encoding="utf-8", newline="") as fh:
                original = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        scrubbed = scrub_text(original, cfg, private_tracked, basenames)
        if scrubbed != original:
            with path.open("w", encoding="utf-8", newline="") as fh:
                fh.write(scrubbed)
            changed.append(path.relative_to(staging).as_posix())
    return changed


def remove_excluded(staging: Path, cfg) -> list[str]:
    removed = []
    for path in sorted(staging.rglob("*"), reverse=True):
        if not path.is_file():
            continue
        rel = path.relative_to(staging).as_posix()
        if classify(rel, cfg) in ("private", "safety"):
            path.unlink()
            removed.append(rel)
    for directory in sorted(
        (d for d in staging.rglob("*") if d.is_dir()),
        key=lambda d: len(str(d)),
        reverse=True,
    ):
        try:
            directory.rmdir()
        except OSError:
            pass
    return sorted(removed)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--push",
        action="store_true",
        help="push the verified staging export to the public repo "
        "(approved runs only; default is dry-run)",
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="skip clone + grep + verifyCommand (not for approved runs)",
    )
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    config_path = root / "publish.json"
    if not config_path.is_file():
        print(f"publish.json missing at {config_path}", file=sys.stderr)
        return 2
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    if cfg.get("tagPolicy") != "none":
        print(
            f"unsupported tagPolicy {cfg.get('tagPolicy')!r}: "
            "this engine implements 'none' only",
            file=sys.stderr,
        )
        return 2

    mode = "push" if args.push else "dry-run"
    print(f"mode={mode}")
    print(f"privateRepo={cfg.get('privateRepo')} ({root})")
    print(f"publicRepo={cfg.get('publicRepo')} publicBranch={cfg.get('publicBranch')}")
    origin = git(root, "remote", "get-url", "origin")
    origin_url = origin.stdout.strip() if origin.returncode == 0 else ""
    print(f"private origin (never pushed by this script)={origin_url}")
    print(
        "refuse-the-push guard: no push command ever targets the "
        "private root; --push pushes only the staging repo's squashed "
        "HEAD to publicRepo:publicBranch."
    )

    status = git(root, "status", "--porcelain")
    pending = [ln for ln in status.stdout.splitlines() if ln.strip()]
    print(f"uncommitted changes (left unpublished): {len(pending)}")
    for line in pending:
        print(f"  {line}")

    tracked = tracked_at_head(root)
    private_tracked = [f for f in tracked if classify(f, cfg) in ("private", "safety")]
    basenames = distinctive_basenames(tracked, cfg)
    print(f"tracked at HEAD={len(tracked)} private/safety={len(private_tracked)}")

    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S") + f"-{os.getpid()}"
    work = Path(tempfile.gettempdir()) / "opencode" / f"fitcv-dualpublish-{stamp}"
    staging = work / "staging"
    staging.mkdir(parents=True)
    print(f"staging={staging}")

    archive = git(root, "archive", "HEAD", binary=True)
    if archive.returncode != 0:
        print("git archive HEAD failed", file=sys.stderr)
        return 1
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        try:
            tar.extractall(staging, filter="data")
        except TypeError:
            tar.extractall(staging)

    removed = remove_excluded(staging, cfg)
    print(f"removed from staging ({len(removed)}):")
    for rel in removed:
        print(f"  {rel}")

    scrubbed = scrub_tree(staging, cfg, private_tracked, basenames)
    print(f"scrubbed in staging ({len(scrubbed)}):")
    for rel in scrubbed:
        print(f"  {rel}")

    init = git(staging, "init", "-b", cfg.get("publicBranch", "main"))
    if init.returncode != 0:
        git(staging, "init")
        git(
            staging,
            "symbolic-ref",
            "HEAD",
            f"refs/heads/{cfg.get('publicBranch', 'main')}",
        )
    git(staging, "add", "-A")
    commit = run(
        [
            "git",
            "-C",
            str(staging),
            "-c",
            f"user.name={COMMIT_NAME}",
            "-c",
            f"user.email={COMMIT_EMAIL}",
            "commit",
            "-m",
            cfg.get("squashCommitMessage", "fit-cv: derived public export"),
        ]
    )
    if commit.returncode != 0:
        print(f"staging commit failed: {commit.stderr.strip()}")
        return 1
    count = git(staging, "rev-list", "--count", "HEAD")
    print(f"staging commits={count.stdout.strip()}")

    if not args.no_verify:
        failure = verify(work, staging, cfg, private_tracked, basenames)
        if failure:
            print(f"VERIFY FAILED: {failure}")
            print("abort: nothing pushed")
            return 1

    if args.push:
        push = git(
            staging,
            "push",
            "--force-with-lease",
            cfg["publicRepo"],
            f"HEAD:{cfg['publicBranch']}",
        )
        print(push.stdout.strip())
        print(push.stderr.strip())
        if push.returncode != 0:
            return 1
        print("push complete")
    else:
        print("dry-run: no push performed (pass --push in an approved run)")
    print(f"workdir kept for inspection: {work}")
    return 0


def verify(work, staging, cfg, private_tracked, basenames) -> str:
    """Fresh-clone checks; returns '' on PASS, else a failure reason."""
    clone = work / "clone"
    cloned = run(["git", "clone", str(staging), str(clone)])
    if cloned.returncode != 0:
        return f"clone failed: {cloned.stderr.strip()}"
    count = git(clone, "rev-list", "--all", "--count")
    if count.stdout.strip() != "1":
        return f"clone log --all count={count.stdout.strip()} != 1"
    print("verify: clone history == exactly 1 commit")

    listed = git(clone, "ls-files")
    files = [ln for ln in listed.stdout.splitlines() if ln.strip()]
    bad = [f for f in files if classify(f, cfg) != "public"]
    print(f"verify: clone files={len(files)} misclassified={len(bad)}")
    for rel in files:
        print(f"  staged: {rel}")
    if bad:
        return f"misclassified files in clone: {bad}"

    needles = scrub_needles(cfg, private_tracked) + basenames
    hits = []
    for path in sorted(clone.rglob("*")):
        if not path.is_file() or not is_text_file(path):
            continue
        # the clone's own .git and any uv-created venv are not shipped text
        rel = path.relative_to(clone).as_posix()
        if rel.startswith((".git/", ".venv/")):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for needle in needles:
            if needle in text:
                hits.append(f"{rel}: {needle}")
    print(f"verify: excluded-string grep hits={len(hits)}")
    for hit in hits:
        print(f"  hit: {hit}")
    if hits:
        return f"excluded strings remain in clone: {hits[:5]}"

    basetemp = work / "pytest-basetemp"
    basetemp.mkdir(parents=True, exist_ok=True)
    argv = shlex.split(cfg["verifyCommand"]) + [f"--basetemp={basetemp}"]
    print(f"verify: running in clone: {' '.join(argv)} (PYTHONUTF8=1)")
    result = run(argv, cwd=clone, env_extra={"PYTHONUTF8": "1"})
    for stream in (result.stdout, result.stderr):
        for line in stream.strip().splitlines()[-3:]:
            print(f"  {line}")
    if result.returncode != 0:
        return f"verifyCommand exit={result.returncode}"
    print("verify: PASS")
    return ""


if __name__ == "__main__":
    sys.exit(main())
