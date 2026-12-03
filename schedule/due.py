"""Is a weekly run due? `run.sh --if-due` asks this before doing anything.

launchd runs a StartCalendarInterval job missed while the Mac was ASLEEP once it
wakes, but skips one missed while it was POWERED OFF, silently: on 2026-11-30 the
Mac was off from Sunday 09:01 to Monday 10:07, the 07:00 slot passed, and the
week was lost with nothing in the log. So the LaunchAgent also runs at load
(login, and install.sh), and this decides whether that run is a real one.

A run is due when no FULL run (trigger other than "rebuild": a rebuild contacts no
catalogue) has STARTED since the most recent Monday 07:00 local, the scheduled
slot. That one rule answers every case:
  - Monday 07:00, the calendar firing: the slot is now, nothing has started since,
    so it runs.
  - a login on Tuesday after a missed Monday: still nothing since the slot -> runs.
  - a login on Tuesday after Monday's run: that run started after the slot -> skip.
  - a run that netgate stopped never reaches history.json -> the next login retries.
It reads `started_at` from history.json, which runlog.py writes on every run that
gets past netgate, whether or not later steps failed, and before `record`, so a
failed push does not make the week look missed.

Exit 0 = due, 3 = not due. An unreadable history counts as DUE: a duplicate run
costs one week's traffic, a skipped one costs a week of staleness that only the
status page would notice.

    python3 schedule/due.py [history.json]
"""
import datetime as dt
import json
import os
import sys

SLOT_WEEKDAY, SLOT_HOUR = 0, 7      # Monday 07:00 local, as in the plist template
NOT_DUE = 3


def last_slot(now):
    """The most recent Monday 07:00 at or before `now` (an aware local datetime)."""
    d = now.replace(hour=SLOT_HOUR, minute=0, second=0, microsecond=0)
    d -= dt.timedelta(days=(now.weekday() - SLOT_WEEKDAY) % 7)
    if d > now:
        d -= dt.timedelta(days=7)
    return d


def parse(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def is_due(history, now):
    """(due, reason). `history` is history.json's parsed content; `now` aware."""
    slot = last_slot(now)
    starts = []
    for r in (history or {}).get("runs") or []:
        if not isinstance(r, dict) or r.get("trigger") == "rebuild":
            continue
        try:
            starts.append(parse(r["started_at"]))
        except (KeyError, TypeError, ValueError):
            continue
    since = [s for s in starts if s >= slot]
    if since:
        return False, "a full run started %s, after the %s slot" % (
            max(since).isoformat(), slot.isoformat())
    last = max(starts).isoformat() if starts else "none recorded"
    return True, "no full run since the %s slot (last: %s)" % (slot.isoformat(), last)


def main(argv):
    path = argv[1] if len(argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "history.json")
    now = dt.datetime.now().astimezone()
    try:
        with open(path) as f:
            history = json.load(f)
    except (OSError, ValueError) as e:
        print("due: history unreadable (%s) - treating the run as due" % e)
        return 0
    due, reason = is_due(history, now)
    print("due: %s - %s" % ("yes" if due else "no", reason))
    return 0 if due else NOT_DUE


if __name__ == "__main__":
    sys.exit(main(sys.argv))
