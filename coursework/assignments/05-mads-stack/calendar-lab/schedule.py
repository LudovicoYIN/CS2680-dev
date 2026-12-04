"""Choose a one-hour meeting from the course's three single-event UTC calendars."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path


UTC = timezone.utc
MINUTE = timedelta(minutes=1)
DURATION = timedelta(hours=1)
FORMAT = "%Y%m%dT%H%M%SZ"
PEOPLE = ("alice", "bob", "carol")


def events(path):
    """Read the nonrecurring UTC VEVENT intervals used in the task fixtures."""
    current = None
    intervals = []
    for line in path.read_text().splitlines():
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT":
            start, end = current["DTSTART"], current["DTEND"]
            if end <= start:
                raise ValueError(f"Invalid event interval in {path}")
            intervals.append((start, end))
            current = None
        elif current is not None:
            name, _, value = line.partition(":")
            if name.split(";")[0] in {"RRULE", "RDATE", "EXDATE", "RECURRENCE-ID"}:
                raise ValueError(f"Recurring event in {path} requires expansion")
            if name.split(";")[0] in {"DTSTART", "DTEND"}:
                current[name] = datetime.strptime(value, FORMAT).replace(tzinfo=UTC)
    return intervals


def at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute), tzinfo=UTC)


def find_meeting(calendars, first_day=date(2024, 1, 15), last_day=date(2024, 1, 19)):
    busy = []
    for name, intervals in calendars.items():
        for start, end in intervals:
            if name == "carol" and end.time() >= time(16, 45):
                end += 15 * MINUTE
            busy.append((start, end))

    per_day = {}
    day = first_day
    while day <= last_day:
        if day.weekday() < 5:
            # Intersect the workday, Alice 09–14, Bob from 10, and Carol 09–17.
            # Bob's Tuesday/Thursday 16:30 limit lies outside the common interval.
            start, closing = at(day, 10), at(day, 14)
            blocked = [*busy, (at(day, 12), at(day, 12, 30))]
            candidates = []
            while start + DURATION <= closing:
                if all(start + DURATION <= begin or start >= end for begin, end in blocked):
                    candidates.append(start)
                start += MINUTE
            per_day[day] = candidates
        day += timedelta(days=1)
    # The assignment prioritizes earliest time; simultaneous candidates represent the same slot.
    earliest = min((slot for slots in per_day.values() for slot in slots), default=None)
    return earliest, per_day


def write_event(path, start):
    stamp = datetime.now(UTC).strftime(FORMAT)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CS2680 Classroom//Scheduling//EN",
             "BEGIN:VEVENT", f"UID:team-planning-{start.strftime(FORMAT)}@example.com", f"DTSTAMP:{stamp}",
             f"DTSTART:{start.strftime(FORMAT)}", f"DTEND:{(start + DURATION).strftime(FORMAT)}",
             "SUMMARY:Team Planning Meeting", *(f"ATTENDEE:mailto:{person}@example.com" for person in PEOPLE),
             "END:VEVENT", "END:VCALENDAR"]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("/app"))
    args = parser.parse_args()
    calendars = {name: events(args.directory / f"{name}_calendar.ics") for name in PEOPLE}
    start, per_day = find_meeting(calendars)
    if start is None:
        raise SystemExit("No one-hour slot satisfies the constraints")
    write_event(args.directory / "meeting_scheduled.ics", start)
    print(json.dumps({"events": {name: len(value) for name, value in calendars.items()},
                      "valid_minute_starts": {str(day): len(value) for day, value in per_day.items()},
                      "selected_start_utc": start.strftime(FORMAT),
                      "selected_end_utc": (start + DURATION).strftime(FORMAT)}, indent=2))


if __name__ == "__main__":
    main()
