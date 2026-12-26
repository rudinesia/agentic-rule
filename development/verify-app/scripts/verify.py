#!/usr/bin/env python3
"""Generic verification engine. Knows nothing about your app: everything app-specific lives in
<repo>/.verify/ (config.toml, features/, flows/). Python >= 3.11, stdlib only, Linux/macOS/WSL.

  verify.py init                       create .verify/ from the templates (never overwrites)
  verify.py setup [--install-browser]  once per machine: venv + Playwright, credentials file
  verify.py prepare [--profile P] [--force]   build the disposable data of a profile
  verify.py launch  [--profile P]      start (or reuse) services + our own browser
  verify.py doctor                     read-only health check, exit 1 on any FAIL
  verify.py run <flow> [args...]       run .verify/flows/<flow>.py
  verify.py query [--store S] "..."    read-only query on a data store
  verify.py report --run ID --out DIR  collect a run's evidence into DIR/steps.json, then render
  verify.py report DIR                 render DIR/steps.json to HTML (+ PDF when Chrome exists)
  verify.py lint                       check the feature map
  verify.py cleanup                    stop only what launch started; evidence is kept
"""
import sys

if sys.version_info < (3, 11):
    sys.exit("verify FAIL: Python >= 3.11 is required (found %d.%d)" % sys.version_info[:2])

import argparse
import csv
import glob
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
TEMPLATES = ENGINE.parent / "templates"
SECRET_KEY = re.compile(r"PASS|SECRET|TOKEN|KEY|PIN$|OTP", re.I)
READ_ONLY_SQL = {"SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN", "WITH"}


sys.modules["verify"] = sys.modules[__name__]  # report.py and lib.py import this same module, also when it is __main__


class VerifyError(Exception):
    pass


# -- project + config --------------------------------------------------------------------------
def find_root():
    start = Path(os.environ.get("VERIFY_PROJECT") or os.getcwd()).resolve()
    for d in (start, *start.parents):
        if (d / ".verify/config.toml").is_file():
            return d
    raise VerifyError(f"no .verify/config.toml in {start} or its parents; run: verify.py init")


def _expand(node, variables):
    if isinstance(node, str):
        def sub(m):
            if m[1] not in variables:
                raise VerifyError(f"config: unknown variable ${{v.{m[1]}}}")
            return str(variables[m[1]])
        for _ in range(5):  # variables may use other variables
            new = re.sub(r"\$\{v\.(\w+)\}", sub, node)
            if new == node:
                break
            node = new
        return node
    if isinstance(node, list):
        return [_expand(x, variables) for x in node]
    if isinstance(node, dict):
        return {k: _expand(x, variables) for k, x in node.items()}
    return node


