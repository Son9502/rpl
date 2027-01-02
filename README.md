# Role-Playing Life (RPL)

> Turn your life into a game you design. RPL is an MCP server and game engine that lets an AI agent track your quests, skills, and streaks, scored by rules you control and styled in any theme you want

**Status:** v1 in progress (engine) · **License:** MIT · **Stack:** Python, MCP Python SDK, Supabase, Notion API

---

## What it is

RPL is a theme-agnostic gamification engine for real life. You log what you do ("45 minutes of guitar", "closed two issues") through any MCP-capable agent, such as Claude or Notion's agent. The engine turns those events into XP, skill levels, streaks, quest progress, and checkpoints

It has three parts:

- **Game engine:** the rules. XP, levels, streaks, quests, skills, shop. Pure Python, fully tested
- **MCP server:** the tools agents call to log activity, check status, and plan the day
- **Notifier:** a scheduled worker that checks in with you: a daily plan, streak warnings, and recaps

RPL is a portfolio project built around my own Pac-Man-themed Notion system, generalized so anyone can bring their own theme

## How it works

```
                      ┌── MCP server ─────── Claude, Notion agent, Cursor, ...
                      │   (agents call tools)
Game engine ──────────┤
(rules, scoring)      └── Notifier worker ── Telegram, email, (more later)
      │                   (runs on a schedule)
      ▼
Supabase Postgres ─────── Notion mirror (one-way: quests, checkpoints, daily plan)
(source of truth)          └── shows up in Notion Calendar via date properties
```

### Core design ideas

- **The activity log is the source of truth.** Every action is an append-only event. XP, levels, and streaks are computed from the log, never edited by hand. That makes recomputing, theme switches, and corrections safe
- **The engine scores; the agent proposes.** Agents report what happened and can suggest quests or story beats, but only the engine awards XP, within caps set by the rules
- **Themes are files, not code.** A YAML theme renames and reskins everything (currency, levels, zones, voice) without touching the engine
- **Tools are idempotent.** Completing a quest twice counts once. Every write carries an idempotency key
- **You approve anything generated.** New quests or story chapters from the agent stay pending until you accept them

## Game model

| Entity | Purpose |
| --- | --- |
| **Activity Log** | Append-only events: time, activity, amount, note, source (agent, user, worker), XP awarded. Corrections are reversal events, not edits |
| **Skills** | Name, XP, level, position on the star chart (a skill tree with prerequisites) |
| **Hobbies** | Real activities mapped to skills with weights (guitar → Music 0.8, Discipline 0.2) |
| **Quests** | One table with a `type`: main, side, or daily. Reward, target skills, deadline, repeatable, status |
| **Checkpoints** | Ordered milestones in a quest line that unlock the next chapter, with a bonus |
| **Shop** | Rewards with cost, stock, and cooldown. Streak freezes live here |
| **Player** | Total XP, level, currency, streaks (computed) |
| **Achievements** | Named rules, such as "7-day streak" |

### Starting numbers (to be tuned after real use)

- Daily target: about 100–150 XP on a solid day
- Activities: about 10 XP per 15 focused minutes, halved after about 2 hours of the same activity in a day
- Quests: daily 10–25, side 25–100, main 200–500; checkpoints add a bonus of about 1.5×
- Player level: XP to next level = `100 × level^1.5`
- Skills: a separate, slower curve so the star chart fills in over months
- Shop prices: priced in days of effort (small reward ≈ 1 day of XP, big reward ≈ 1–2 weeks)

## Day rules

- A day runs from **12:00:00 AM to 11:59:59 PM** in the player's own time zone
- Missing a day breaks a streak unless a **streak freeze** is used. Freezes are bought in the shop, with limited stock and a cooldown

## MCP tools (planned)

