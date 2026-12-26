"""Helpers for flows in .verify/flows/. Run a flow with: verify.py run <flow>

    from lib import Flow, creds, query
    with Flow("create-note", "Create a note", tests="A saved note appears in the list") as f:
        btn = f.goto("/notes", marker="role=button[name='New note']")
        f.step("Open the note list", img=f.shot("list", btn))

One line per step: `step 3 OK ...`. A missing ready marker stops the flow.
Exit codes: 0 OK, 1 FAIL (journey stopped), 3 FINDINGS (journey finished, product bugs recorded).
"""
import datetime as dt
import fcntl
import json
import os
import re
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

import verify as core

try:
    P = core.Project()
except core.VerifyError as e:
    sys.exit(f"step 0 FAIL: {e}")
BASE_URL = P.app.get("base_url", "").rstrip("/")
VARS = P.vars
RUN_ID = os.environ.get("VERIFY_RUN_ID") or dt.datetime.now().strftime("%Y%m%d-%H%M%S")


class StepFail(Exception):
    pass


def creds(prefix):
    """(username, password) of a test account. Never print, log or store the password."""
    c = P.credentials()
    pair = c.get(f"{prefix}_USERNAME", ""), c.get(f"{prefix}_PASSWORD", "")
    if not all(pair):
        raise StepFail(f"credentials {prefix} are empty in {P.creds_file}")
    return pair


def query(q, store=None):
    """Read-only query on a store from config.toml; list of dict rows."""
    return core.run_query(P, q, store)


def now():
    return dt.datetime.now(dt.timezone.utc)


def wait_mail(to, since, subject=".", timeout=60):
    """Newest Mailpit message to `to` received after `since` (from now()); None on timeout.
    Needs vars.mailpit_url in config.toml."""
    base = VARS["mailpit_url"].rstrip("/")

    def get(path):
        with urllib.request.urlopen(base + path, timeout=10) as r:
            return json.load(r)
    end = time.time() + timeout
    while time.time() < end:
        q = urllib.parse.quote(f'to:"{to}"')
        for m in get(f"/api/v1/search?query={q}&limit=10").get("messages", []):
            created = dt.datetime.fromisoformat(m["Created"].replace("Z", "+00:00"))
            if created >= since and re.search(subject, m.get("Subject", ""), re.I):
                return get(f"/api/v1/message/{m['ID']}")
        time.sleep(1)
    return None


class Result:
    """Outcome of f.run() or f.http(). `evidence` goes straight into f.step(code=...)."""

    def __init__(self, status, text, evidence, stderr=""):
        self.status, self.text, self.evidence, self.stderr = status, text, evidence, stderr

    def json(self):
        return json.loads(self.text)


