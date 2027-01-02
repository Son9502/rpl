# RPL Decisions

Decisions are listed newest-last. Each has the date, what was decided, and why

## 2026-12-30: Pivot from Wildcard to an MCP gamification engine

- **Decided:** replace the Wildcard personal-agent app with RPL, a gamification MCP server, engine, and notifier
- **Why:** the full app (mobile, always-on assistant, task agents) stalled; an MCP server is a smaller, finishable scope, reuses Odessie's MCP work, and generalizes my working Pac-Man Notion system

## 2026-12-30: Name: Role-Playing Life (RPL)

- **Decided:** full name Role-Playing Life, short name RPL
- **Why:** clear and descriptive; GPL was rejected (clashes with the GNU license) and LRP was rejected (reads backward, close to LARP)

## 2026-12-30: Python and the official MCP Python SDK

- **Why:** same stack as Odessie, so the patterns are learned once

## 2026-12-30: Supabase is the source of truth; Notion is a one-way mirror

- **Decided:** game state lives in Supabase Postgres; the engine writes quests, checkpoints, and the daily plan to Notion databases
- **Why:** transactions, row-level security, and no Notion rate limits on the engine, while Notion Calendar and Notion's agent still work
- **Trade-off:** hand edits in Notion don't sync back in v1; changes go through the tools

## 2026-12-30: Append-only activity log

- **Decided:** every action is an event; XP, levels, and streaks are derived
- **Why:** safe recompute, easy corrections, theme switches, and log compaction

## 2026-12-30: The engine scores; the agent proposes

- **Decided:** agents report events and suggest quests; only the engine awards XP, within caps; generated quests need approval
- **Why:** consistent numbers and no inflated scores, whichever agent is used

## 2026-12-30: Themes are schema-checked YAML files

- **Decided:** one theme-agnostic engine, themes as files; only original themes are bundled
- **Why:** extensibility and an easy path for contributors, without IP issues

## 2026-12-30: Day boundaries and streak freezes

- **Decided:** a day is 12:00:00 AM to 11:59:59 PM in the player's time zone; streak freezes are bought in the shop with stock limits and a cooldown
- **Why:** a simple rule, with forgiveness built into the game

## 2026-12-30: Corrections are reversal events

- **Decided:** `undo` adds a reversal event instead of editing history

## 2026-12-30: Theme changes need a mapping step

- **Decided:** renaming or removing a category mid-game requires mapping old categories to new ones

## 2026-12-30: Privacy

- **Decided:** data stays in the player's own Supabase project and Notion workspace; the server makes no LLM calls; demos use sample data only

## 2026-12-30: Notifier is a separate process

- **Decided:** check-ins run in a scheduled worker that shares the engine; message text uses templates first
- **Why:** MCP servers only respond to agents and can't start conversations

## 2026-12-30: Calendar through Notion first

- **Decided:** date properties in the Notion mirror (Notion Calendar) in v1, an iCal feed in v1.x, free-time reading in v2

## 2026-12-30: Single player first

- **Decided:** v1 uses my own credentials; public OAuth comes with hosting in v1.x

## 2026-12-30: Open source

- **Decided:** MIT, open to contributions, themes first

## 2027-01-02: State is computed as of a given time

- **Decided:** `compute_state` takes a timezone-aware `as_of` and ignores events after it
- **Why:** the engine has no clock, so the caller passes the time in. The same log and `as_of` always give the same state, and past states can be replayed

## 2027-01-02: Quest deadlines are stored but not enforced

- **Decided:** quests have an optional `deadline`. Completing a quest after it is still allowed and scores normally
- **Why:** the penalty for a late quest (less XP, expiry, nothing) is a game-design choice that needs real use first. Storing the date now lets the Notion mirror and notifier show it
- **Revisit:** when deciding the notifier's deadline reminders

## 2027-01-02: Streak freezes before the shop

- **Decided:** the engine accepts `freeze_used` events. A frozen day keeps a streak alive without adding to it, and each day can be frozen only once. Buying freezes, stock, cooldowns and currency are not modelled yet
- **Why:** streaks are v1 and the shop is v1.x. Later, the shop can emit `freeze_used` events without changing the streak rules

## 2027-01-02: Placeholder skill curve

- **Decided:** XP to the next skill level is `150 × level^1.6`, set in `Rules.skill_curve`
- **Why:** skills need a slower curve than the player level (`100 × level^1.5`) so the star chart fills in over months. The numbers are a placeholder until two weeks of real use

## Open decisions

- Hosting provider for the server and notifier
- First notification channel (Telegram is the current default)
- Level and XP numbers, after two weeks of real use
- Whether the existing GitHub Actions retire and whether the Vercel map reads from the engine
