"""Run a long job (Freerouting stage, zone fill, DRC, render) under a watchdog that always leaves a status file.

Why: routing agents died or hung mid-run and left nothing to inspect. This wrapper runs the job as its own process,
writes <runs>/<name>/status.json every few seconds, kills the process tree on a wall-clock timeout or when the log
stays silent too long, and writes a final state whatever happens. With --detach it re-launches itself detached from
the calling shell, so the job survives the agent or session that started it.

Usage:
  python run_watched.py --runs <dir> --name <run> [--timeout S] [--stall S] [--detach] [--cwd DIR] -- <command ...>
  python run_watched.py --runs <dir> --status          # table of all runs (also flags dead watchdogs)
  python run_watched.py --runs <dir> --stop <run>      # kill a run and its whole process tree
  --progress-log <file>: route.py sends Freerouting's output to pcb/freerouting<N>.log and prints nothing itself;
  without this the watchdog sees a silent job.log and kills a healthy run as "stalled".
  --env K=V: environment for the job (ROUTE_STAGE=4).
  --lock <board file>: refuse a second job that writes the same file (RACKs: two make_pcb.py on one board at once).
  Stop jobs with --stop, never by killing the shell that started them: on CD-PWR (24 Nov) stopping the bash task left
  its python/ngspice child running for 3 h.

status.json fields: name, state (starting|running|done|failed|timeout|stalled|watchdog-died), pid, cmd, cwd,
started, heartbeat, elapsed_s, exit_code, log, log_bytes, silent_s, progress {pass, unrouted, best_unrouted,
best_pass, passes_since_best, score}, tail (last lines), reason.

Freerouting writes its .ses only when it ends: let its own --router.job_timeout end it; --timeout here is the hard
backstop (set it 5-10 min above job_timeout). A plateau (passes_since_best large) is reported, never killed.
Stdlib only; Windows and POSIX.
"""
import argparse, json, os, re, subprocess, sys, time, datetime

HB = 5            # heartbeat period, s
DEAD = 60         # heartbeat older than this while "running" = watchdog died
FR = re.compile(r'pass #(\d+).*?score of ([\d.,]+) \((\d+) unrouted\)')


def now():
    return datetime.datetime.now().isoformat(timespec='seconds')


def write_status(path, st):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, path)


def tail(path, n=15, nbytes=65536):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2); size = f.tell(); f.seek(max(0, size - nbytes))
            return f.read().decode('utf-8', 'replace').splitlines()[-n:]
    except OSError:
        return []


def kill_tree(p):
    try:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, 9)
    except Exception:
        try: p.kill()
        except Exception: pass


def alive(sp):
    """True if the run at status path sp is running with a fresh heartbeat."""
    try:
        st = json.load(open(sp, encoding='utf-8'))
        age = time.time() - datetime.datetime.fromisoformat(st['heartbeat']).timestamp()
        return st.get('state') in ('starting', 'running') and age < DEAD
    except Exception:
        return False


def lock_path(a):
    key = re.sub(r'[^A-Za-z0-9_.-]+', '_', os.path.abspath(a.lock))[-120:]
    return os.path.join(a.runs, '_locks', key + '.json')


def busy(a):
    """Reason to refuse a start, or ''. Same name running, or another run holds the same --lock (e.g. the board)."""
    if alive(os.path.join(a.runs, a.name, 'status.json')):
        return f'run {a.name} is already running'
    if a.lock and os.path.exists(lock_path(a)):
        try: holder = json.load(open(lock_path(a), encoding='utf-8'))['name']
        except Exception: holder = '?'
        if holder != a.name and alive(os.path.join(a.runs, holder, 'status.json')):
            return f'lock {a.lock} held by running job {holder}'
    return ''