class Flow:
    def __init__(self, name, title=None, tests="", data="", web=None, needs_disposable=False):
        """tests: the expected behavior. data: account/records used. needs_disposable: refuse to run
        on a profile that holds the user's own data (use it for journeys that cannot undo a change)."""
        self.name, self.title, self.tests, self.data = name, title or name, tests, data
        self.web = P.surface == "web" if web is None else web
        if needs_disposable and not P.disposable:
            sys.exit(f"step 0 FAIL: {name} needs a disposable profile, running on '{P.profile}'")
        if (P.services or self.web and core.uses_cdp(P)) and not P.state:
            sys.exit("step 0 FAIL: nothing launched; run: verify.py launch")
        self.dir = P.evidence / RUN_ID / name
        (self.dir / "img").mkdir(parents=True, exist_ok=True)
        self.n = self.n_shot = 0
        self.steps, self.console_errors = [], []
        self.started = now()
        self.page = self.context = self._pw = self._lock = None

    # -- lifecycle -----------------------------------------------------------------------------
    def __enter__(self):
        P.run_dir.mkdir(parents=True, exist_ok=True)
        self._lock = open(P.run_dir / "flow.lock", "w")
        try:  # one flow at a time: two logins on one account can end each other's session
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit("step 0 FAIL: another flow is running on this instance")
        if self.web:
            try:
                self._open_browser()
            except BaseException:
                if self._pw:
                    self._pw.stop()
                raise
        print(f"flow {self.name} run={RUN_ID} profile={P.profile} evidence={self.dir}", flush=True)
        return self

    def _open_browser(self):
        from playwright.sync_api import sync_playwright
        b, self._pw = P.browser, sync_playwright().start()
        if core.uses_cdp(P):
            url = core.cdp_url(P)
            if not url or not core.is_ours(P.state.get("browser")):
                self._pw.stop()
                sys.exit("step 0 FAIL: our browser is not running; run: verify.py launch")
            browser = self._pw.chromium.connect_over_cdp(url)
        else:
            headless = bool(b.get("headless") or os.environ.get("VERIFY_HEADLESS"))
            browser = getattr(self._pw, b.get("engine", "chromium")).launch(headless=headless)
        # Fresh context: no cookies or storage from earlier runs.
        opts = {"viewport": {"width": b.get("width", 1366), "height": b.get("height", 800)}}
        opts.update({k: b[k] for k in ("locale", "timezone_id") if k in b})
        self.context = browser.new_context(**opts)
        self.page = self.context.new_page()
        self.page.on("console", lambda m: self.console_errors.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: self.console_errors.append(str(e)))

    def __exit__(self, kind, exc, tb):
        if kind and not issubclass(kind, Exception):  # Ctrl-C, sys.exit
            self._close()
            return False
        if kind:
            msg = str(exc) if kind in (StepFail, core.VerifyError) else f"{kind.__name__}: {str(exc).splitlines()[0] if str(exc) else ''}"
            img = None
            if self.page:
                try:
                    img = self.shot("fail")
                    msg += f" (url={self.page.url})"
                except Exception:
                    pass
            if kind not in (StepFail, core.VerifyError):  # Playwright errors can quote typed values
                print(P.redact("".join(traceback.format_exception(kind, exc, tb))), file=sys.stderr)
            self.step("Flow stopped", "FAIL", msg, note=msg, **({"img": img} if img else {}))
        self._close()
        if self.console_errors:
            print(f"flow {self.name} console errors: {len(self.console_errors)} (in steps.partial.json)")
        bad = sum(s["result"] != "OK" for s in self.steps)
        outcome, code = ("FAIL", 1) if kind else (f"FINDINGS {bad}", 3) if bad else ("OK", 0)
        print(f"flow {self.name} {outcome} evidence={self.dir}", flush=True)
        if code:
            sys.exit(code)
        return False

    def _close(self):
        self.save()
        try:
            if self.context:
                self.context.close()
        finally:
            if self._pw:
                self._pw.stop()  # only disconnects from a CDP browser; cleanup stops it
            self._lock.close()

    def save(self):
        doc = {"flow": self.name, "title": self.title, "tests": self.tests, "data": self.data, "run_id": RUN_ID,
               "profile": P.profile, "revisions": P.revisions(), "started_at": self.started.isoformat(),
               "steps": self.steps, "console_errors": self.console_errors[:50]}
        (self.dir / "steps.partial.json").write_text(P.redact(json.dumps(doc, indent=2, ensure_ascii=False, default=str)))

    # -- steps ---------------------------------------------------------------------------------
    def step(self, text, result="OK", detail="", **extra):
        """Record and print one step. extra: img, caption, note, code=[{lang, src}], rows=[{...}].
        result="FAIL" records a product bug and lets the journey go on (FINDINGS)."""
        self.n += 1
        self.steps.append({"text": text, "result": result, **extra})
        print(P.redact(f"step {self.n} {result} {detail or text}"), flush=True)
        self.save()

    def fail(self, msg):
        raise StepFail(msg)

    def expect(self, ok, msg):
        if not ok:
            raise StepFail(msg)

    # -- web -----------------------------------------------------------------------------------
    def marker(self, target, timeout=20):
        """The visible element for a selector or Locator; stops the flow when it is missing."""
        loc = (self.page.locator(target) if isinstance(target, str) else target).first
        try:
            loc.wait_for(state="visible", timeout=timeout * 1000)
        except Exception as e:
            raise StepFail(f'marker "{target}" missing: {str(e).splitlines()[0]}')
        return loc

    def goto(self, path, marker):
        """Open a route. app.route_prefix (e.g. "/#") covers hash routers."""
        self.page.goto(BASE_URL + P.app.get("route_prefix", "") + path)
        return self.marker(marker)

    def shot(self, slug, highlight=None):
        """Screenshot with a red box around the element that is acted on. Password fields are masked."""
        self.n_shot += 1
        rel = f"img/{self.n_shot:02d}-{slug}.png"
        el = highlight.element_handle() if highlight is not None else None
        if el:
            el.scroll_into_view_if_needed()
            last = None
            for _ in range(20):  # smooth scrolling and late layout shifts: wait until the box is stable
                self.page.wait_for_timeout(100)
                box = el.bounding_box()
                if box == last:
                    break
                last = box
            el.evaluate("""e => {
                const r = e.getBoundingClientRect(), b = e.ownerDocument.createElement('div');
                b.id = '__verify_box';
                Object.assign(b.style, {position: 'fixed', left: '0', top: '0', width: (r.width + 8) + 'px',
                  height: (r.height + 8) + 'px', border: '3px solid red', borderRadius: '4px', margin: '0',
                  zIndex: 2147483647, pointerEvents: 'none', boxSizing: 'border-box'});
                // An open <dialog> is above the page: the box must be inside it. Then correct the offset,
                // because a transformed parent shifts position: fixed.
                (e.closest('dialog[open]') || e.ownerDocument.body).appendChild(b);
                const o = b.getBoundingClientRect();
                b.style.left = (r.left - 4 - o.left) + 'px'; b.style.top = (r.top - 4 - o.top) + 'px'; }""")
        try:
            self.page.screenshot(path=str(self.dir / rel), mask=[self.page.locator("input[type=password]")],
                                 mask_color="#8c959f")
        finally:
            if el:
                el.evaluate("e => e.ownerDocument.getElementById('__verify_box')?.remove()")
        return rel

    # -- CLI and API ---------------------------------------------------------------------------
    def run(self, cmd, stdin=None, timeout=60, cwd=None, env=None):
        """Run a CLI command (list, or a shell string). Result.status = exit code."""
        try:
            r = subprocess.run(cmd, shell=isinstance(cmd, str), input=stdin, capture_output=True, text=True,
                               timeout=timeout, cwd=cwd or P.root, env={**os.environ, **(env or {})})
        except subprocess.TimeoutExpired:
            raise StepFail(f"command timed out after {timeout}s: {cmd}")
        shown = cmd if isinstance(cmd, str) else " ".join(cmd)
        src = f"$ {shown}\n{r.stdout.rstrip()}" + (f"\n[stderr]\n{r.stderr.rstrip()}" if r.stderr.strip() else "")
        return Result(r.returncode, r.stdout, [{"lang": "console", "src": f"{src}\n[exit {r.returncode}]"}], r.stderr)

    def http(self, method, path, body=None, headers=None, timeout=30):
        """HTTP request, for an API surface. On a web surface never use it in place of a UI step."""
        url = path if "://" in path else BASE_URL + path
        headers = dict(headers or {})
        data = body.encode() if isinstance(body, str) else body
        if body is not None and not isinstance(body, (str, bytes)):
            data = json.dumps(body).encode()
            headers.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, text = r.status, r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read().decode(errors="replace")
        except OSError as e:
            raise StepFail(f"{method} {url}: {e}")
        hide = re.compile("authorization|cookie|token|key", re.I)
        shown = "".join(f"\n{k}: {'<redacted>' if hide.search(k) else v}" for k, v in headers.items())
        return Result(status, text, [{"lang": "http", "src": f"{method.upper()} {url}{shown}\n\n-> {status}\n{text[:1500]}"}])


