# Troubleshooting log (raw)

A running record of real problems hit while building LoanTrack, written when
they happened. The three incidents written up in the README are selected from
this log; nothing here is reconstructed after the fact.

---

## 2026-11-28 · M1 · Evidence file truncated by `curl -o /dev/stdout`

**Symptom:** After running the endpoint test script with its output redirected
to `03-endpoints-validation.txt`, the file contained only the last two
commands' output, preceded by a long run of padding bytes. All earlier output
was gone.

**Cause:** Each `curl` was invoked with `-o /dev/stdout` while the script's
stdout was redirected to a regular file. On Linux, opening `/dev/stdout`
reopens the underlying file (via `/proc/self/fd/1`) with its own file offset,
and curl opens it for writing with truncation. Each curl call therefore
truncated the capture file and wrote at offset 0, while the shell kept writing
at its own, larger offset. That produced the gap.

**Fix:** Removed `-o /dev/stdout` (curl writes to stdout by default). Re-ran the
test and documented in the evidence file that the first run had already
inserted loan id 7.

**Lesson:** Never reopen `/dev/stdout` or `/dev/stderr` by path when output may
be redirected to a file; use the inherited file descriptor.

---

## 2026-11-28 · M1 · "Restarted" backend was actually the old process (orphaned uvicorn)

**Symptom:** After changing pool configuration, I "restarted" the backend.
`/readyz` returned 200 and the new PID looked plausible (14066), but the new
setting had no effect. The new process's log showed:
`ERROR: [Errno 98] error while attempting to bind on address ('127.0.0.1', 8000): address already in use`.

**Investigation:**
```
$ ps -eo pid,ppid,cmd | grep uvicorn
14066  2638 .../python3 .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
$ ps -o pid,cmd -p 2638
2638 /init
```
The old uvicorn was still alive and had been re-parented to `/init`.

**Root cause:** The backend was launched with `cd backend && nohup uvicorn ... &`.
Backgrounding an `&&` list runs it in a **subshell**, so `$!` (14064) was the
subshell, and uvicorn was its child (14066). `pgrep -f 'uvicorn app.main:app'`
also matched the subshell because its command line contained the script text.
`kill 14064` killed only the wrapper; uvicorn was orphaned and kept serving the
port with the old code, so the new instance failed to bind and exited, and
health checks kept passing against the stale process.

**Fix:** Killed PID 14066, then launched with `cd` as a separate command,
recorded `$!` directly (now the uvicorn PID), and used `pgrep -x uvicorn`
(exact process name) for checks. Added correction notes to evidence files 02
and 06, which had printed the wrapper PID.

**Lesson:** A passing health check proves that *something* is serving, not that
the version you just deployed is. Verify process identity (PID or start time),
and in production, the version reported by the app itself (`X-App-Version`).
This is the same reason Kubernetes tracks rollouts by ReplicaSet and pod
template hash rather than by "the port answers".
