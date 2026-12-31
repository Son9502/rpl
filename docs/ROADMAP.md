# RPL Roadmap

## Scope by version

| Version | Focus | Includes |
| --- | --- | --- |
| **v1** | Core game, one player, local | Engine (activity log, skills + star chart, hobby mapping, quests with types, checkpoints, streaks); Supabase storage; one-way Notion mirror; core MCP tools (`log_activity`, `complete_quest`, `status`, `daily_plan`, `undo`, `get_theme`); one theme; local server in Claude Desktop; daily plan via Claude or Notion scheduled runs; import script for my Pac-Man system; unit tests + first evals |
| **v1.x** | Hosted and proactive | Hosted server with OAuth (Claude custom connector, Notion Custom Agents); shop with stock and cooldowns; streak freezes; achievements; notifier worker with one channel (Telegram); streak warnings; maintenance jobs (rollover, log compaction); theme upload and validation; `score_quest`; `propose_quests` with approval; iCal feed |
| **v2** | Richer loop | Log by replying to messages; weekly recap; daily plan that reads calendar free time; built-in theme pack; Notion template; optional LLM-written notifications; interactive in-chat views (level bar, star chart) |
| **Later** | Nice to have | Two-way Notion sync; more channels (email, push); multi-user hardening; mobile view |
| **Out of scope** | Not planned | Selling it; bundling themes based on real games; social or multiplayer features |

## v1 definition of done

- I can log a day of real activities from Claude Desktop and see correct XP, levels, and streaks
- Recomputing from the log reproduces the same state
- The Notion mirror shows today's quests and checkpoints, and they appear in Notion Calendar
- My existing Pac-Man data is imported
- Tests pass in CI; evals cover logging vs. planning, duplicates, and vague inputs

## Build order (v1)

1. Engine with no I/O: log → state, level curve, streaks, quests, checkpoints
2. Supabase schema + migrations + repository layer
3. MCP server with the core tools (stdio)
4. Notion mirror (one-way)
5. Import script for the Pac-Man system
6. Evals + demo video with sample data

## Check-in rules (v1.x)

- Morning daily plan, evening streak warning (only if the streak is at risk), weekly recap
- Quiet hours and a daily message cap
- Templates first; LLM wording optional later

## Calendar

- **v1:** quests, dailies, and checkpoints have date properties in the Notion mirror, so they show up in Notion Calendar
- **v1.x:** subscribable iCal feed for Google or Apple Calendar
- **v2:** read free time to place quests in the daily plan