class Tui:
    """An interactive terminal app in its own tmux server, separate from the user's tmux.

        with Tui("./notes-tui") as t:
            t.marker("New note"); t.keys("n"); t.type("Title"); t.keys("Enter")
    """

    def __init__(self, cmd, width=120, height=36, cwd=None):
        self.sock = f"verify-{P.name}-{os.getpid()}"
        self.new = ["new-session", "-d", "-s", "t", "-x", str(width), "-y", str(height), "-c", str(cwd or P.root), cmd]

    def _tmux(self, *a):
        return subprocess.run(["tmux", "-L", self.sock, "-f", "/dev/null", *a], capture_output=True, text=True)

    def __enter__(self):
        r = self._tmux(*self.new)
        if r.returncode:
            raise StepFail(f"tmux: {r.stderr.strip()}")
        self._tmux("set-option", "-t", "t", "remain-on-exit", "on")
        return self

    def __exit__(self, *a):
        sock = self._tmux("display-message", "-p", "#{socket_path}").stdout.strip()
        self._tmux("kill-server")
        if sock.endswith(self.sock) and os.path.exists(sock):
            os.unlink(sock)  # tmux leaves its socket file behind

    def keys(self, *names):
        self._tmux("send-keys", "-t", "t", *names)

    def type(self, text):
        self._tmux("send-keys", "-t", "t", "-l", "--", text)

    def screen(self):
        return self._tmux("capture-pane", "-p", "-t", "t").stdout.rstrip()

    def marker(self, text, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            s = self.screen()
            if text in s:
                return s
            time.sleep(0.2)
        raise StepFail(f'marker "{text}" missing; screen was:\n{self.screen()}')

    def evidence(self):
        return [{"lang": "console", "src": self.screen()}]