| Tool | What it does |
| --- | --- |
| `log_activity(activity, amount, note)` | Logs an event; the engine computes XP, skill gains, and streaks |
| `complete_quest(quest_id)` | Marks a quest done (idempotent) |
| `score_quest(quest_id, evidence)` | For open-ended quests: the agent picks a rubric score, the engine caps it |
| `status()` | Level, XP to next level, streaks, recent achievements |
| `daily_plan()` | Today's dailies, due quests, and suggestions |
| `weekly_summary()` | Recap of the week |
| `analyze_progress()` | Stats for the agent to turn into insight ("Music untouched for 9 days") |
| `propose_quests()` | Agent-generated quests or story beats, pending approval |
| `buy_item(item_id)` | Spend currency in the shop (stock and cooldown enforced) |
| `undo(event_id)` | Adds a reversal event |
| `get_theme()` / `list_themes()` / `switch_theme(theme)` | Theme info and switching, including the narration voice |
| `setup_workspace(theme)` | Creates the Notion mirror databases using the theme's names |

## Themes

```yaml
name: Arcade Maze
currency: { name: Dots, icon: "•" }
levels:
  curve: power          # 100 × level^1.5
  base: 100
  exponent: 1.5
  titles: [Rookie, Chaser, Ghost Hunter, High Scorer]
categories:
  - { id: music, name: Music Maze, xp_per_15_min: 10 }
  - { id: coding, name: Code Maze, xp_per_task: 25 }
shop:
  - { id: freeze, name: Power Pellet (Streak Freeze), cost: 150, stock: 2, cooldown_days: 7 }
achievements:
  - { id: streak_7, name: Perfect Week, rule: "streak >= 7" }
voice: "Upbeat arcade announcer, short lines, retro slang"
```

- Theme files are checked against a JSON Schema; invalid themes fail with a clear error
- Renaming or removing a category mid-game requires a mapping step so progress is never lost
- **IP note:** you can build a theme around any game for your own use, but RPL only ships original, generic themes (Arcade, Fantasy RPG, Space, Garden). Themes based on real games are never bundled or shared

## Using it

| Client | How | Notes |
| --- | --- | --- |
| **Claude Desktop / Claude Code** | Local server (stdio) | Easiest for development |
| **Claude (web, desktop, mobile)** | Remote custom connector | Needs the hosted server; works on any Claude plan (Free allows one custom connector) |
| **Notion agent / Custom Agents** | Custom MCP connection | Business or Enterprise plan; can run on a schedule |
| **Others (Cursor, ChatGPT, ...)** | Standard MCP | Any MCP client should work |

A Claude skill with "house rules" (log when I mention finishing something, speak in the theme's voice, ask before logging anything vague) makes logging feel automatic

## Check-ins

The notifier is a separate scheduled process that uses the same engine:

- Daily plan each morning
- Streak warnings before the day ends
- Level-ups, checkpoint unlocks, and quest deadlines
- Weekly recap

Guardrails: quiet hours, a daily message cap, opt-out per message type, and encouraging wording ("Pick up where you left off", never "You failed")

## Privacy

- Activity logs can be personal. Data stays in your own Supabase project and Notion workspace
- The server makes **no LLM calls of its own**; your agent does the thinking with your data
- The public demo uses made-up sample data only

## Project layout (planned)

```
rpl/
├── engine/        # rules, scoring, levels, streaks (no I/O)
├── storage/       # Supabase repository + Notion mirror
├── mcp_server/    # MCP tools
├── notifier/      # scheduled jobs + channel adapters
├── themes/        # built-in themes + JSON Schema
├── scripts/       # import from an existing Notion system
├── evals/         # LLM tool-use evals
└── tests/
```

## Development

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12+.

```sh
uv sync              # install dev dependencies into .venv
uv run pytest        # unit + property tests
uv run ruff check .  # lint
```

## Testing

- Unit tests for every rule: XP math, level curves, streaks, freezes, caps, idempotency
- Property tests for recompute-from-log (same log → same state)
- LLM evals: does the agent log the right thing? ("I plan to run tomorrow" should **not** be logged)

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/decisions.md](docs/decisions.md)

## Contributing

Contributions are welcome, especially new themes. See CONTRIBUTING.md (coming with v1)

## License

MIT
