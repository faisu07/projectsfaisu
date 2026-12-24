"""Compile local release evidence into a reviewable draft."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KINDS = ("Added", "Changed", "Fixed")


def index(rows, prefix):
    result = {}
    for row in rows:
        key = row["id"]
        if not re.fullmatch(prefix + r"[0-9]+", key):
            raise ValueError(f"Invalid ID {key}")
        if key in result and result[key] != row:
            raise ValueError(f"Conflicting records for {key}")
        result[key] = row
    return result


def replay(commits, prs):
    """A live revert cancels its target. A canceled revert does nothing."""
    seen = set()
    for key, row in commits.items():
        if "reverts" in row:
            if row["reverts"] not in seen or "pr" in row:
                raise ValueError(f"Invalid revert at {key}")
        elif row["pr"] not in prs:
            raise ValueError(f"Unknown PR at {key}")
        seen.add(key)
    disabled = {}
    for key, row in reversed(commits.items()):
        if key not in disabled and "reverts" in row:
            disabled.setdefault(row["reverts"], []).append(key)
    return disabled


def compile_notes(data):
    issues = index(data["issues"], "I")
    prs = index(data["prs"], "P")
    commits = index(data["commits"], "C")
    disabled = replay(commits, prs)
    changes, audit = {}, []
    for pid, pr in prs.items():
        iid, note = pr["issue"], pr["note"]
        issue = issues.get(iid)
        linked = [k for k, c in commits.items() if c.get("pr") == pid]
        live = [k for k in linked if k not in disabled]
        proof = [k for k in live if commits[k].get("verified") == note]
        if pr["merged"] is not True:
            reason = "unmerged"
        elif not issue:
            reason = "missing_issue"
        elif issue["public"] is not True:
            reason = "internal"
        elif issue["kind"] not in KINDS:
            reason = "unknown_category"
        elif not linked:
            reason = "missing_commit"
        elif not live:
            reason = "reverted"
        elif not proof or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,.%'-]*", note):
            reason = "unsupported_or_unsafe"
        else:
            key = (iid, note)
            reason = "duplicate" if key in changes else "draft"
            entry = changes.setdefault(key, dict(kind=issue["kind"], text=note, sources=[iid]))
            entry["sources"].extend([pid, *proof])
        audit.append(dict(pr=pid, issue=iid, linked=linked, proof=proof, decision=reason))
    return dict(changes=list(changes.values()), decisions=audit, disabled=disabled,
                records={**issues, **prs, **commits})


def render(result):
    draft = ["# Release notes for human review", ""]
    for kind in KINDS:
        group = [row for row in result["changes"] if row["kind"] == kind]
        if group:
            draft.extend([f"## {kind}", ""])
            for row in group:
                links = " ".join(f"[{s}](evidence.md#{s.lower()})" for s in row["sources"])
                draft.append(f"- {row['text']} {links}")
            draft.append("")
    evidence = ["# Synthetic release evidence", ""]
    for key, row in result["records"].items():
        evidence.extend([f"## {key}", "", "    " + json.dumps(row), ""])
    audit = {k: v for k, v in result.items() if k != "records"}
    return {"draft.md": "\n".join(draft), "evidence.md": "\n".join(evidence),
            "audit.json": json.dumps(audit, indent=2) + "\n"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "snapshot.json")
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    try:
        result = compile_notes(json.loads(args.input.read_text(encoding="utf8")))
        outputs = render(result)
        args.out.mkdir(parents=True, exist_ok=True)
        for name, body in outputs.items():
            (args.out / name).write_text(body, encoding="utf8")
    except (OSError, TypeError, ValueError, KeyError, AttributeError) as error:
        parser.error(str(error))
    for row in result["decisions"]:
        print(row["pr"], row["decision"])
    print(len(result["changes"]), "draft entries | review", args.out / "draft.md")
