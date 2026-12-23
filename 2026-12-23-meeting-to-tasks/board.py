"""Compile one transcript snapshot and optional confirmations into a local board."""
import argparse
import json
import re
from datetime import date, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
ACTION = re.compile(r"^(I will|I'll|We need to|Someone should|[A-Za-z]+ will) (.+)$", re.I)


def deadline(raw, start):
    raw = raw.lower()
    if raw in ("today", "tomorrow"):
        return start + timedelta(days=int(raw == "tomorrow"))
    if raw in DAYS:
        return start + timedelta(days=(DAYS.index(raw) - start.weekday()) % 7 or 7)
    try:
        parsed = date.fromisoformat(raw)
        if parsed.isoformat() == raw and parsed >= start:
            return parsed
    except ValueError:
        pass
    return None


def extract(speaker, quote, team, start):
    match = ACTION.fullmatch(quote.strip().rstrip(".").replace("’", "'"))
    if not match or re.search(r"\?|\b(not|never|maybe|if|unless)\b", quote, re.I):
        return None
    actor, body = match.groups()
    owner = speaker if actor.lower() in ("i will", "i'll") else actor.split()[0]
    title, *when = re.split(r"\s+by\s+", body, maxsplit=1, flags=re.I)
    due = deadline(when[0], start) if when else None
    return dict(title=title, owner=owner if owner in team else None,
                due=due.isoformat() if due else None)


def compile_board(data, answers):
    start = date.fromisoformat(data["date"])
    team = data["team"]
    cards, seen, skipped = {}, {}, []
    for turn, speaker, quote in data["turns"]:
        key = f"{data['meeting']}/{turn}"
        if key in seen:
            if seen[key] != (speaker, quote):
                raise ValueError(f"Conflicting transcript at {key}")
            continue
        seen[key] = speaker, quote
        card = extract(speaker, quote, team, start)
        if not card:
            skipped.append(key)
            continue
        answer = answers.get(key, {})
        if key in answers:
            if answer.get("quote") != quote or set(answer) - {"quote", "owner", "due"}:
                raise ValueError(f"Stale or invalid confirmation at {key}")
            for field in ("owner", "due"):
                if field not in answer:
                    continue
                value = answer[field]
                if card[field] is not None or not isinstance(value, str):
                    raise ValueError(f"Cannot overwrite {field} at {key}")
                if field == "owner" and value not in team:
                    raise ValueError(f"Unknown owner at {key}")
                if field == "due" and (not re.fullmatch(r"\d{4}-\d\d-\d\d", value)
                                       or not deadline(value, start)):
                    raise ValueError(f"Invalid due date at {key}")
                card[field] = value
        questions = []
        if not card["owner"]:
            questions.append("Who owns this task?")
        if not card["due"]:
            questions.append("What is the due date (YYYY-MM-DD)?")
        cards[key] = dict(**card, speaker=speaker, quote=quote, questions=questions,
                          confirmed=sorted(set(answer) - {"quote"}),
                          status="Clarify" if questions else "Draft")
    if set(answers) - set(cards):
        raise ValueError("Confirmation refers to an unknown task")
    return dict(meeting=data["meeting"], date=data["date"], cards=cards, skipped=skipped)


def render(board):
    html = """<!doctype html><meta charset="utf-8"><title>Meeting follow-up</title>
<style>body{background:#edf2f6;color:#17344b;font:16px/1.5 system-ui;margin:4%}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:2rem}
article{background:white;padding:1rem;margin-bottom:1rem;border-radius:12px}
h3{margin:0}blockquote{margin:1rem 0;color:#506475}b{color:#006958}em{color:#994313}</style>"""
    html += f"<h1>{escape(board['meeting'])} · {escape(board['date'])}</h1><main>"
    for status in ("Clarify", "Draft"):
        html += f"<section><h2>{status}</h2>"
        for key, c in board["cards"].items():
            if c["status"] != status:
                continue
            html += (f"<article><small>{escape(key)}</small><h3>{escape(c['title'])}</h3>"
                     f"<b>{escape(c['owner'] or 'Unassigned')} · {c['due'] or 'Date open'}</b>"
                     f"<blockquote>{escape(c['speaker'])} — {escape(c['quote'])}</blockquote>"
                     f"<em>{' '.join(c['questions'])}</em></article>")
        html += "</section>"
    return html + "</main>\n"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "meeting.json")
    parser.add_argument("--answers", type=Path)
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    try:
        board = compile_board(read(args.input), read(args.answers) if args.answers else {})
        outputs = {"board.html": render(board), "board.json": json.dumps(board, indent=2) + "\n"}
        args.out.mkdir(parents=True, exist_ok=True)
        for name, body in outputs.items():
            target = args.out / name
            temp = target.with_suffix(target.suffix + ".tmp")
            temp.write_text(body, encoding="utf8")
            temp.replace(target)
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        parser.error(str(exc))
    pending = 0
    for key, card in board["cards"].items():
        if card["questions"]:
            pending += 1
            print(key, card["title"], "-", *card["questions"])
    print(len(board["cards"]), "cards |", pending, "need clarification |",
          len(board["skipped"]), "skipped")
