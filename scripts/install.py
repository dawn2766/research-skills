#!/usr/bin/env python3
"""Install the research skills into an agent's skill directory.

The skills are plain directories containing a SKILL.md. Installing means copying
those directories into a root the agent already scans, so no build step, no
package manifest, and no runtime dependency are involved.

Default target is the shared agent root `~/.agents/skills`, which DeepSeek
Harness, Claude Code and most compatible runners scan. Pass --dest to install
elsewhere, or --link to symlink instead of copy during development.

    python scripts/install.py                      # copy into ~/.agents/skills
    python scripts/install.py --link               # symlink (edits are live)
    python scripts/install.py --dest ./.dsh/skills # project-local install
    python scripts/install.py --list               # show what would install
    python scripts/install.py --uninstall          # remove installed skills

Exit codes: 0 success, 1 a skill could not be installed, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / "skills"
MANIFEST = REPO / "manifest.json"

# Files that belong to this repository, not to a skill bundle.
IGNORE = shutil.ignore_patterns(
    "__pycache__", "*.pyc", "*.pyo", ".DS_Store", "Thumbs.db", "*.tmp")


def load_manifest() -> dict:
    if not MANIFEST.exists():
        sys.stderr.write(f"error: {MANIFEST} not found\n")
        raise SystemExit(2)
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def default_dest() -> Path:
    env = os.environ.get("AGENTS_HOME") or os.environ.get("DSH_AGENTS_HOME")
    base = Path(env) if env else Path.home() / ".agents"
    return base / "skills"


def discover() -> list[Path]:
    if not SKILLS_DIR.is_dir():
        sys.stderr.write(f"error: {SKILLS_DIR} not found\n")
        raise SystemExit(2)
    found = sorted(p for p in SKILLS_DIR.iterdir()
                   if p.is_dir() and (p / "SKILL.md").exists())
    if not found:
        sys.stderr.write(f"error: no skill directories under {SKILLS_DIR}\n")
        raise SystemExit(2)
    return found


def _unquote(val: str) -> str:
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        return val[1:-1]
    return val


def check_frontmatter(skill: Path, desc_cap: int = 500) -> str | None:
    """Return an error string when the skill will not load cleanly.

    Every mainstream harness requires `name` and `description`, and the
    directory name must match `name`. Harnesses that render a session catalog
    also cap each description: past the cap the trigger words at the end are
    cut off silently, which is how a skill stops being selected. The cap
    differs per harness, so it is a parameter (default 500, the DSH default).
    """
    raw = (skill / "SKILL.md").read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return "file starts with a UTF-8 BOM; strip it (frontmatter must begin at byte 0)"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return f"not valid UTF-8: {exc}"
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return "missing YAML frontmatter"
    try:
        end = lines.index("---", 1)
    except ValueError:
        return "unterminated frontmatter"
    lines = lines[1:end]
    fields: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, rest = line.partition(":")
            k = key.strip()
            v = rest.strip()
            if k in fields:
                return f"duplicate frontmatter key: {k}"
            if v in (">", "|", ">-", "|-", ">+", "|+"):
                buf: list[str] = []
                i += 1
                while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                    buf.append(lines[i].strip())
                    i += 1
                sep = "\n" if v.startswith("|") else " "
                fields[k] = sep.join(s for s in buf if s)
                continue
            if v.startswith(("'", '"')) and (len(v) < 2 or v[-1] != v[0]):
                return f"unterminated frontmatter string: {k}"
            fields[k] = _unquote(v).strip()
        i += 1
    if not fields.get("name"):
        return "frontmatter has no name"
    if fields["name"] != skill.name:
        return f'name "{fields["name"]}" does not match directory "{skill.name}"'
    if len(skill.name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", skill.name):
        return "use a lowercase hyphenated skill name of at most 64 characters"
    if not fields.get("description"):
        return "frontmatter has no description"
    if desc_cap > 0 and len(fields["description"]) > desc_cap:
        return (f'description is {len(fields["description"])} chars; a catalog '
                f'capped at {desc_cap} truncates it and loses trigger words '
                f'(raise --desc-cap if your harness allows more)')
    return None


def check_manifest(manifest: dict, skills: list[Path]) -> list[str]:
    records = manifest.get("skills", [])
    in_manifest = {s["name"] for s in records}
    on_disk = {p.name for p in skills}
    errs: list[str] = []
    if len(in_manifest) != len(records):
        errs.append("duplicate skill in manifest.json")
    if "entrySkill" in manifest:
        entries = [s for s in records if s.get("entry")]
        if len(entries) != 1 or entries[0]["name"] != manifest["entrySkill"]:
            errs.append("entrySkill must match the single entry in manifest.json")
        else:
            stages = set(entries[0]["stages"])
            for rec in records:
                if set(rec.get("stages", [])) - stages:
                    errs.append(f"{rec['name']}: unrecognized stage in manifest.json")
    for rec in records:
        if set(rec.get("requires", [])) - in_manifest:
            errs.append(f"{rec['name']}: unknown dependency in manifest.json")
    missing_in_manifest = sorted(on_disk - in_manifest)
    missing_on_disk = sorted(in_manifest - on_disk)
    if missing_in_manifest:
        errs.append(f"manifest.json missing skill(s): {', '.join(missing_in_manifest)}")
    if missing_on_disk:
        errs.append(f"manifest.json lists missing skill dir(s): {', '.join(missing_on_disk)}")
    return errs


def check_target(dest: Path, name: str) -> Path:
    """Only replace a matching installation. Never recurse into a link or source."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise OSError(f"invalid skill name: {name!r}")
    root = dest.resolve()
    source = SKILLS_DIR.resolve()
    target = root / name
    if root.is_relative_to(source) or source.is_relative_to(target):
        raise OSError(f"destination overlaps the source tree: {target}")
    if target.is_symlink():
        if target.exists() and not (target / "SKILL.md").is_file():
            raise OSError(f"unrecognized link: {target}")
    elif target.resolve() != target:
        raise OSError(f"destination redirects elsewhere: {target}")
    if target.exists() and (not (target / "SKILL.md").is_file()
                            or check_frontmatter(target, 0)):
        raise OSError(f"not a matching skill installation: {target}")
    return target