def stop(a):
    sp = os.path.join(a.runs, a.stop, 'status.json')
    st = json.load(open(sp, encoding='utf-8'))
    for pid in (st.get('watchdog_pid'), st.get('pid')):   # watchdog first, so it cannot overwrite the final state
        if pid:
            if os.name == 'nt': subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
            else:
                try: os.killpg(pid, 9)
                except Exception: pass
    st.update(state='killed', reason='stopped with --stop (process tree killed)', heartbeat=now(), finished=now())
    write_status(sp, st)
    if st.get('lock_file'):
        try: os.remove(st['lock_file'])
        except OSError: pass
    print(f'{a.stop}: killed')


def watch(a):
    d = os.path.join(a.runs, a.name); os.makedirs(d, exist_ok=True)
    sp, log = os.path.join(d, 'status.json'), os.path.join(d, 'job.log')
    why = busy(a)
    if why:
        print(f'refused: {why}'); return 3
    if a.lock:
        os.makedirs(os.path.dirname(lock_path(a)), exist_ok=True)
        json.dump({'name': a.name, 'since': now()}, open(lock_path(a), 'w', encoding='utf-8'))
    st = dict(name=a.name, state='starting', cmd=a.cmd, cwd=a.cwd or os.getcwd(), started=now(), heartbeat=now(),
              elapsed_s=0, exit_code=None, log=log, log_bytes=0, silent_s=0, progress={}, tail=[], reason='',
              watchdog_pid=os.getpid(), timeout_s=a.timeout, stall_s=a.stall,
              lock_file=lock_path(a) if a.lock else None)
    write_status(sp, st)
    kw = dict(cwd=a.cwd or None)
    if a.env:
        kw['env'] = dict(os.environ, **dict(e.split('=', 1) for e in a.env)); st['env'] = a.env
    if os.name == 'nt': kw['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
    else: kw['start_new_session'] = True
    plogs = [os.path.join(a.cwd, f) if a.cwd and not os.path.isabs(f) else f for f in a.progress_log]
    st['progress_logs'] = plogs
    t0 = time.time(); last_sig, last_change = None, t0
    best = {}                                         # per progress file: (best unrouted, pass)
    size = lambda f: os.path.getsize(f) if os.path.exists(f) else -1
    with open(log, 'ab') as lg:
        try:
            p = subprocess.Popen(a.cmd, stdout=lg, stderr=subprocess.STDOUT, **kw)
        except Exception as e:
            st.update(state='failed', reason=f'could not start: {e}', heartbeat=now()); write_status(sp, st); return 2
        st.update(state='running', pid=p.pid)
        try:
            while True:
                rc = p.poll(); t = time.time()
                sig = tuple(size(f) for f in [log] + plogs)   # any growing log counts as activity
                if sig != last_sig: last_sig, last_change = sig, t
                # progress from the most recently written progress log that started during this run, else job.log
                fresh = [f for f in plogs if os.path.exists(f) and os.path.getmtime(f) >= t0 - 1]
                src = max(fresh, key=os.path.getmtime) if fresh else log
                lines = tail(src, 400)
                prog = {}
                for ln in lines:
                    m = FR.search(ln)
                    if m:
                        u, n = int(m.group(3)), int(m.group(1))
                        b = best.get(src)
                        if b is None or u < b[0]: best[src] = (u, n)
                        prog = {'pass': n, 'score': m.group(2), 'unrouted': u}
                if prog:
                    bu, bp = best[src]
                    prog.update(best_unrouted=bu, best_pass=bp, passes_since_best=prog['pass'] - bp,
                                source=os.path.basename(src))
                st.update(heartbeat=now(), elapsed_s=round(t - t0), log_bytes=sig[0], silent_s=round(t - last_change),
                          progress=prog, tail=tail(log, 15) if src == log else tail(log, 5) + ['--- ' + os.path.basename(src)] + lines[-10:])
                if rc is not None:
                    st.update(state='done' if rc == 0 else 'failed', exit_code=rc,
                              reason='' if rc == 0 else f'exit code {rc}'); break
                if a.timeout and t - t0 > a.timeout:
                    kill_tree(p); st.update(state='timeout', reason=f'wall clock > {a.timeout} s, process tree killed'); break
                if a.stall and t - last_change > a.stall:
                    kill_tree(p); st.update(state='stalled', reason=f'log silent > {a.stall} s, process tree killed'); break
                write_status(sp, st); time.sleep(HB)
        except BaseException as e:                    # Ctrl-C, watchdog error: never leave "running"
            kill_tree(p); st.update(state='failed', reason=f'watchdog interrupted: {e!r}')
        finally:
            st.update(heartbeat=now(), elapsed_s=round(time.time() - t0), tail=tail(log, 15), finished=now())
            write_status(sp, st)
            if a.lock:
                try: os.remove(lock_path(a))
                except OSError: pass
    return 0 if st['state'] == 'done' else 1


def detach(argv):
    args = [sys.executable, os.path.abspath(__file__)] + [x for x in argv if x != '--detach']
    kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if os.name == 'nt':
        kw['creationflags'] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | 0x01000000  # BREAKAWAY_FROM_JOB
        try: p = subprocess.Popen(args, **kw)
        except OSError:                               # job object forbids breakaway: fall back without it
            kw['creationflags'] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            p = subprocess.Popen(args, **kw)
    else:
        kw['start_new_session'] = True; p = subprocess.Popen(args, **kw)
    return p.pid


def status_table(runs):
    rows = []
    for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        sp = os.path.join(runs, name, 'status.json')
        if not os.path.isfile(sp): continue
        try: st = json.load(open(sp, encoding='utf-8'))
        except Exception as e: rows.append(f'{name:24} unreadable status: {e}'); continue
        state = st.get('state')
        if state in ('running', 'starting'):
            age = time.time() - datetime.datetime.fromisoformat(st['heartbeat']).timestamp()
            if age > DEAD: state = f'watchdog-died (heartbeat {int(age)} s old; job pid {st.get("pid")} may still run)'
        pr = st.get('progress') or {}
        ptxt = (f"pass {pr.get('pass')} unrouted {pr.get('unrouted')} best {pr.get('best_unrouted')}@{pr.get('best_pass')}"
                f" (+{pr.get('passes_since_best')})") if pr else ''
        rows.append(f"{name:24} {state:10} {st.get('elapsed_s', 0):>6} s  silent {st.get('silent_s', 0):>4} s  {ptxt}  {st.get('reason', '')}")
    print('\n'.join(rows) if rows else f'no runs in {runs}')


def main():
    argv = sys.argv[1:]
    cmd = []
    if '--' in argv: i = argv.index('--'); argv, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--runs', required=True); ap.add_argument('--name'); ap.add_argument('--cwd')
    ap.add_argument('--timeout', type=float, default=0, help='hard wall-clock limit, s (0 = none)')
    ap.add_argument('--stall', type=float, default=600, help='kill if the log is silent this long, s (0 = never)')
    ap.add_argument('--detach', action='store_true'); ap.add_argument('--status', action='store_true')
    ap.add_argument('--lock', help='path of the resource this job writes (e.g. the board); a second job with the same lock is refused')
    ap.add_argument('--stop', metavar='NAME', help='kill run NAME and its whole process tree')
    ap.add_argument('--progress-log', action='append', default=[],
                    help='a log the job writes besides stdout (route.py: freerouting<N>.log); its growth counts as '
                         'activity and its Freerouting lines give the progress. Repeatable')
    ap.add_argument('--env', action='append', default=[], help='K=V for the job (e.g. ROUTE_STAGE=4). Repeatable')
    a = ap.parse_args(argv); a.cmd = cmd
    if a.status: status_table(a.runs); return 0
    if a.stop: stop(a); return 0
    if not a.name or not cmd: ap.error('--name and a command after -- are required')
    if a.detach:
        why = busy(a)
        if why: print(f'refused: {why}'); return 3
        pid = detach(sys.argv[1:])
        print(json.dumps({'watchdog_pid': pid, 'status': os.path.join(a.runs, a.name, 'status.json')})); return 0
    return watch(a)


if __name__ == '__main__':
    sys.exit(main())
