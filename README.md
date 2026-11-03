# Task Scheduler CLI

An interactive command-line task scheduler written in pure Python (standard library only).
Tasks are kept in priority order, can be completed and undone, are saved to JSON between
runs, and can be summarised in a statistics dashboard or a monthly calendar.

## Features

- Add tasks with a priority (`HIGH` / `MEDIUM` / `LOW`), an optional category and an optional
  deadline (defaults to 24 hours from now)
- `schedule` lists pending tasks in recommended order: highest priority first, then earliest deadline
- Mark tasks complete, and undo the last add or complete (up to 10 steps back)
- Statistics dashboard: completion rate, overdue count, mean / median / mode days remaining, top category
- Monthly calendar view showing how many tasks are due on each day
- Tasks are saved to `tasks.json` after every change and reloaded on start

## Requirements

Python 3.9 or newer. There are no third-party packages, so there is no `requirements.txt`.

## How to run

```bash
git clone https://github.com/rroyanirbinna-web/task-scheduler-cli.git
cd task-scheduler-cli
python interactivecli.py
```

Type `help` to see the commands and `exit` to quit. Example session:

```text
TaskCLI : add "Write report" HIGH --category Work --deadline 2026-12-01
Successfully Added 'Write report' with HIGH priority (Due: 2026-12-01)

TaskCLI : add "Buy groceries" LOW
Successfully Added 'Buy groceries' with LOW priority (Due: 2026-11-04)

TaskCLI : add "Prepare slides" MEDIUM --category Work --deadline 2026-11-20
Successfully Added 'Prepare slides' with MEDIUM priority (Due: 2026-11-20)

TaskCLI : schedule
Recommended order:
1. Write report (HIGH) Due: 2026-12-01
2. Prepare slides (MEDIUM) Due: 2026-11-20
3. Buy groceries (LOW) Due: 2026-11-04

TaskCLI : complete "Write report"
Marked 'Write report' as completed

TaskCLI : undo
Undid 'Complete': 'Write report' is pending again

TaskCLI : stats
TaskCLI : calendar --month 11 --year 2026
```

| Command | What it does |
|---|---|
| `add TITLE PRIORITY [--category C] [--deadline YYYY-MM-DD]` | Add a task (the deadline must be in the future) |
| `complete TITLE` | Mark a task as completed |
| `undo` | Undo the last add or complete |
| `schedule` | Show pending tasks in recommended order |
| `stats` | Show the statistics dashboard |
| `calendar [--month M] [--year Y]` | Show a monthly calendar (defaults to the current month) |

## Project structure

| File | Contents |
|---|---|
| `models.py` | `Task`, `RecurringTask`, the `Priority` enum, `TagMixin` and the task metadata namedtuple |
| `manager.py` | `TaskManager`: priority queue, dependency graph, scheduling generator, undo history, JSON save/load |
| `engines.py` | Statistics dashboard, calendar view and search/filter helpers |
| `interactivecli.py` | The interactive shell: argparse subcommands plus a dispatch table |

## Design decisions

1. **The priority queue stays sorted on insert.** `PriorityQueue.push` uses `bisect.insort`,
   which relies on `Task.__lt__` (priority first, then deadline). Because the queue is always in
   order, `schedule` simply walks it instead of sorting on every read.
2. **Dependencies form a graph with cycle detection.** Before `TaskManager.add_dependency` adds an
   edge, it runs an iterative depth-first search from the prerequisite and rejects the edge if it
   would create a cycle. `schedule()` is a generator that yields only incomplete tasks whose
   prerequisites are all complete.
3. **Undo history is bounded.** Each add or complete pushes a `copy.deepcopy` snapshot onto a
   `deque(maxlen=10)`, so memory use stays fixed and the oldest step drops off automatically.

Other details: deadlines are validated in a `@property` setter, tasks get a `uuid` ID stored in a
`namedtuple`, and `tasks.json` is written with a custom `json.JSONEncoder` that handles
`datetime`, `Enum`, `UUID` and `set` values.

## Current limitations

- Task dependencies, recurring tasks (`RecurringTask`, e.g. "every 3 days") and tags are
  implemented in the classes but have no CLI commands yet, and dependencies are not saved to
  `tasks.json`. So for now, `schedule` orders tasks by priority and deadline only.
- The undo history has a redo stack, but redo is not implemented.
- Deadlines are whole dates, so a deadline of today counts as "in the past".
