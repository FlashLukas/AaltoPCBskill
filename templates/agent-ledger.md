# <Project>: agent ledger

One row per subagent from the first one, plus one "designer" row per owner request. Tokens are the billed volume from
`<skill>/scripts/token_audit.py <session.jsonl> --windows` (not the Agent tool's `total_tokens`, which is only the end
context). Verdict: useful / partial / wasted / escalated. Read at each phase end (aalto-pcb-skill references/agents.md,
"Ledger").

| Date | Phase | Role | Model / effort | Task | Metric before -> after | In + cache write | Cache read | Out | ~$ | Min | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