class Project:
    """Config of one repo for one profile, plus the machine paths that belong to it."""

    def __init__(self, profile=None):
        self.root = find_root()
        self.dir = self.root / ".verify"
        try:
            raw = tomllib.loads((self.dir / "config.toml").read_text())
        except tomllib.TOMLDecodeError as e:
            raise VerifyError(f"config.toml: {e}")
        self.name = raw.get("app", {}).get("name", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", self.name):
            raise VerifyError("config: app.name must be a lowercase slug (a-z, 0-9, -)")
        home, env = Path.home(), os.environ.get
        self.run_dir = Path(env("VERIFY_RUN_DIR") or home / ".cache/verify" / self.name / "run")
        self.evidence = Path(env("VERIFY_EVIDENCE") or home / "verify-evidence" / self.name)
        self.creds_file = Path(env("VERIFY_CREDS") or home / ".config/verify" / self.name / "credentials.env")
        self.venv = Path(env("VERIFY_VENV") or home / ".cache/verify/venv")
        self.state = self._load_state()
        profiles = raw.get("profiles") or {"default": {}}
        self.profile = profile or self.state.get("profile") or raw["app"].get("default_profile") or next(iter(profiles))
        if self.profile not in profiles:
            raise VerifyError(f"config: unknown profile '{self.profile}' (have: {', '.join(profiles)})")
        prof = profiles[self.profile]
        self.vars = {**raw.get("vars", {}), **prof.get("vars", {})}
        cfg = _expand({k: v for k, v in raw.items() if k not in ("vars", "profiles")}, self.vars)
        self.app = cfg["app"]
        self.surface = self.app.get("surface", "web")
        self.disposable = bool(prof.get("disposable", False))
        self.data_target = _expand(prof.get("data_target", ""), self.vars)
        self.protected = cfg.get("guard", {}).get("protected", [])
        self.browser = cfg.get("browser", {})
        self.stores = cfg.get("stores", {})
        self.accounts = cfg.get("accounts", {}).get("required", [])
        self.services, self.checks, self.prepare = (
            [x for x in cfg.get(k, []) if self.profile in x.get("profiles", [self.profile])]
            for k in ("service", "check", "prepare"))
        self._validate()

    def _validate(self):
        if self.surface == "web" and not self.app.get("base_url"):
            raise VerifyError("config: app.base_url is required for surface 'web'")
        for s in self.services:
            name = s.get("name")
            if not name:
                raise VerifyError("config: every [[service]] needs a name")
            if not any(s.get(k) for k in ("ready_http", "ready_cmd", "ready_port")):
                raise VerifyError(f"config: service '{name}' needs ready_http, ready_cmd or ready_port")
            if s.get("mode", "process") not in ("process", "command"):
                raise VerifyError(f"config: service '{name}' mode must be process or command")
            if s.get("mode") == "command" and s.get("start") and not s.get("stop"):
                raise VerifyError(f"config: service '{name}' (mode command) needs a stop command")

    def _load_state(self):
        try:
            return json.loads((self.run_dir / "state.json").read_text())
        except FileNotFoundError:
            return {}

    def save_state(self):
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "state.json").write_text(json.dumps(self.state, indent=2))

    def cwd(self, item):
        return self.root / item.get("cwd", ".")

    @property
    def python(self):
        return self.venv / "bin/python"

    def credentials(self):
        out = {}
        if self.creds_file.is_file():
            for line in self.creds_file.read_text().splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip()
        return out

    def redact(self, text):
        """Replace every secret value from the credentials file. Used on all output and evidence."""
        for k, v in self.credentials().items():
            if SECRET_KEY.search(k) and len(v) >= 4:
                text = text.replace(v, "<redacted>")
        return text

    def revisions(self):
        out = {}
        for repo in self.app.get("repos", ["."]):
            def git(*a):
                r = subprocess.run(["git", "-C", str(self.root / repo), *a], capture_output=True, text=True)
                return r.stdout.strip() if r.returncode == 0 else ""
            rev = git("rev-parse", "--short", "HEAD")
            if rev:
                dirty = len(git("status", "--short").splitlines())
                out[repo] = f"{git('rev-parse', '--abbrev-ref', 'HEAD')}@{rev}" + (f" +{dirty} changed" if dirty else "")
        return out


