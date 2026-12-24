#!/usr/bin/env python3
"""Report each Claude Code session (oldest first, numbered) and plan: what it
is linked to and whether it is still needed; then delete chosen sessions.

Usage: claude-sessions [-p PROJECT_SUBSTRING] [-o]   (-o: only orphans, -h: help)
Delete prompt (tty only): numbers/ranges, e.g. 1-5 10-19 25; Enter = none.
Deletes: projects/<proj>/<id>.jsonl + <id>/, file-history/<id>, session-env/<id>.

Per session: title, project, first prompt, dates, size, prompt count, plan
(+ approved?), uncommitted edited files, continuation links, jobs, side folders.
"""
import argparse, collections, contextlib, datetime as dt, functools, glob, json, os, re, shutil, subprocess, sys, time

CLAUDE_DIR = os.environ.get("CLAUDE_CONFIG_DIR", os.path.expanduser("~/.claude"))
HOME = os.path.expanduser("~")
SIDE_FOLDERS = ("file-history", "session-env")  # per-session folders outside projects/
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
IGNORED_EDITS = re.compile(r"/\.claude/projects/[^/]+/memory/|^/tmp/")  # memory and scratch files
# Slash commands that are housekeeping, not a real prompt.
NOISE_COMMANDS = {"/clear", "/model", "/compact", "/resume", "/config", "/exit", "/rewind", "/effort", "/fast", "/cost", "/status", "/help", "/login", "/logout", "/theme"}
FINISHED_JOB_STATES = ("done", "failed", "stopped")
TRIVIAL_SIZE = 300 * 1024  # a session with ≤1 prompt below this size is trivial
RECENT_DAYS = 3
INDENT = " " * 8

TTY = sys.stdout.isatty()
BOLD, RESET = ("\033[1m", "\033[0m") if TTY else ("", "")
VERDICT_COLOR = {"KEEP": "\033[32m", "CHECK": "\033[33m", "SAFE": "\033[2m"} if TTY else collections.defaultdict(str)


# ---- small helpers ----------------------------------------------------------------------
def disk_usage(path):
    """Bytes used by a file or a whole folder tree (0 if missing)."""
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for folder, _, files in os.walk(path):
        for name in files:
            with contextlib.suppress(OSError):
                total += os.path.getsize(os.path.join(folder, name))
    return total


def human_size(n):
    for unit in "BKMG":
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}T"


def parse_timestamp(text):
    """ISO-8601 time ('Z' suffix allowed) as epoch seconds, or None."""
    try:
        return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def format_time(epoch):
    return dt.datetime.fromtimestamp(epoch).strftime("%b %d %H:%M") if epoch else "?"


def short_path(path):
    """path with a leading home folder shown as ~."""
    if path and (path == HOME or path.startswith(HOME + "/")):
        return "~" + path[len(HOME):]
    return path


def few_paths(paths, limit=4):
    return ", ".join(short_path(path) for path in sorted(paths)[:limit])


def read_json(path):
    """JSON object from a file, or None if unreadable or not an object."""
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def jsonl_records(path):
    """Each JSON object line of a .jsonl file; other lines are skipped."""
    with open(path, errors="replace") as fh:
        for line in fh:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def message_content(record):
    message = record.get("message")
    return message.get("content") if isinstance(message, dict) else None


def content_blocks(record):
    """The dict blocks of a record's message (text, tool_use, tool_result)."""
    content = message_content(record)
    if isinstance(content, list):
        yield from (block for block in content if isinstance(block, dict))


def prompt_text(record):
    """The prompt the user typed in this record, or None (tool results, meta, noise commands)."""
    if record.get("type") != "user" or record.get("isMeta") or record.get("isSidechain"):
        return None
    content = message_content(record)
    if isinstance(content, list):
        blocks = list(content_blocks(record))
        if any(block.get("type") == "tool_result" for block in blocks):
            return None
        content = " ".join(block.get("text") or "" for block in blocks if block.get("type") == "text")
    if not isinstance(content, str) or not content:
        return None
    command = re.search(r"<command-name>(/[^<]+)</command-name>.*?<command-args>([^<]*)", content, re.S)
    if command:
        name, command_args = command.groups()
        return None if name in NOISE_COMMANDS else f"{name} {command_args}".strip()
    return None if content.startswith("<") else content


