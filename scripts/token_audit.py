"""Token audit of a Claude Code session for the agent ledger (references/agents.md "Ledger").

Reads the session transcript <session>.jsonl and its subagents in <session>/subagents/agent-*.jsonl (+ .meta.json) and
prints markdown: one row per subagent, the designer (main session) total, and with --windows one row per owner message
(the designer's work from that message to the next).
Transcripts: %USERPROFILE%\\.claude\\projects\\<project path with - for separators>\\<session id>.jsonl (newest = current).

Billed volume per API call = "in" (uncached input + cache write), cache read, output; each API message id counted once.
Cost = list price from references/agents.md, cache write 1.25 x input price, cache read 0.1 x input price; an estimate,
not an invoice. The Agent tool's own "total_tokens" is about the agent's final context size, not its billed volume: a
review that ends at ~500k context re-reads its cache on every call (CD-PWR stage B: 503k "tokens", 19.3M cache read,
~$28). Record the billed columns in the ledger and keep the Agent figure as "end context" if wanted.

Usage: python token_audit.py <session.jsonl> [--since 2026-11-25T13:00] [--windows] [--out audit.md]
"""
import sys, os, json, glob, collections, argparse
from datetime import datetime

PRICE = {'haiku': (0.10, 0.50), 'sonnet': (2, 10), 'opus': (4, 20), 'fable': (8, 40)}     # $/Mtok in / out


def tier(model):
    for k in PRICE:
        if k in (model or ''): return k
    return 'opus'


def records(path):
    for line in open(path, encoding='utf-8'):
        if line.strip(): yield json.loads(line)


def owner_text(r):
    """The owner's own message text, or None (tool results, reminders, notifications, skill loads, summaries)."""
    if r.get('type') != 'user' or r.get('isMeta') or r.get('isCompactSummary'): return None
    c = r['message'].get('content')
    if isinstance(c, list):
        if any(x.get('type') == 'tool_result' for x in c): return None
        c = ' '.join(x.get('text', '') for x in c if x.get('type') == 'text')
    c = (c or '').strip()
    return None if not c or c.startswith('<') else c


def usage(path, since='', until='~'):
    seen = set(); s = collections.Counter(); t0 = t1 = model = None
    for r in records(path):
        if r.get('type') != 'assistant' or not (since <= r.get('timestamp', '') < until): continue
        m = r['message']
        if m.get('id') in seen: continue
        seen.add(m.get('id')); u = m.get('usage') or {}; model = m.get('model') or model
        s['calls'] += 1; s['in'] += u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0)
        s['cr'] += u.get('cache_read_input_tokens', 0); s['out'] += u.get('output_tokens', 0)
        t0 = t0 or r['timestamp']; t1 = r['timestamp']
    return s, t0, t1, model


def cost(s, model):
    pi, po = PRICE[tier(model)]
    return (s['in'] * 1.25 * pi + s['cr'] * 0.1 * pi + s['out'] * po) / 1e6


def k(n): return '%.1fM' % (n / 1e6) if n >= 1e6 else '%dk' % round(n / 1e3)


def minutes(a, b):
    f = lambda t: datetime.fromisoformat(t.replace('Z', '+00:00'))
    return round((f(b) - f(a)).total_seconds() / 60) if a and b else 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('session'); ap.add_argument('--since', default='')
    ap.add_argument('--windows', action='store_true'); ap.add_argument('--out')
    a = ap.parse_args(); out = []
    sub = os.path.join(os.path.splitext(a.session)[0], 'subagents')
    out += ['## Subagents', '', '| Start (UTC) | Agent | Model | Task | Calls | In + cache write | Cache read | Out | Min | ~$ |',
            '|---|---|---|---|---|---|---|---|---|---|']
    rows = []
    for f in glob.glob(os.path.join(sub, 'agent-*.jsonl')):
        meta = f.replace('.jsonl', '.meta.json'); meta = json.load(open(meta, encoding='utf-8')) if os.path.exists(meta) else {}
        s, t0, t1, model = usage(f)
        if not t0 or t0 < a.since: continue
        rows.append((t0, os.path.basename(f)[6:14], model, meta.get('description', ''), s, t1))
    tot = collections.Counter(); tc = 0
    for t0, aid, model, desc, s, t1 in sorted(rows):
        c = cost(s, model); tot.update(s); tc += c
        out.append('| %s | %s | %s | %s | %d | %s | %s | %s | %d | %.1f |' % (t0[:16].replace('T', ' '), aid,
                   (model or '').replace('claude-', ''), desc, s['calls'], k(s['in']), k(s['cr']), k(s['out']), minutes(t0, t1), c))
    out.append('| | **subagents** | | | %d | %s | %s | %s | | **%.1f** |' % (tot['calls'], k(tot['in']), k(tot['cr']), k(tot['out']), tc))
    s, t0, t1, model = usage(a.session, a.since)
    out += ['', '## Designer (main session)', '', '%s to %s, %s: %d calls, in + cache write %s, cache read %s, out %s, ~$%.1f'
            % ((t0 or '')[:16], (t1 or '')[:16], (model or '').replace('claude-', ''), s['calls'], k(s['in']), k(s['cr']), k(s['out']), cost(s, model))]
    if a.windows:
        msgs = [(r['timestamp'], owner_text(r)) for r in records(a.session) if owner_text(r)]
        msgs = [m for m in msgs if m[0] >= a.since]
        out += ['', '| Owner message (UTC) | Request | Calls | In + cache write | Cache read | Out | Min | ~$ |', '|---|---|---|---|---|---|---|---|']
        for i, (ts, text) in enumerate(msgs):
            end = msgs[i + 1][0] if i + 1 < len(msgs) else '~'
            s, w0, w1, m = usage(a.session, ts, end)
            if not s['calls']: continue
            req = ' '.join(text.split())[:60].replace('|', '/')
            out.append('| %s | %s | %d | %s | %s | %s | %d | %.1f |' % (ts[:16].replace('T', ' '), req, s['calls'],
                       k(s['in']), k(s['cr']), k(s['out']), minutes(ts, w1), cost(s, m)))
    text = '\n'.join(out)
    if a.out: open(a.out, 'w', encoding='utf-8').write(text + '\n')
    sys.stdout.reconfigure(encoding='utf-8'); print(text)


if __name__ == '__main__':
    main()
