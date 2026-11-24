# Agent Bug Triage Shop

A small Python order dashboard and a two-agent Switch workspace make a pagination fix visible and reviewable in one shared bug thread. The working application uses half-open slices: with 15 orders per page, page one ends with order **#1015** and page two starts with **#1016**. A regression audit demonstrates how an offset of 14 would duplicate #1015, then checks that the corrected implementation returns all 37 synthetic orders exactly once.

The order dataset and application are original, synthetic examples. The private shop source used in the upstream walkthrough is unavailable; this project reproduces the described boundary symptom, not that private repository. No second unspecified bug is invented.

## Run locally

Python 3.10+ is sufficient. There are no runtime dependencies, model downloads, credentials or network calls.

```powershell
python -B -m unittest discover -s tests -v
python -B -m tinyshop orders --page 2 --per-page 15
python -B -m tinyshop regression
python -B -m tinyshop serve --port 8886
```

Open [the orders dashboard](http://127.0.0.1:8886/). Other routes are `/workflow`, `/api/orders?page=2&per_page=15` and `/api/regression`. Pagination accepts positive integer pages within the available range and page sizes from 1 to 100. Invalid requests return HTTP 400 with a JSON error. The server binds only to loopback and exposes read-only routes; it is a local teaching app.

The regression command reports `seeded_overlap: [1015]`, `fixed_page_one_last: 1015`, `fixed_page_two_first: 1016`, `fixed_count: 37`, `unique_count: 37`, and `complete_and_ordered: true`. This is executable deterministic evidence, not an agent transcript.

## Code map

| File | Responsibility and connection |
|---|---|
| `tinyshop/__init__.py` | Identifies the Python package. |
| `tinyshop/orders.py` | Immutable synthetic orders, exact money formatting, validated pagination and the boundary regression audit; shared by CLI and HTTP routes. |
| `tinyshop/web.py` | Escaped HTML dashboard, workflow guide and JSON API on a `ThreadingHTTPServer`; calls the shared order functions. |
| `tinyshop/__main__.py` | `orders`, `regression` and `serve` commands with argument validation. |
| `tests/test_shop.py` | Ten tests covering boundary behavior, exact coverage at all 100 page sizes, empty/final pages, invalid inputs, HTML escaping and real HTTP routes. |
| `switch-room.template.yaml` | Switch version 2 template defining the fixer, reviewer and their private room with separate checkout inputs. No kickoff message is included. |
| `requirements.txt` | Documents the standard-library-only runtime and tests. |
| `.gitignore` | Excludes caches, local environments, secrets and generated data. |

```mermaid
flowchart LR
  Human[Human reports one bug in a private thread] --> Room[Switch room]
  Room --> Fixer[claude-fixer: checkout A]
  Fixer --> Tests[Reproduce, regression test, fix, test]
  Tests --> Handoff[Branch SHA and evidence in same thread]
  Handoff --> Reviewer[codex-reviewer: checkout B]
  Reviewer --> Findings[Review and test without edits]
  Findings --> Room
  Room --> Approval[Human local preview and release approval]
  CLI[CLI] --> Orders[Shared pagination logic]
  Web[Local dashboard and JSON API] --> Orders
```

## Use the two-agent workspace

This configuration targets [Switch](https://github.com/sandbox-quantum/switch), checked at [revision 27793f0e61875f65f35d5b5542a23b047653db58](https://github.com/sandbox-quantum/switch/tree/27793f0e61875f65f35d5b5542a23b047653db58). It follows the real [version 2 template language](https://github.com/sandbox-quantum/switch/blob/27793f0e61875f65f35d5b5542a23b047653db58/docs/TEMPLATES.md), the [Bug Triage Room template](https://github.com/sandbox-quantum/switch/blob/27793f0e61875f65f35d5b5542a23b047653db58/core/switch_core/official_templates/rooms/bug-triage-room.yaml), and the separate coder/reviewer pattern from its [workroom example](https://github.com/sandbox-quantum/switch/blob/27793f0e61875f65f35d5b5542a23b047653db58/examples/room-templates/red-blue-workroom.template.yaml).

1. Manually install a compatible Switch server and Console using its [current setup documentation](https://docs.switchagents.ai/switch-rooms/getting-started). Enroll a machine that stays awake. Install and sign in to Claude Code and Codex on that machine using your own accounts.
2. Configure Slack using the [current Socket Mode setup guide](https://docs.switchagents.ai/switch-rooms/deploy/messaging-apps/slack). The connection is an outbound WebSocket, so it requires no public ingress URL. Supply Slack app and bot credentials only in Switch's configuration, never in this project. Link your Slack identity to Switch.
3. Create two independent local checkouts of your project. Give the fixer and reviewer different absolute directory paths. Both checkouts must point to the same remote so the reviewer can fetch the exact branch SHA. Do not set both parameters to one folder. Clone the remote separately, for example into `C:/work/shop-fixer` and `C:/work/shop-reviewer`.
4. Import `switch-room.template.yaml` through Switch Console's Templates page. Select the enrolled machine and configured Slack connection; supply those two distinct existing checkout paths. The template uses provider IDs `claude` and `codex`, disables `auto_approve` and creates a private room with both agents. Importing provisions resources; do it deliberately. This application never imports the template or connects any account for you.
5. Put one bug per thread. Mention `claude-fixer` with reproduction steps. Have it post its regression evidence and branch SHA before addressing `codex-reviewer` in that same thread. The reviewer fetches the branch in its own checkout and posts findings. The human reviews the running application and authorizes any release.

To practice the supplied boundary case, the `regression` command demonstrates the faulty arithmetic without leaving the working app broken. An actual agent exercise can use an intentionally modified disposable checkout, with the test `test_boundary_order_is_not_repeated` as the acceptance condition.

## Verification and limits

The local suite checks exact order coverage and ordering for every supported page size, the #1015/#1016 boundary, data escaping, and the HTTP interface. The supplied template was checked with the pinned upstream's actual `lint_template` (zero errors and warnings) and `compile_v2` (two agents and one private room with room addressing preserved). Those are configuration checks; no Switch server, Slack workspace, provider login or native coding-agent execution was started.

The workflow page is an explanation, not a fabricated successful conversation. The reviewer no-edit rule is an instruction convention; this template does not impose filesystem isolation or an operating-system read-only sandbox. Separate checkouts prevent concurrent edits to one working directory but do not enforce reviewer permissions. Switch and provider setup, host uptime and real branch handoff remain the operator's responsibility.