# ---- Claude Code state ------------------------------------------------------------------
def running_session_ids():
    """Ids of sessions whose sessions/<pid>.json process is still alive."""
    ids = set()
    for path in glob.glob(f"{CLAUDE_DIR}/sessions/*.json"):
        info = read_json(path) or {}
        try:
            os.kill(info["pid"], 0)  # signal 0 only checks that the process exists
            ids.add(info["sessionId"])
        except (KeyError, TypeError, OverflowError, OSError):
            pass
    return ids


def load_jobs():
    """Background job state per job id (a prefix of its session id)."""
    jobs = {}
    for path in glob.glob(f"{CLAUDE_DIR}/jobs/*/state.json"):
        state = read_json(path)
        if state is not None:
            jobs[os.path.basename(os.path.dirname(path))] = state
    return jobs


def job_of(sid, jobs):
    return next((state for job_id, state in jobs.items() if sid.startswith(job_id)), None)


# ---- transcripts ------------------------------------------------------------------------
def note_edit(session, block):
    """Record the file an Edit/Write tool call changed; plan files are kept apart."""
    if block.get("type") != "tool_use" or block.get("name") not in EDIT_TOOLS:
        return
    tool_input = block.get("input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not path:
        return
    if "/.claude/plans/" in path:
        session["plans_written"].add(os.path.basename(path)[:-len(".md")])
    elif not IGNORED_EDITS.search(path):
        session["edits"].add(path)


def scan_session(path, jobs):
    """Read one transcript and its subagent logs into a session dict."""
    sid = os.path.basename(path)[:-len(".jsonl")]
    folder = path[:-len(".jsonl")]  # subagent logs and large tool outputs
    subagent_logs = glob.glob(f"{folder}/subagents/*.jsonl")
    session = dict(sid=sid, path=path, folder=folder, project_dir=os.path.basename(os.path.dirname(path)), subagents=len(subagent_logs), job=job_of(sid, jobs))
    session.update(prompts=[], slugs=set(), edits=set(), plans_written=set())
    session.update(started=None, updated=None, continued_in=None, plan_approved=False, plan_rejected=False)
    titles, cwds = {}, collections.Counter()
    exit_plan_calls = set()  # ExitPlanMode tool_use ids; their result tells approved or not

    for record in jsonl_records(path):
        kind = record.get("type")
        if kind in ("custom-title", "ai-title", "agent-name"):
            titles[kind] = record.get("customTitle") or record.get("aiTitle") or record.get("agentName")
        elif kind == "continued-in":
            session["continued_in"] = record.get("continuedInSessionId")
        prompt = prompt_text(record)
        if prompt:
            session["prompts"].append(prompt)
        if record.get("cwd"):
            cwds[record["cwd"]] += 1
        if record.get("slug"):
            session["slugs"].add(record["slug"])
        stamp = parse_timestamp(record.get("timestamp", ""))
        if stamp:
            session["started"] = min(session["started"] or stamp, stamp)
            session["updated"] = max(session["updated"] or stamp, stamp)
        for block in content_blocks(record):
            note_edit(session, block)
            if block.get("type") == "tool_use" and block.get("name") == "ExitPlanMode":
                exit_plan_calls.add(block.get("id"))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in exit_plan_calls:
                approved = "approved your plan" in json.dumps(block.get("content"))
                session["plan_approved" if approved else "plan_rejected"] = True
    for log in subagent_logs:
        for record in jsonl_records(log):
            for block in content_blocks(record):
                note_edit(session, block)

    if not session["updated"]:  # no timestamps at all: use the file's mtime
        session["updated"] = os.path.getmtime(path)
        session["started"] = session["started"] or session["updated"]
    session["size"] = disk_usage(path) + disk_usage(folder)
    session["cwd"] = cwds.most_common(1)[0][0] if cwds else None
    session["title"] = titles.get("custom-title") or titles.get("ai-title") or titles.get("agent-name") or ""
    session["first_prompt"] = (session["prompts"][0] if session["prompts"] else "(no prompt)").replace("\n", " ")[:70]
    session["name"] = session["title"] or session["first_prompt"]
    return session


# ---- git --------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def git_status(directory):
    """(repo top, dirty absolute paths) for the repo holding directory, or (None, set())."""
    while directory and not os.path.isdir(directory):
        directory = os.path.dirname(directory)
    if not directory:
        return None, set()
    try:
        top = subprocess.run(["git", "-C", directory, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10).stdout.strip()
        if not top:
            return None, set()
        status = subprocess.run(["git", "-C", top, "status", "--porcelain", "-z", "-uall"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, set()
    return top, {os.path.join(top, entry[3:]) for entry in status.split("\0") if len(entry) > 3}


def classify_edits(sessions):
    """Sort each session's edits into uncommitted / outside git / since deleted.
    A dirty file is blamed only on the session that edited it last."""
    last_editor = {}
    for session in sorted(sessions.values(), key=lambda s: s["updated"]):
        for path in session["edits"]:
            last_editor[path] = session["sid"]
    for session in sessions.values():
        session.update(uncommitted=set(), outside_git=set(), gone=set())
        for path in session["edits"]:
            if not os.path.exists(path):
                session["gone"].add(path)
                continue
            top, dirty = git_status(os.path.dirname(path))
            if top is None:
                session["outside_git"].add(path)
            elif path in dirty and last_editor[path] == session["sid"]:
                session["uncommitted"].add(path)


# ---- plans, side folders, verdicts ------------------------------------------------------
def load_plans(sessions):
    """plans/<slug>.md files with their first line and owning session id (or None)."""
    owner = {}
    for session in sessions.values():
        for slug in session["slugs"] | session["plans_written"]:
            owner.setdefault(slug, session["sid"])
    plans = {}
    for path in sorted(glob.glob(f"{CLAUDE_DIR}/plans/*.md")):
        slug = os.path.basename(path)[:-len(".md")]
        with open(path, errors="replace") as fh:
            heading = next((line.strip("# \n") for line in fh if line.strip()), "")
        plans[slug] = dict(path=path, heading=heading, size=os.path.getsize(path), mtime=os.path.getmtime(path), owner=owner.get(slug))
    return plans


def side_folder_sizes():
    """{session id: {side folder name: bytes}} for file-history/ and session-env/."""
    sizes = collections.defaultdict(dict)
    for name in SIDE_FOLDERS:
        for folder in glob.glob(f"{CLAUDE_DIR}/{name}/*/"):
            sizes[os.path.basename(folder.rstrip("/"))][name] = disk_usage(folder)
    return sizes


def keep_reason(session):
    """Why the session is in use right now, or None."""
    if session["running"]:
        return "running right now"
    job = session["job"]
    if job and job.get("state") not in FINISHED_JOB_STATES:
        return f"background job is {job.get('state')}"
    return None


def verdict(session, sessions):
    """(verdict, reason) for one session:
    KEEP  = in use right now (running, or its background job is active)
    CHECK = deleting may lose the only context for unfinished work
    SAFE  = nothing depends on it; you only lose the ability to --resume / reread it
    """
    reason = keep_reason(session)
    if reason:
        return "KEEP", reason
    if session["uncommitted"]:
        return "CHECK", f"{len(session['uncommitted'])} file(s) it edited are still uncommitted"
    if session["cwd"] and not os.path.isdir(session["cwd"]):
        return "SAFE", "project folder no longer exists"
    if not session["prompts"] or (len(session["prompts"]) <= 1 and session["size"] < TRIVIAL_SIZE):
        return "SAFE", "trivial (≤1 prompt)"
    if session["continued_in"] in sessions:
        return "SAFE", "continued in a later session"
    return "SAFE", "nothing pending; edits committed or none"


def link_sessions(sessions, plans, side_sizes, running):
    """Add cross-references, running state and the verdict to every session."""
    continued_from = collections.defaultdict(list)
    for session in sessions.values():
        if session["continued_in"]:
            continued_from[session["continued_in"]].append(session["sid"])
    for session in sessions.values():
        session["continued_from"] = continued_from[session["sid"]]
        session["plans"] = sorted(slug for slug in session["slugs"] if slug in plans)
        session["side"] = side_sizes.get(session["sid"], {})
        session["running"] = session["sid"] in running
        session["verdict"], session["why"] = verdict(session, sessions)


# ---- report -----------------------------------------------------------------------------
def plan_status(session):
    return "approved" if session["plan_approved"] else "rejected" if session["plan_rejected"] else "not submitted"


def session_details(session):
    """Extra report lines for a session: warnings first, then links and sizes."""
    lines = []
    age_days = (time.time() - session["updated"]) / 86400
    if age_days < RECENT_DAYS and not session["running"]:
        lines.append(f"recent ({age_days:.1f}d ago): delete only if you won't --resume it")
    if session["outside_git"]:
        lines.append("edited outside git (old versions only in this transcript/file-history): " + few_paths(session["outside_git"]))
    lines += [f"plan: plans/{slug}.md ({plan_status(session)})" for slug in session["plans"]]
    if session["uncommitted"]:
        lines.append("uncommitted: " + few_paths(session["uncommitted"]))
    if session["edits"]:
        gone = f", {len(session['gone'])} since deleted" if session["gone"] else ""
        lines.append(f"edited {len(session['edits'])} file(s){gone}")
    if session["continued_in"]:
        lines.append(f"continued in → {session['continued_in'][:8]}")
    if session["continued_from"]:
        lines.append("continued from ← " + ", ".join(sid[:8] for sid in session["continued_from"]))
    if session["job"]:
        lines.append(f"job: {session['job'].get('state')} — {str(session['job'].get('detail') or '')[:60]}")
    if session["subagents"]:
        lines.append(f"{session['subagents']} subagent log(s)")
    if session["side"]:
        lines.append("side: " + ", ".join(f"{name} {human_size(size)}" for name, size in session["side"].items()))
    return lines


def print_session(number, session):
    label = session["verdict"]
    dates = f"{format_time(session['started'])} → {format_time(session['updated'])}"
    stats = f"{human_size(session['size']):>6}  {len(session['prompts']):>3} prompts"
    print(f"{number:3} {VERDICT_COLOR[label]}{label:5}{RESET} {session['sid'][:8]}  {dates}  {stats}  {BOLD}{session['title']}{RESET}")
    missing = " (MISSING)" if session["cwd"] and not os.path.isdir(session["cwd"]) else ""
    print(f"{INDENT}project: {short_path(session['cwd']) or session['project_dir']}{missing}")
    print(f"{INDENT}why: {session['why']}")
    print(f"{INDENT}first prompt: {session['first_prompt']!r}")
    for line in session_details(session):
        print(f"{INDENT}{line}")


def print_sessions(shown):
    for number, session in enumerate(shown, 1):
        print_session(number, session)
    tally = collections.Counter(session["verdict"] for session in shown)
    print(f"\n{BOLD}Totals:{RESET} " + ", ".join(f"{label} {count}" for label, count in sorted(tally.items())))


def print_empty_project_dirs(sessions):
    with_sessions = {session["project_dir"] for session in sessions.values()}
    empty = [folder for folder in sorted(glob.glob(f"{CLAUDE_DIR}/projects/*/")) if os.path.basename(folder.rstrip("/")) not in with_sessions]
    if not empty:
        return
    print(f"\n{BOLD}Project folders with no sessions{RESET} (memory is keyed by git root, transcripts by cwd)")
    for folder in empty:
        memory = glob.glob(f"{folder}memory/*")
        print(f"  {folder}  memory files: {len(memory)}" + ("  ← KEEP: holds memory" if memory else "  (removable)"))


def print_plans(plans, sessions):
    print(f"\n{BOLD}Plans (plans/<slug>.md — one per session that used plan mode){RESET}")
    for slug, plan in sorted(plans.items(), key=lambda item: -item[1]["mtime"]):
        owner = sessions.get(plan["owner"])
        if owner:
            linked = f"session {owner['sid'][:8]} in {short_path(owner['cwd'])} ({plan_status(owner)}; verdict: {owner['verdict']})"
        else:
            linked = "ORPHAN — its session transcript is gone"
        print(f"  {slug}.md  {human_size(plan['size'])}  {format_time(plan['mtime'])}  \"{plan['heading'][:50]}\"\n      → {linked}")


def print_orphans(sessions, plans, side_sizes, jobs):
    print(f"\n{BOLD}Orphans (left behind by deleted sessions — always safe to remove){RESET}")
    folders = [(sid, sizes) for sid, sizes in side_sizes.items() if sid not in sessions]
    orphan_jobs = [job_id for job_id in jobs if not any(sid.startswith(job_id) for sid in sessions)]
    orphan_plans = [plan["path"] for plan in plans.values() if plan["owner"] not in sessions]
    if not (folders or orphan_jobs or orphan_plans):
        print("  none")
    for sid, sizes in folders:
        print(f"  {sid[:8]}: " + ", ".join(f"{CLAUDE_DIR}/{name}/{sid} ({human_size(size)})" for name, size in sizes.items()))
    for job_id in orphan_jobs:
        print(f"  {CLAUDE_DIR}/jobs/{job_id} (job state: {jobs[job_id].get('state')})")
    for path in orphan_plans:
        print(f"  {path}")


# ---- delete -----------------------------------------------------------------------------
def ask(question):
    """input() that exits quietly on Ctrl-D / Ctrl-C."""
    try:
        return input(question)
    except (EOFError, KeyboardInterrupt):
        sys.exit("")


def parse_selection(text, count):
    """1-based numbers from e.g. '1-5 10 12-13', in order without repeats; exits on a bad item."""
    numbers = []
    for item in text.split():
        low, dash, high = item.partition("-")
        high = high if dash else low
        if not (low.isdecimal() and high.isdecimal() and 1 <= int(low) <= int(high) <= count):
            sys.exit(f"bad number or range: {item}")
        numbers += range(int(low), int(high) + 1)
    return list(dict.fromkeys(numbers))


def delete_session(session):
    """Remove the transcript, its folder and its side folders; missing parts are fine."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(session["path"])
    for folder in [session["folder"]] + [f"{CLAUDE_DIR}/{name}/{session['sid']}" for name in SIDE_FOLDERS]:
        shutil.rmtree(folder, ignore_errors=True)


def delete_prompt(shown):
    """Ask which listed sessions to delete, confirm, then delete all that are not in use."""
    numbers = parse_selection(ask("\nDelete which (e.g. 1-5 10-19 25; Enter = none): "), len(shown))
    picked = [shown[number - 1] for number in numbers]
    if not picked:
        return
    for session in picked:
        print(f"  {session['verdict']:5} {session['sid'][:8]}  {session['name']}")
    if ask(f"Delete {len(picked)} session(s)? [y/N] ").lower() != "y":
        return
    running = running_session_ids()  # re-read: a session may have been resumed meanwhile
    for session in picked:
        session["running"] = session["sid"] in running
        reason = keep_reason(session)
        if reason:
            print(f"skipped {session['sid']}  {session['name']}  ({reason})")
        else:
            delete_session(session)
            print(f"deleted {session['sid']}  {session['name']}")


# ---- main -------------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-p", dest="project", metavar="PROJECT_SUBSTRING", help="only sessions whose project folder name contains this")
    parser.add_argument("-o", dest="only_orphans", action="store_true", help="only list orphans")
    args = parser.parse_args()

    jobs = load_jobs()
    sessions = {}
    for path in sorted(glob.glob(f"{CLAUDE_DIR}/projects/*/*.jsonl")):
        session = scan_session(path, jobs)
        sessions[session["sid"]] = session
    classify_edits(sessions)
    plans = load_plans(sessions)
    side_sizes = side_folder_sizes()
    link_sessions(sessions, plans, side_sizes, running_session_ids())

    shown = []
    if not args.only_orphans:
        # Oldest first; the number is what the delete prompt takes.
        shown = sorted((s for s in sessions.values() if not args.project or args.project in s["project_dir"]), key=lambda s: s["updated"])
        print_sessions(shown)
        print_empty_project_dirs(sessions)
        print_plans(plans, sessions)
    print_orphans(sessions, plans, side_sizes, jobs)
    if shown and TTY:  # tty only, so piping the report to less still works
        delete_prompt(shown)


if __name__ == "__main__":
    main()