def install_skill(skill: Path, dest: Path, link: bool, force: bool) -> str:
    target = check_target(dest, skill.name)
    exists = target.exists() or target.is_symlink()
    if exists and not force:
        return f"skipped (exists): {skill.name}"
    # Prepare the complete package before moving any current installation.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "new"
        if link:
            os.symlink(skill.resolve(), staged, target_is_directory=True)
        else:
            shutil.copytree(skill, staged, ignore=IGNORE)
        if exists:
            previous = target.parent / (Path(tmp).name + ".previous")
            target.rename(previous)
        try:
            staged.rename(target)
        except OSError:
            if exists:
                previous.rename(target)
            raise
        if exists:
            if previous.is_symlink():
                previous.unlink()
            else:
                shutil.rmtree(previous)
    return f"{'linked' if link else 'copied'}: {skill.name}"


def uninstall(dest: Path, names: list[str]) -> int:
    removed = 0
    targets = [check_target(dest, name) for name in names]
    for target in targets:
        name = target.name
        if not (target.exists() or target.is_symlink()):
            print(f"not installed: {name}")
            continue
        if target.is_symlink() or target.is_file():
            target.unlink()
        else:
            shutil.rmtree(target)
        print(f"removed: {name}")
        removed += 1
    return 0 if removed or dest.is_dir() else 1


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Install the research skills into an agent skill root.")
    parser.add_argument("--dest", help="skill root to install into "
                                       "(default: ~/.agents/skills)")
    parser.add_argument("--link", action="store_true",
                        help="symlink instead of copy (development)")
    parser.add_argument("--force", action="store_true",
                        help="replace an existing installation")
    parser.add_argument("--list", action="store_true", dest="list_only",
                        help="print the skills and their metadata, install nothing")
    parser.add_argument("--uninstall", action="store_true",
                        help="remove the manifest's skills from the destination")
    parser.add_argument("--check", action="store_true",
                        help="validate frontmatter only; write nothing")
    parser.add_argument("--desc-cap", type=int, default=500, dest="desc_cap",
                        help="max description length your harness shows before "
                             "truncating (default 500); 0 disables the check")
    args = parser.parse_args(argv)

    manifest = load_manifest()
    skills = discover()
    dest = (Path(args.dest).expanduser() if args.dest else default_dest()).resolve()

    problems = check_manifest(manifest, skills)
    for skill in skills:
        err = check_frontmatter(skill, args.desc_cap)
        if err:
            problems.append(f"{skill.name}: {err}")

    if args.list_only:
        by_name = {s["name"]: s for s in manifest["skills"]}
        for skill in skills:
            meta = by_name.get(skill.name, {})
            stages = ", ".join(meta.get("stages", [])) or "-"
            print(f"{skill.name:<26} stages: {stages:<38} {meta.get('summary','')}")
        print(f"\n{len(skills)} skills, target {dest}")
        return 0

    if args.check:
        if problems:
            for p in problems:
                print(f"FAIL {p}")
            return 1
        print(f"ok: {len(skills)} skills loadable, descriptions within the catalog cap")
        return 0

    if problems:
        for p in problems:
            sys.stderr.write(f"error: {p}\n")
        sys.stderr.write("refusing to install skills that will not load\n")
        return 1

    try:
        if args.uninstall:
            return uninstall(dest, [s.name for s in skills])
        for skill in skills:
            check_target(dest, skill.name)
    except OSError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1

    dest.mkdir(parents=True, exist_ok=True)
    ok_count, failed = 0, 0
    for skill in skills:
        try:
            line = install_skill(skill, dest, args.link, args.force)
            ok_count += 1
        except OSError as exc:
            failed += 1
            if args.link and getattr(exc, "winerror", None) == 1314:
                sys.stderr.write(
                    "error: symlinks on Windows require privileges "
                    "(enable Developer Mode, run elevated, or omit --link to copy)\n"
                )
                break
            line = f"FAILED: {skill.name}: {exc}"
        print(line)

    print(f"\n{ok_count}/{len(skills)} skills at {dest}")
    if failed:
        return 1
    if dest == default_dest().resolve():
        print("restart the agent session (or wait for the skill watcher) to load them")
    else:
        print(f"make sure the agent scans this root: {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