# -- processes ---------------------------------------------------------------------------------
def proc_identity(pid):
    """Something that differs when a pid was recycled, or None when the process is gone."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if stat[0] == "Z":
            return None
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip() + ":" + stat[19]
    except (FileNotFoundError, ProcessLookupError):
        if Path("/proc/self/stat").exists():
            return None
    r = subprocess.run(["ps", "-o", "stat=,lstart=", "-p", str(pid)], capture_output=True, text=True,
                       env={**os.environ, "LC_ALL": "C"})  # macOS
    stat, _, started = r.stdout.strip().partition(" ")
    return started.strip() if started and not stat.startswith("Z") else None


def is_ours(rec):
    return bool(rec) and proc_identity(rec["pid"]) == rec["identity"]


def spawn(cmd, cwd, env, log):
    """Start in its own session, so cleanup can stop the whole process group."""
    with open(log, "ab") as out:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True, shell=isinstance(cmd, str))
    return p, {"pid": p.pid, "identity": proc_identity(p.pid), "log": str(log)}


def group_alive(pgid):
    if Path("/proc/self/stat").exists():  # killpg(0) also counts zombies; read the real states
        for f in glob.glob("/proc/[0-9]*/stat"):
            try:
                stat = Path(f).read_text().rsplit(")", 1)[1].split()
            except OSError:
                continue
            if stat[2] == str(pgid) and stat[0] != "Z":
                return True
        return False
    try:
        os.killpg(pgid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def stop_group(rec):
    for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 3)):
        try:
            os.killpg(rec["pid"], sig)
        except ProcessLookupError:
            return
        end = time.time() + wait
        while time.time() < end:
            if not group_alive(rec["pid"]):
                return
            time.sleep(0.2)


# -- checks ------------------------------------------------------------------------------------
def http_status(url, timeout=4):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    try:
        with opener.open(url, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (OSError, ValueError):
        return 0


def port_open(port):
    for family, addr in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as s:
                s.settimeout(1)
                if s.connect_ex((addr, int(port))) == 0:
                    return True
        except OSError:
            pass
    return False


def shell(p, cmd, item, extra_env=None, stdin=None, timeout=60):
    try:
        return subprocess.run(cmd, shell=True, cwd=p.cwd(item), input=stdin, capture_output=True, text=True,
                              timeout=timeout, env={**os.environ, **item.get("env", {}), **(extra_env or {})})
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"timeout after {timeout}s")


def ready(p, s):
    """(is ready, what was seen). All ready_* keys that are set must hold."""
    seen = []
    if s.get("ready_port"):
        if not port_open(s["ready_port"]):
            return False, f"port {s['ready_port']} closed"
        seen.append(f"port {s['ready_port']} open")
    if s.get("ready_http"):
        code, want = http_status(s["ready_http"]), s.get("ready_status", [200])
        if code not in want:
            return False, f"{s['ready_http']} answered {code or 'nothing'}, want {want}"
        seen.append(f"{s['ready_http']} {code}")
    if s.get("ready_cmd"):
        r = shell(p, s["ready_cmd"], s, timeout=20)
        if r.returncode or not re.search(s.get("ready_match", ""), r.stdout):
            return False, f"ready_cmd exit {r.returncode}"
        seen.append("ready_cmd ok")
    return True, ", ".join(seen)


# -- browser -----------------------------------------------------------------------------------
def find_chrome():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    home = str(Path.home())
    patterns = [
        home + "/.cache/puppeteer/chrome/*/chrome-*/chrome",
        home + "/.cache/puppeteer/chrome/*/chrome-*/*.app/Contents/MacOS/*",
        home + "/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
        home + "/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for pat in patterns:  # a separate test build first, the system browser last
        hits = [h for h in glob.glob(pat) if os.access(h, os.X_OK)]
        if hits:
            return max(hits, key=lambda h: [int(n) for n in re.findall(r"\d+", h)])
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def uses_cdp(p):
    return p.surface == "web" and p.browser.get("mode", "cdp") == "cdp"


def cdp_url(p):
    """CDP endpoint of OUR browser. Chrome picks a free port and writes it into our profile dir."""
    try:
        port = (p.run_dir / "chrome-profile/DevToolsActivePort").read_text().split()[0]
    except (FileNotFoundError, IndexError):
        return None
    url = f"http://127.0.0.1:{port}"
    return url if http_status(url + "/json/version") == 200 else None


def launch_browser(p):
    if is_ours(p.state.get("browser")) and cdp_url(p):
        return say("launch", "OK", f"browser already running, {cdp_url(p)}")
    chrome = find_chrome()
    if not chrome:
        raise VerifyError("no Chrome/Chromium; run: verify.py setup --install-browser, or set CHROME=/path")
    profile = p.run_dir / "chrome-profile"
    (profile / "DevToolsActivePort").unlink(missing_ok=True)
    cmd = [chrome, f"--user-data-dir={profile}", "--remote-debugging-port=0", "--no-first-run",
           "--no-default-browser-check", "--password-store=basic", "--window-size=1440,900",
           "--disable-features=Translate,PasswordLeakDetection", *p.browser.get("args", [])]
    if p.browser.get("headless") or os.environ.get("VERIFY_HEADLESS"):
        cmd.append("--headless=new")
    proc, rec = spawn([*cmd, "about:blank"], p.root, None, p.run_dir / "browser.log")
    p.state["browser"] = rec
    p.save_state()
    for _ in range(60):
        if cdp_url(p):
            return say("launch", "OK", f"browser pid {rec['pid']}, {cdp_url(p)} ({chrome})")
        if proc.poll() is not None:
            break
        time.sleep(0.5)
    raise VerifyError(f"browser did not open its debug port; see {rec['log']}")


# -- commands ----------------------------------------------------------------------------------
def say(cmd, level, text):
    print(f"{cmd} {level:<4} {text}", flush=True)


def tail(path, n=8):
    try:
        return "\n".join("    | " + l for l in Path(path).read_text(errors="replace").splitlines()[-n:])
    except FileNotFoundError:
        return ""


def cmd_init(a):
    root = Path(os.environ.get("VERIFY_PROJECT") or os.getcwd()).resolve()
    dest = root / ".verify"
    slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "app"
    for src in sorted(TEMPLATES.rglob("*")):
        if src.is_dir() or "__pycache__" in src.parts:
            continue
        out = dest / src.relative_to(TEMPLATES)
        if out.exists():
            say("init", "SKIP", f"{out.relative_to(root)} exists")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(src.read_text().replace("__APP__", slug))
        say("init", "OK", str(out.relative_to(root)))
    print("init DONE fill in .verify/config.toml next")


def cmd_setup(a):
    p = Project()
    if p.surface == "web":
        if not p.python.exists():
            subprocess.run([sys.executable, "-m", "venv", str(p.venv)], check=True)
        subprocess.run([str(p.python), "-m", "pip", "install", "-q", "--upgrade", "playwright"], check=True)
        say("setup", "OK", f"playwright in {p.venv}")
        engine = p.browser.get("engine", "chromium")
        if a.install_browser:
            subprocess.run([str(p.python), "-m", "playwright", "install", engine], check=True)
        if uses_cdp(p):
            chrome = find_chrome()
            say("setup", "OK" if chrome else "FAIL", f"browser {chrome or 'missing: rerun with --install-browser'}")
    keys = [f"{x}_{y}" for x in p.accounts for y in ("USERNAME", "PASSWORD")]
    if keys and not p.creds_file.exists():
        p.creds_file.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p.creds_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write("".join(k + "=\n" for k in keys))
        say("setup", "OK", f"created {p.creds_file} (chmod 600)")
    have = p.credentials()
    for k in keys:
        say("setup", "OK" if have.get(k) else "TODO", f"credential {k} {'set' if have.get(k) else 'EMPTY: the user fills it in ' + str(p.creds_file)}")
    print("setup DONE")


def guard_disposable(p):
    if not p.disposable:
        raise VerifyError(f"profile '{p.profile}' is not disposable; prepare only runs on a disposable profile")
    if not p.data_target:
        raise VerifyError(f"profile '{p.profile}' has no data_target; name the data it may destroy")
    if p.data_target in p.protected:
        raise VerifyError(f"data_target '{p.data_target}' is in guard.protected; refusing")


def cmd_prepare(a):
    p = Project(a.profile)
    guard_disposable(p)
    for s in p.prepare:
        if s.get("skip_if") and not a.force and shell(p, s["skip_if"], s).returncode == 0:
            say("prepare", "SKIP", f"{s['name']} (already done; --force repeats it)")
            continue
        t = time.time()
        r = shell(p, s["cmd"], s, {"VERIFY_DATA_TARGET": p.data_target}, timeout=s.get("timeout", 1800))
        if r.returncode:
            raise VerifyError(p.redact(f"prepare step '{s['name']}' exit {r.returncode}\n{(r.stderr or r.stdout)[-1500:]}"))
        say("prepare", "OK", f"{s['name']} ({time.time() - t:.0f}s)")
    print(f"prepare READY {p.data_target}")


def cmd_launch(a):
    p = Project(a.profile)
    if p.state:
        if p.state["root"] != str(p.root):
            raise VerifyError(f"'{p.name}' is already launched from {p.state['root']}; clean up there, or use another app.name")
        if p.state["profile"] != p.profile:
            raise VerifyError(f"running with profile '{p.state['profile']}'; run cleanup before launching '{p.profile}'")
    if p.disposable:
        guard_disposable(p)
    p.state.update(root=str(p.root), profile=p.profile)
    recs = p.state.setdefault("services", {})
    p.save_state()
    for s in p.services:
        launch_service(p, s, recs)
    if uses_cdp(p):
        launch_browser(p)
    print(f"launch READY profile={p.profile} evidence={p.evidence}")


def launch_service(p, s, recs):
    name, rec = s["name"], recs.get(s["name"])
    ok, seen = ready(p, s)
    started_by_us = rec and rec["owner"] == "verify"
    if ok and started_by_us:
        if rec["mode"] == "process" and not is_ours(rec):
            raise VerifyError(f"{name}: our process is gone but something else answers; run cleanup, then look at it")
        return say("launch", "OK", f"{name} already running (ours)")
    if ok:
        if not s.get("reuse", False):
            raise VerifyError(f"{name}: already served by something this run did not start ({seen}). "
                              "Use another port, or set reuse = true if sharing it is safe")
        recs[name] = {"owner": "user"}
        p.save_state()
        return say("launch", "OK", f"{name} reused, not ours ({seen})")
    if not s.get("start"):
        raise VerifyError(f"{name} is down: {seen}. {s.get('hint', 'Ask the user to start it')}")
    if started_by_us and rec["mode"] == "process" and is_ours(rec):
        raise VerifyError(f"{name}: our process runs but is not ready ({seen}); see {rec['log']}\n{tail(rec['log'])}")
    if s.get("port") and port_open(s["port"]):
        raise VerifyError(f"{name}: port {s['port']} is taken by something this run did not start")
    mode, log = s.get("mode", "process"), p.run_dir / f"{name}.log"
    env = {**os.environ, **{k: str(v) for k, v in s.get("env", {}).items()}}
    proc = None
    if mode == "process":
        proc, rec = spawn(s["start"], p.cwd(s), env, log)
        recs[name] = {**rec, "owner": "verify", "mode": mode}
        p.save_state()
    else:  # recorded before it runs: a half-finished start still gets its stop command
        recs[name] = {"owner": "verify", "mode": mode, "stop": s["stop"], "cwd": str(p.cwd(s)), "log": str(log)}
        p.save_state()
        with open(log, "ab") as out:
            r = subprocess.run(s["start"], shell=True, cwd=p.cwd(s), env=env, stdin=subprocess.DEVNULL,
                               stdout=out, stderr=subprocess.STDOUT)
        if r.returncode:
            raise VerifyError(f"{name}: start exit {r.returncode}; see {log}\n{tail(log)}")
    end = time.time() + s.get("timeout", 60)
    while time.time() < end:
        if proc and proc.poll() is not None:
            raise VerifyError(f"{name}: process exited with {proc.returncode}; see {log}\n{tail(log)}")
        ok, seen = ready(p, s)
        if ok:
            return say("launch", "OK", f"{name} started ({seen})")
        time.sleep(0.5)
    raise VerifyError(f"{name}: not ready after {s.get('timeout', 60)}s: {seen}; see {log}\n{tail(log)}")


def cmd_doctor(a):
    p = Project()
    fails = 0

    def report(ok, text, level="FAIL"):
        nonlocal fails
        fails += (not ok and level == "FAIL")
        say("doctor", "OK" if ok else level, p.redact(text))

    print(f"doctor INFO profile={p.profile} disposable={str(p.disposable).lower()} data={p.data_target or '-'}")
    for repo, rev in p.revisions().items():
        print(f"doctor INFO {repo} {rev}")
    needs_launch = bool(p.services) or uses_cdp(p)
    if needs_launch and not p.state:
        report(False, "nothing launched yet (verify.py launch)")
    elif p.state and p.state["root"] != str(p.root):
        report(False, f"the running instance belongs to {p.state['root']}")
    for s in p.services:
        rec = p.state.get("services", {}).get(s["name"])
        ok, seen = ready(p, s)
        owner = {"verify": "ours", "user": "reused"}.get((rec or {}).get("owner"), "not launched by us")
        if rec and rec["owner"] == "verify" and rec["mode"] == "process" and not is_ours(rec):
            ok, seen = False, "our process is gone" + (", something else answers" if ok else "")
        report(ok and bool(rec), f"{s['name']} [{owner}] {seen}")
    if uses_cdp(p):
        url = cdp_url(p)
        report(is_ours(p.state.get("browser")) and bool(url), f"browser {url or 'down'}")
    if p.surface == "web":
        report(p.python.exists(), f"venv {p.venv}")
    have = p.credentials()
    if p.accounts:
        for x in p.accounts:
            report(all(have.get(f"{x}_{y}") for y in ("USERNAME", "PASSWORD")), f"credentials {x}")
        if p.creds_file.exists():
            report(not p.creds_file.stat().st_mode & 0o077, f"{p.creds_file} private (chmod 600)")
    cred_env = {f"CRED_{k}": v for k, v in have.items()}
    for c in p.checks:
        r = shell(p, c["cmd"], c, cred_env, timeout=c.get("timeout", 30))
        ok = r.returncode == 0 and bool(re.search(c.get("expect", ""), r.stdout))
        got = " ".join((r.stdout or r.stderr).split())[:160]
        report(ok, c["name"] + ("" if ok else f": got '{got}'" + (f". {c['hint']}" if c.get("hint") else "")),
               c.get("level", "fail").upper())
    print(f"doctor RESULT {'healthy' if not fails else f'unhealthy ({fails} FAIL)'}")
    return 1 if fails else 0


def cmd_run(a):
    p = Project()
    script = p.dir / "flows" / (a.flow.removesuffix(".py") + ".py")
    if not script.is_file():
        have = sorted(f.stem for f in (p.dir / "flows").glob("*.py") if f.stem != "ui")
        raise VerifyError(f"no flow {script.name} (have: {', '.join(have) or 'none'})")
    py = str(p.python) if p.python.exists() else sys.executable
    if p.surface == "web" and not p.python.exists():
        raise VerifyError("venv missing; run: verify.py setup")
    env = {**os.environ, "VERIFY_PROJECT": str(p.root), "PYTHONPATH": str(ENGINE)}
    return subprocess.run([py, "-B", str(script), *a.args], env=env).returncode


def check_query(store, q):
    """A guard against mistakes, not a sandbox: also give the store a read-only session or user."""
    q = q.strip().rstrip(";").strip()
    if not q:
        raise VerifyError("empty query")
    if store.get("kind", "sql") == "sql":
        first = re.split(r"[\s(]", q, maxsplit=1)[0].upper()
        if first not in READ_ONLY_SQL:
            raise VerifyError(f"read-only store, refused: {first}")
        if ";" in q or re.search(r"\\(?![_%])", q):
            raise VerifyError("refused: one statement only, without ';' or backslash commands")
        if re.search(r"\bINTO\s+(OUTFILE|DUMPFILE)\b", q, re.I):
            raise VerifyError("refused: INTO OUTFILE/DUMPFILE writes a file")
    elif "\n" in q or not any(re.fullmatch(rx, q) for rx in store.get("allow", [])):
        raise VerifyError("refused: the query matches no pattern in this store's allow list")
    return q


def run_query(p, q, name=None):
    """Read-only query; list of dict rows, or [{'output': line}] for text stores."""
    if not p.stores:
        raise VerifyError("config: no [stores.<name>] defined")
    name = name or next(iter(p.stores))
    if name not in p.stores:
        raise VerifyError(f"unknown store '{name}' (have: {', '.join(p.stores)})")
    store = p.stores[name]
    q = check_query(store, q)
    stdin = store.get("stdin", "{query}\n").replace("{query}", q)
    r = shell(p, store["cmd"], store, {"VERIFY_QUERY": q}, stdin=stdin, timeout=store.get("timeout", 60))
    if r.returncode:
        raise VerifyError(p.redact(f"query exit {r.returncode}: {(r.stderr or r.stdout).strip()[:600]}"))
    fmt, out = store.get("format", "csv"), r.stdout
    if fmt == "json":
        data = json.loads(out or "[]")
        data = data if isinstance(data, list) else [data]
        return [d if isinstance(d, dict) else {"value": d} for d in data]
    if fmt == "text":
        return [{"output": l} for l in out.splitlines()]
    if fmt == "tsv":
        return list(csv.DictReader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE))
    return list(csv.DictReader(io.StringIO(out)))


def cmd_query(a):
    p = Project()
    rows = run_query(p, a.query, a.store)
    if rows:
        lines = [list(rows[0])] + [[str(r.get(c, "")) for c in rows[0]] for r in rows]
        print(p.redact("\n".join("| " + " | ".join(l) + " |" for l in lines)))
    print(f"({len(rows)} rows)")


def cmd_lint(a):
    p = Project()
    d = p.dir / "features"
    index = (d / "README.md").read_text()
    linked = set(re.findall(r"\]\((?:\./)?([\w.-]+\.md)\)", index))
    files = {f.name for f in d.glob("*.md")} - {"README.md"}
    problems = [f"README.md links to missing {x}" for x in linked - files]
    problems += [f"{x} is not listed in README.md" for x in files - linked]
    heads = ["Sub-features", "How to get to it", "Driving it", "Gotchas"]
    for x in sorted(files):
        text = (d / x).read_text()
        problems += [f"{x}: section '## {h}' missing" for h in heads if not re.search(rf"^## {h}", text, re.M)]
        if "Checked" not in text:
            problems.append(f"{x}: no Checked date on its screens")
    for f in [d / "README.md", *(d / x for x in files), p.dir / "config.toml"]:
        if "TODO" in f.read_text():
            problems.append(f"{f.relative_to(p.dir)}: TODO left")
    for x in problems:
        say("lint", "FAIL", x)
    print(f"lint RESULT {len(files)} features, {len(problems)} problems")
    return 1 if problems else 0


def cmd_cleanup(a):
    p = Project()
    if p.state and p.state["root"] != str(p.root):
        raise VerifyError(f"the running instance belongs to {p.state['root']}; run cleanup there")
    failed = []
    if p.state.get("browser"):
        p.state.setdefault("services", {})["browser"] = {**p.state["browser"], "owner": "verify", "mode": "process"}
    for name, rec in reversed(list(p.state.get("services", {}).items())):
        if rec["owner"] != "verify":
            say("cleanup", "OK", f"{name} was not started by us, left running")
        elif rec["mode"] == "command":
            r = subprocess.run(rec["stop"], shell=True, cwd=rec["cwd"], capture_output=True, text=True)
            say("cleanup", "OK" if r.returncode == 0 else "FAIL", f"{name}: {rec['stop']}")
            if r.returncode:
                failed.append(name)
        elif is_ours(rec):
            stop_group(rec)
            say("cleanup", "OK", f"{name} pid {rec['pid']} stopped")
        else:
            left = group_alive(rec["pid"])
            say("cleanup", "WARN" if left else "OK", f"{name} pid {rec['pid']} already gone"
                + (f"; process group {rec['pid']} still has members, check them by hand" if left else ""))
    if failed:
        raise VerifyError(f"could not stop {', '.join(failed)}; state kept in {p.run_dir}, fix it and rerun cleanup")
    # Only delete a directory that this engine created.
    if (p.run_dir / "state.json").is_file():
        shutil.rmtree(p.run_dir, ignore_errors=True)
    n = sum(1 for f in p.evidence.rglob("*") if f.is_file())
    print(f"cleanup DONE evidence kept in {p.evidence} ({n} files)")


def cmd_report(a):
    import report
    if a.run:
        if not a.out:
            raise VerifyError("report --run needs --out DIR")
        p = Project()
        report.collect(p.evidence / a.run, Path(a.out), a.title or p.name, a.force)
        a.dir = a.out
    if not a.dir:
        raise VerifyError("report needs DIR, or --run ID --out DIR")
    report.render(Path(a.dir).resolve(), find_chrome())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = {n: sub.add_parser(n) for n in ("init", "setup", "prepare", "launch", "doctor", "run", "query", "report", "lint", "cleanup")}
    c["setup"].add_argument("--install-browser", action="store_true")
    for n in ("prepare", "launch"):
        c[n].add_argument("--profile")
    c["prepare"].add_argument("--force", action="store_true")
    c["run"].add_argument("flow")
    c["run"].add_argument("args", nargs=argparse.REMAINDER)
    c["query"].add_argument("--store")
    c["query"].add_argument("query")
    c["report"].add_argument("dir", nargs="?")
    c["report"].add_argument("--run")
    c["report"].add_argument("--out")
    c["report"].add_argument("--title")
    c["report"].add_argument("--force", action="store_true", help="overwrite an existing steps.json")
    a = ap.parse_args()
    try:
        return globals()["cmd_" + a.cmd](a) or 0
    except VerifyError as e:
        print(f"{a.cmd} FAIL {e}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
