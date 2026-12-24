# Contributing

Thanks for helping make forecast accountability a habit.

## Good first issues
- Add a free data source with a fallback + `data_quality` flag.
- Add a unit test for a scoring edge case (ties, zero ranges, event-day caps).
- Add a post-mortem where the framework failed (this is the most valuable kind of PR).

## Ground rules
- **No unverifiable claims** in docs; if a signal is unproven, say so.
- Keep prediction bands explicit (`low`, `high`) and scoreable.
- Do not commit API keys or private positions.
- Run `python3 -m unittest discover -s tests` before opening a PR.
