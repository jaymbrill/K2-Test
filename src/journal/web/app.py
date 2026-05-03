from __future__ import annotations

import os
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import mistune
from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from journal.config import initialize_journal_dir, load_config
from journal.models import Entry
from journal.prompts import list_prompt_sets, load_prompt_set
from journal.storage import (
    all_tags,
    compute_streak,
    existing_entries_for_date,
    iter_entries,
    load_entry_for_date,
    save_entry,
    search_entries,
)
from journal.utils.dates import friendly_date

TEMPLATES_DIR = Path(__file__).parent / "templates"

app = FastAPI(title="Daily Journal", docs_url=None, redoc_url=None)
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

_md = mistune.create_markdown(escape=False, plugins=["strikethrough"])


def render_md(text: str) -> str:
    return _md(text) if text else ""


templates.env.filters["markdown"] = render_md
templates.env.filters["friendly_date"] = lambda d: friendly_date(d) if d else ""


@app.on_event("startup")
def on_startup() -> None:
    initialize_journal_dir()


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    tag: str = Query(default=""),
    text: str = Query(default=""),
    from_date: str = Query(default="", alias="from"),
    to_date: str = Query(default="", alias="to"),
) -> HTMLResponse:
    from journal.utils.dates import parse_date

    from_d = parse_date(from_date) if from_date else None
    to_d = parse_date(to_date) if to_date else None

    entries = search_entries(
        tag=tag or None,
        text=text or None,
        from_date=from_d,
        to_date=to_d,
    )
    entries = sorted(entries, key=lambda e: e.date, reverse=True)

    tag_counts = all_tags()
    popular_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:20]

    return templates.TemplateResponse("index.html", {
        "request": request,
        "entries": entries,
        "popular_tags": popular_tags,
        "filter_tag": tag,
        "filter_text": text,
        "filter_from": from_date,
        "filter_to": to_date,
        "total": len(entries),
    })


@app.get("/entry/{date_str}", response_class=HTMLResponse)
def view_entry(request: Request, date_str: str) -> HTMLResponse:
    try:
        entry_date = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=404, detail="Invalid date format")

    entry = load_entry_for_date(entry_date)
    if entry is None:
        raise HTTPException(status_code=404, detail=f"No entry found for {date_str}")

    all_entries = sorted(iter_entries(), key=lambda e: e.date)
    dates = [e.date for e in all_entries]
    idx = dates.index(entry_date) if entry_date in dates else -1
    prev_date = dates[idx - 1].isoformat() if idx > 0 else None
    next_date = dates[idx + 1].isoformat() if idx >= 0 and idx < len(dates) - 1 else None

    return templates.TemplateResponse("entry.html", {
        "request": request,
        "entry": entry,
        "prev_date": prev_date,
        "next_date": next_date,
    })


@app.get("/new", response_class=HTMLResponse)
def new_entry_form(request: Request) -> HTMLResponse:
    config = load_config()
    prompt_sets = list_prompt_sets()
    default_set = config.get("default_prompt_set", "morning")

    today = date.today()
    existing = existing_entries_for_date(today)

    try:
        default_ps = load_prompt_set(default_set)
    except FileNotFoundError:
        default_ps = None

    return templates.TemplateResponse("new.html", {
        "request": request,
        "prompt_sets": prompt_sets,
        "default_set": default_set,
        "default_questions": default_ps.questions if default_ps else [],
        "today": today.isoformat(),
        "has_today": len(existing) > 0,
    })


@app.get("/prompts/{name}/questions")
def get_prompt_questions(name: str) -> dict:
    try:
        ps = load_prompt_set(name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Prompt set '{name}' not found")
    return {
        "name": ps.name,
        "description": ps.description,
        "questions": [
            {
                "id": q.id,
                "text": q.text,
                "type": q.type,
                "multiline": q.multiline,
                "min": q.min,
                "max": q.max,
            }
            for q in ps.questions
        ],
    }


@app.post("/new")
async def create_entry(request: Request) -> RedirectResponse:
    form = await request.form()
    prompt_set_name = str(form.get("prompt_set", "morning"))
    tags_raw = str(form.get("tags", ""))
    mood_raw = str(form.get("mood", ""))

    try:
        ps = load_prompt_set(prompt_set_name)
    except FileNotFoundError:
        raise HTTPException(status_code=400, detail=f"Unknown prompt set: {prompt_set_name}")

    tags = sorted({t.strip().lower() for t in tags_raw.split(",") if t.strip()})

    mood: int | None = None
    if mood_raw.strip().isdigit():
        mood = int(mood_raw.strip())

    body_parts = []
    for q in ps.questions:
        if q.type == "tags":
            val = str(form.get(q.id, ""))
            extra = sorted({t.strip().lower() for t in val.split(",") if t.strip()})
            tags = sorted(set(tags) | set(extra))
            continue
        if q.type == "int" and q.id == "mood":
            val = str(form.get(q.id, "")).strip()
            if val.isdigit():
                mood = int(val)
            continue
        val = str(form.get(q.id, "")).strip()
        if val:
            body_parts.append(f"## {q.text}\n\n{val}")

    body = "\n\n".join(body_parts)
    today = date.today()
    existing = existing_entries_for_date(today)

    entry = Entry(
        date=today,
        created_at=datetime.now(tz=timezone.utc),
        prompt_set=prompt_set_name,
        tags=tags,
        mood=mood,
        body=body,
    )

    if existing:
        from journal.storage import entry_path_for_date
        path = entry_path_for_date(today, timestamped=True)
        entry.path = str(path)

    saved = save_entry(entry)
    return RedirectResponse(url=f"/entry/{today.isoformat()}", status_code=303)


@app.get("/stats", response_class=HTMLResponse)
def stats_page(request: Request) -> HTMLResponse:
    entries = sorted(iter_entries(), key=lambda e: e.date)
    if not entries:
        return templates.TemplateResponse("stats.html", {
            "request": request,
            "empty": True,
        })

    current_streak, longest_streak = compute_streak()
    moods = [e.mood for e in entries if e.mood is not None]
    avg_mood = round(sum(moods) / len(moods), 1) if moods else None

    recent = entries[-60:]
    mood_data = [{"date": e.date.isoformat(), "mood": e.mood} for e in recent]

    tag_counts = all_tags()
    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:15]

    monthly: dict[str, int] = {}
    for e in entries:
        key = e.date.strftime("%Y-%m")
        monthly[key] = monthly.get(key, 0) + 1

    return templates.TemplateResponse("stats.html", {
        "request": request,
        "empty": False,
        "total": len(entries),
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "avg_mood": avg_mood,
        "mood_data": mood_data,
        "top_tags": top_tags,
        "monthly": list(monthly.items())[-12:],
        "first_date": entries[0].date,
        "last_date": entries[-1].date,
    })
