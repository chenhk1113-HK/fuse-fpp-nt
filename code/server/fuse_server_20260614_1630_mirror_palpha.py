#!/usr/bin/env python3
"""FUSE Sandbox HTTP server (v2 — with live progress via SSE)."""
import http.server
import urllib.parse
import subprocess
import json
import os
import html
import time
import threading
import queue
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8080
JULIA = "/home/lamkuenai/.juliaup/bin/julia"
ENGINE = "/home/lamkuenai/fuse_engine.jl"
PLOTTER = "/usr/bin/python3"  # system python has matplotlib

# --- Run state (single concurrent run) ---
class RunState:
    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None          # subprocess.Popen or None
        self.start_time = None
        self.finished = False
        self.returncode = None
        self.stderr_tail = ""
        self.log_q = queue.Queue()  # for SSE consumers

state = RunState()


def start_run(params):
    """Start the engine. Returns True if started, False if already running."""
    with state.lock:
        if state.proc is not None and state.proc.poll() is None:
            return False  # already running
        # Build a Windows-side output dir for this run. The engine will mirror
        # its /tmp artifacts there on every PROGRESS milestone, so even if WSL2
        # dies at 14-19 min uptime the results survive on the host NTFS volume.
        # Path: C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs\<run_name>\
        # In WSL: /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/<run_name>/
        # <run_name> is timestamped + tagged with key params so multiple runs
        # don't clobber each other.
        ts = time.strftime("%Y%m%d_%H%M%S")
        tag_parts = [
            params.get("machine", "FPP"),
            f"b{float(params.get('b0', 4.7)):.1f}",
            f"i{float(params.get('ip', 8.0)):.1f}",
            f"d{float(params.get('delta', 0.5)):.2f}".replace("-", "n").replace(".", "p"),
        ]
        if str(params.get("skip_actor", "false")).lower() in ("1","true","yes","on"):
            tag_parts.append("eq")
        if str(params.get("lightweight", "false")).lower() in ("1","true","yes","on"):
            tag_parts.append("lw")
        if str(params.get("fast_init", "false")).lower() in ("1","true","yes","on"):
            tag_parts.append("fi")
        run_name = ts + "_" + "_".join(tag_parts)
        # Windows-side path (what the user sees in Explorer):
        win_out = os.path.join(
            r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs",
            run_name,
        )
        # WSL-side mirror path (what the engine sees when we pass --output-dir):
        # We pass the WSL form because the engine runs inside WSL. The mirror
        # block in fuse_engine.jl uses cp() which works across the /mnt/c bind.
        wsl_out = win_out.replace("C:\\", "/mnt/c/").replace("\\", "/")
        try:
            os.makedirs(win_out, exist_ok=True)
        except Exception as e:
            print(f"[start_run] WARN: could not pre-create {win_out}: {e}")
        cmd = [JULIA, ENGINE,
               "--machine",        params.get("machine", "FPP"),
               "--ip",             str(params.get("ip", 8.0)),
               "--b0",             str(params.get("b0", 4.7)),
               "--paux",           str(params.get("paux", 90.0)),
               "--kappa",          str(params.get("kappa", 1.85)),
               "--delta",          str(params.get("delta", 0.5)),
               "--q95",            str(params.get("q95", 3.5)),
               "--df",             str(params.get("df", 0.5)),
               "--nt-h98",         str(params.get("nt_h98", 1.25)),
               "--nt-h98-enabled", "true" if str(params.get("nt_h98_enabled", "true")).lower() in ("1","true","yes","on") else "false",
               "--skip-actor",     "true" if str(params.get("skip_actor", "false")).lower() in ("1","true","yes","on") else "false",
               "--lightweight",    "true" if str(params.get("lightweight", "false")).lower() in ("1","true","yes","on") else "false",
               "--fast-init",      "true" if str(params.get("fast_init", "false")).lower() in ("1","true","yes","on") else "false",
               "--output-dir",     wsl_out,
               ]
        env = os.environ.copy()
        env["JULIA_NUM_THREADS"] = "24"
        env["OPENBLAS_NUM_THREADS"] = "24"
        env["MKL_NUM_THREADS"] = "24"
        env["OMP_NUM_THREADS"] = "24"
        env["PATH"] = "/home/lamkuenai/.juliaup/bin:" + env.get("PATH", "")
        state.proc = subprocess.Popen(
            cmd, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            bufsize=1, universal_newlines=True, text=True
        )
        state.start_time = time.time()
        state.finished = False
        state.returncode = None
        state.stderr_tail = ""
        # Reader thread: parse stdout line-by-line, broadcast to log_q
        t_out = threading.Thread(target=_read_stream, args=(state.proc.stdout, False), daemon=True)
        t_err = threading.Thread(target=_read_stream, args=(state.proc.stderr, True), daemon=True)
        t_out.start()
        t_err.start()
        # Watcher thread: wait for process to finish, then render profile plot, then mark done
        t_watch = threading.Thread(target=_watch_run, daemon=True)
        t_watch.start()
        return True


def _read_stream(stream, is_stderr):
    """Read lines from a subprocess stream and push to log_q."""
    try:
        for line in iter(stream.readline, ''):
            line = line.rstrip('\n')
            state.log_q.put(("log", line, is_stderr))
    except Exception as e:
        state.log_q.put(("log", f"[reader error: {e}]", is_stderr))


def _watch_run():
    """Wait for the subprocess to finish, then run the profile plot."""
    proc = state.proc
    if proc is None:
        return
    proc.wait()
    state.returncode = proc.returncode
    state.finished = True
    # Run the profile plot script if the engine dumped profiles
    if os.path.exists("/tmp/fuse_profiles.json") and os.path.exists("/tmp/fuse_result.json"):
        try:
            r = subprocess.run([PLOTTER, "/home/lamkuenai/plot_profiles.py"],
                               capture_output=True, text=True, timeout=60)
            state.log_q.put(("log", f"[plot] {r.stdout.strip()}", False))
        except Exception as e:
            state.log_q.put(("log", f"[plot] failed: {e}", True))
    state.log_q.put(("done", state.returncode, time.time() - state.start_time))


# --- HTML templates ---

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FUSE Sandbox</title>
<style>
  body {{
    font-family: -apple-system, system-ui, sans-serif;
    max-width: 1100px;
    margin: 20px auto;
    padding: 0 16px 60px;
    color: #222;
    background: #fafafa;
  }}
  h1 {{ border-bottom: 2px solid #ddd; padding-bottom: 8px; }}
  h2 {{ color: #555; margin-top: 28px; font-size: 20px; }}
  h3 {{ color: #666; margin-top: 18px; font-size: 16px; }}
  .panel {{
    background: white;
    border: 1px solid #ddd;
    border-radius: 8px;
    padding: 16px 20px;
    margin: 12px 0;
  }}
  .row {{ display: flex; align-items: center; margin: 6px 0; }}
  .row label {{ flex: 0 0 230px; color: #333; }}
  .row input[type=number], .row select {{
    padding: 4px 8px; font-size: 14px; width: 110px;
    border: 1px solid #ccc; border-radius: 4px;
  }}
  .row .hint {{ color: #888; font-size: 12px; margin-left: 8px; }}
  button {{
    background: #2c7be5; color: white; border: none;
    padding: 10px 24px; font-size: 16px; border-radius: 6px; cursor: pointer;
  }}
  button:hover {{ background: #1a5dba; }}
  button:disabled {{ background: #aaa; cursor: wait; }}
  .spinner {{
    display: inline-block; width: 16px; height: 16px;
    border: 2px solid #ccc; border-top-color: #2c7be5;
    border-radius: 50%; animation: spin 0.8s linear infinite;
    vertical-align: middle; margin-right: 6px;
  }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  .progress-bar {{
    width: 100%; height: 24px; background: #eee; border-radius: 12px;
    overflow: hidden; margin: 12px 0;
  }}
  .progress-bar-fill {{
    height: 100%; background: linear-gradient(to right, #2c7be5, #1971c2);
    width: 0%; transition: width 0.4s ease;
    color: white; text-align: center; line-height: 24px; font-weight: 600;
  }}
  .progress-status {{
    display: flex; justify-content: space-between; margin: 4px 0;
    color: #555; font-size: 14px;
  }}
  .progress-status .elapsed {{ font-family: monospace; }}
  .log {{
    background: #1e1e1e; color: #ddd; padding: 12px; border-radius: 6px;
    font-family: Menlo, Consolas, monospace; font-size: 12px; line-height: 1.4;
    height: 280px; overflow-y: auto; margin: 8px 0;
    white-space: pre-wrap; word-break: break-all;
  }}
  .log .progress {{ color: #4ec9b0; font-weight: 600; }}
  .log .actor   {{ color: #9cdcfe; }}
  .log .err     {{ color: #f48771; }}
  .stats {{
    display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 10px; margin: 12px 0;
  }}
  .stat {{ background: #f0f4ff; border-radius: 6px; padding: 10px 12px; }}
  .stat .lbl {{ color: #666; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
  .stat .val {{ font-size: 22px; font-weight: 600; color: #1a5dba; margin-top: 2px; }}
  .stat.q .val {{ font-size: 32px; }}
  .q-bad   {{ color: #c92a2a; }}
  .q-meh   {{ color: #e67700; }}
  .q-good  {{ color: #2b8a3e; }}
  .q-great {{ color: #1971c2; }}
  .q-na    {{ color: #888; }}
  img {{
    max-width: 100%; height: auto; background: white;
    border: 1px solid #ddd; border-radius: 4px; margin: 8px 0;
  }}
  pre {{
    background: #1e1e1e; color: #ddd; padding: 14px; border-radius: 6px;
    overflow-x: auto; font-size: 12px; line-height: 1.4; max-height: 600px;
  }}
  .caption {{
    background: #fffbe6; border-left: 4px solid #fadb14;
    padding: 14px 18px; margin: 12px 0; border-radius: 4px; line-height: 1.6;
  }}
  .err {{
    background: #ffe3e3; border-left: 4px solid #c92a2a;
    padding: 14px 18px; margin: 12px 0; border-radius: 4px;
  }}
  details {{ margin-top: 12px; }}
  details summary {{ cursor: pointer; color: #666; }}
  .img-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  @media (max-width: 800px) {{ .img-grid {{ grid-template-columns: 1fr; }} }}
  .img-grid > div {{ text-align: center; }}
  .img-grid h3 {{ text-align: left; }}
  .live-status {{ color: #888; font-size: 13px; }}
</style>
</head>
<body>
<h1>FUSE.jl &mdash; Fusion Reactor Sandbox</h1>

{progress_or_form}

{result_section}

<script>
  // SSE: only run if we have the progress container
  if (document.getElementById('progress-container')) {{
    setupProgress();
  }}
  if (document.getElementById('runbtn')) {{
    var btn = document.getElementById('runbtn');
    btn.addEventListener('click', function() {{
      btn.disabled = true;
      btn.textContent = 'Starting...';
    }});
  }}

  function setupProgress() {{
    var logEl = document.getElementById('log');
    var fillEl = document.getElementById('progress-fill');
    var pctEl = document.getElementById('progress-pct');
    var statusEl = document.getElementById('progress-status');
    var elapsedEl = document.getElementById('progress-elapsed');
    var startTime = Date.now();
    var finalResult = null;

    function appendLog(line, kind) {{
      var div = document.createElement('div');
      if (kind === 'progress') div.className = 'progress';
      else if (kind === 'err')    div.className = 'err';
      else if (kind === 'actor')  div.className = 'actor';
      div.textContent = line;
      logEl.appendChild(div);
      logEl.scrollTop = logEl.scrollHeight;
    }}

    function tickElapsed() {{
      var s = Math.floor((Date.now() - startTime) / 1000);
      var m = Math.floor(s / 60);
      var ss = (s % 60).toString().padStart(2, '0');
      elapsedEl.textContent = m + ':' + ss;
    }}
    setInterval(tickElapsed, 1000);

    var es = new EventSource('/progress');
    es.onmessage = function(e) {{
      try {{
        var msg = JSON.parse(e.data);
        if (msg.type === 'progress') {{
          fillEl.style.width = msg.percent + '%';
          pctEl.textContent = msg.percent + '%';
          statusEl.textContent = msg.text;
          appendLog(msg.text, 'progress');
        }} else if (msg.type === 'log') {{
          var kind = 'info';
          if (msg.line.indexOf('PROGRESS:') >= 0) kind = 'progress';
          else if (msg.line.indexOf('[engine]') >= 0 && msg.line.toUpperCase().indexOf('ERROR') >= 0) kind = 'err';
          else if (msg.line.indexOf('actors:') >= 0 || msg.line.indexOf('@ddtime') >= 0) kind = 'actor';
          appendLog(msg.line, kind);
        }} else if (msg.type === 'done') {{
          es.close();
          fillEl.style.width = '100%';
          pctEl.textContent = '100%';
          statusEl.textContent = 'Done in ' + msg.runtime.toFixed(0) + 's';
          // Redirect to result page after a brief pause
          setTimeout(function() {{ window.location.href = '/result'; }}, 600);
        }} else if (msg.type === 'error') {{
          appendLog('Error: ' + msg.message, 'err');
          es.close();
        }}
      }} catch (err) {{
        appendLog('Parse error: ' + e.data, 'err');
      }}
    }};
    es.onerror = function() {{
      appendLog('[connection lost]', 'err');
    }};
  }}
</script>
</body>
</html>
"""

PROGRESS_HTML = """
<div id="progress-container">
  <form id="form" class="panel" method="GET" action="/run" onsubmit="return false;">
    <h2 style="margin-top:0">Simulation in progress</h2>
    <p>Click <a href="/">home</a> to go back. Refresh the page and click Run again to restart with different parameters.</p>
    <div class="progress-status">
      <span id="progress-status">Starting...</span>
      <span class="elapsed" id="progress-elapsed">0:00</span>
    </div>
    <div class="progress-bar">
      <div class="progress-bar-fill" id="progress-fill"><span id="progress-pct">0%</span></div>
    </div>
    <h3>Live log</h3>
    <div class="log" id="log"></div>
  </form>
</div>
"""

FORM_HTML = """
<form id="form" method="GET" action="/run" class="panel">
  <h2 style="margin-top:0">Design parameters</h2>
  <div class="row"><label>Machine design:</label>
    <select name="machine">
      <option value="FPP" {fpp_sel}>FPP &mdash; Fusion Pilot Plant</option>
      <option value="ITER" {iter_sel}>ITER &mdash; International Tokamak</option>
      <option value="ARC" {arc_sel}>ARC &mdash; Affordable, Robust, Compact</option>
      <option value="D3D" {d3d_sel}>D3D &mdash; DIII-D</option>
      <option value="STEP" {step_sel}>STEP &mdash; Spherical Tokamak</option>
    </select>
    <span class="hint">tokamak configuration</span>
  </div>
  <div class="row"><label>Plasma current Ip (MA):</label>
    <input type="number" name="ip" value="{ip}" min="3" max="20" step="0.5">
    <span class="hint">3&ndash;20 MA; higher = more current, more heating</span>
  </div>
  <div class="row"><label>Toroidal field B0 (T):</label>
    <input type="number" name="b0" value="{b0}" min="1" max="15" step="0.1">
    <span class="hint">1&ndash;15 T; higher = more compact, harder to engineer</span>
  </div>
  <div class="row"><label>Heating power Paux (MW):</label>
    <input type="number" name="paux" value="{paux}" min="0" max="250" step="5">
    <span class="hint">external heating (EC + LH); needed to reach fusion temps</span>
  </div>
  <div class="row"><label>Elongation &kappa;:</label>
    <input type="number" name="kappa" value="{kappa}" min="1.2" max="2.5" step="0.05">
    <span class="hint">1.0 = round, 2.5 = very stretched</span>
  </div>
  <div class="row"><label>Triangularity &delta;:</label>
    <input type="number" name="delta" value="{delta}" min="-0.7" max="0.7" step="0.05">
    <span class="hint">0 = round, +0.7 = D-shaped, <b>negative = Inverted-D (NT)</b></span>
  </div>
  <div class="row"><label>NT H98 target (assumed):</label>
    <input type="number" name="nt_h98" value="{nt_h98}" min="0.5" max="2.0" step="0.05">
    <span class="hint">only used when &delta; &lt; 0; H-mode stand-in for NT L-mode-like confinement</span>
  </div>
  <div class="row"><label>Apply NT H98 assumption:</label>
    <input type="hidden" name="nt_h98_enabled" value="false">
    <input type="checkbox" name="nt_h98_enabled" value="true" {nt_h98_enabled_checked}>
    <span class="hint">uncheck to use FUSE's default scaling even when &delta; &lt; 0</span>
  </div>
  <div class="row"><label>Skip actor (equilibrium only):</label>
    <input type="hidden" name="skip_actor" value="false">
    <input type="checkbox" name="skip_actor" value="true" {skip_actor_checked}>
    <span class="hint">actor chain deliberately skipped; geometry, sources, and partial power balance only (no transport)</span>
  </div>
  <div class="row"><label>Lightweight mode:</label>
    <input type="hidden" name="lightweight" value="false">
    <input type="checkbox" name="lightweight" value="true" {lightweight_checked}>
    <span class="hint">drop CXbuild, Sources, Current actors; reduce flux-matcher iterations. Faster init, but DO NOT use for real Q runs.</span>
  </div>
  <div class="row"><label>Fast init (coarse mesh):</label>
    <input type="hidden" name="fast_init" value="false">
    <input type="checkbox" name="fast_init" value="true" {fast_init_checked}>
    <span class="hint">2-3x init speedup by coarsening the equilibrium mesh (17x17) and capping TEQUILA iterations. Full actor chain still runs (Q still computed). Mild geometry quality loss.</span>
  </div>
  <div class="row"><label>Safety factor q95:</label>
    <input type="number" name="q95" value="{q95}" min="2.5" max="8" step="0.1">
    <span class="hint">lower = less stable; 2 = disruption limit</span>
  </div>
  <div class="row"><label>D fuel fraction (T = 1&minus;D):</label>
    <input type="number" name="df" value="{df}" min="0.3" max="0.7" step="0.05">
    <span class="hint">optimal 0.5; deviation reduces fusion rate</span>
  </div>
  <div class="row">
    <button type="submit" id="runbtn">Run simulation</button>
    <span id="status"></span>
  </div>
  <p style="color:#888;font-size:12px;margin:8px 0 0">
    First run takes ~10 min (FUSE init + actor). Subsequent runs with new
    parameters take ~5&ndash;9 min (full re-init). Grab a coffee.
  </p>
</form>

{last_result_link}
"""

RESULT_TEMPLATE = """
<div class="panel">
  <h2>Result</h2>
  <div class="stats">
    <div class="stat q"><div class="lbl">Q (fusion gain)</div><div class="val {qclass}">{q}</div></div>
    <div class="stat"><div class="lbl">P_fusion (MW) <span style="font-size:10px;color:#888">[{pfus_src}]</span></div><div class="val">{pfus}</div></div>
    <div class="stat"><div class="lbl">P_aux thermal (MW) <span style="font-size:10px;color:#888">[{paux_src}]</span></div><div class="val">{paux}</div></div>
    <div class="stat"><div class="lbl">P_EC launched (MW)</div><div class="val">{pec_launched}</div></div>
    <div class="stat"><div class="lbl">P_total heat (MW)</div><div class="val">{pheat}</div></div>
    <div class="stat"><div class="lbl">Te(0) (keV)</div><div class="val">{te0}</div></div>
    <div class="stat"><div class="lbl">Ti(0) (keV)</div><div class="val">{ti0}</div></div>
    <div class="stat"><div class="lbl">ne(0) (m&#8315;&sup3;)</div><div class="val">{ne0}</div></div>
    <div class="stat"><div class="lbl">R0 (m)</div><div class="val">{r0}</div></div>
    <div class="stat"><div class="lbl">B0 (T)</div><div class="val">{b0}</div></div>
    <div class="stat"><div class="lbl">&delta; (resolved / requested)</div><div class="val">{delta_resolved} / {delta_requested}</div></div>
    <div class="stat"><div class="lbl">q95</div><div class="val">{q95}</div></div>
    <div class="stat"><div class="lbl">H98(y,2)</div><div class="val">{h98}</div></div>
    <div class="stat"><div class="lbl">f_GW</div><div class="val">{fgw}</div></div>
    <div class="stat"><div class="lbl">Status</div><div class="val">{run_mode_short}</div></div>
  </div>
  <div class="caption">{caption}</div>

  {failure_panel}

  {validity_panel}

  {bnd_diag_panel}

  <h3>Diagrams</h3>
  <div class="img-grid">
    <div>
      <h3>Tokamak cross-section</h3>
      <img src="/img/eq?t={ts}" alt="Equilibrium cross-section">
      <p style="font-size:12px;color:#888;margin:4px 0 0">
        <i>Miller convention: &delta; = (R<sub>geo</sub> &minus; R<sub>top</sub>)/a. With R increasing to the right,
        <b>negative &delta; shifts the upper/lower triangular points inward (inboard)</b> &mdash; the "Inverted-D" shape.
        The numeric <code>boundary.triangularity</code> field is authoritative; the visual is for sanity-check only.</i>
      </p>
    </div>
    <div>
      <h3>Temperature &amp; density profiles</h3>
      <img src="/img/profiles?t={ts}" alt="Temperature profiles">
    </div>
  </div>

  <h3>Full key-numbers digest</h3>
  <pre>{digest}</pre>

  <p style="color:#888;font-size:12px;margin-top:8px">
    Run time: {runtime}s. Machine: {machine}. <a href="/">Back to form</a>
  </p>
</div>
"""

ERROR_TEMPLATE = """
<div class="err">
  <h3>Simulation failed</h3>
  <p>{message}</p>
  <details>
    <summary>Show technical details</summary>
    <pre>{stderr}</pre>
  </details>
  <p style="font-size:13px;color:#666">
    Common causes: extreme parameter values, FUSE didn't converge, or a transient issue.
    Try: reduce the deviation from defaults, or just click Run again.
  </p>
</div>
"""


def fmt(v, fmtstr="{:.2f}"):
    if v is None:
        return "&mdash;"
    try:
        f = float(v)
        if f != f:
            return "&mdash;"
        return fmtstr.format(f)
    except (TypeError, ValueError):
        return "&mdash;"


def make_caption(r):
    Q = r.get("Q")
    H98 = r.get("H98")
    fGW = r.get("fGW")
    run_status = r.get("run_status", "UNKNOWN")
    run_mode = r.get("run_mode", "UNKNOWN")
    q_valid = r.get("q_valid", False)
    pfus_source = r.get("pfus_source", "unavailable")
    paux_source = r.get("paux_source", "unavailable")
    delta_source = r.get("delta_source", "unavailable")
    delta_resolved = r.get("delta_resolved")
    delta_requested = r.get("delta_requested")
    parts = []

    # Status badge first — the v2 reviewer-driven change: never let "Q = ..."
    # wording appear without the user seeing whether the run actually converged.
    if run_mode == "FULL_ACTOR_CONVERGED":
        parts.append('<span style="color:#1a7f37;font-weight:600">✅ Status: FULL_ACTOR_CONVERGED.</span> All actors ran successfully. Q below is a final integrated result.')
    elif run_mode == "PARTIAL_ACTOR_STATE":
        parts.append('<span style="color:#b35900;font-weight:600">⚠️ Status: PARTIAL_ACTOR_STATE.</span> The actor chain did not complete. Equilibrium and partial power balance are shown, but Q is an upper-bound estimate, not a final result.')
    else:
        parts.append('<span style="color:#888">❓ Status: UNKNOWN.</span> Run-status flag not set (pre-v2 session or engine error).')

    # Q wording, gated on q_valid (computed in engine)
    if q_valid and Q is not None and not (Q != Q):
        if Q < 0.5:
            parts.append(f"<b>Q = {Q:.2f}</b> &mdash; the plasma produces less than half as much fusion power as the heating absorbed. <i>Science experiment</i>, not a power plant.")
        elif Q < 1.5:
            parts.append(f"<b>Q = {Q:.2f}</b> &mdash; <i>scientific break-even</i>. Plasma produces about as much fusion power as heating absorbed. Impressive, not yet a power plant.")
        elif Q < 5:
            parts.append(f"<b>Q = {Q:.2f}</b> &mdash; <i>gain</i>. Plasma makes {Q:.1f}&times; more fusion power than heating absorbed. A credible power-plant range.")
        elif Q < 15:
            parts.append(f"<b>Q = {Q:.2f}</b> &mdash; <i>ITER-class</i>. Enough gain to be useful as a power plant.")
        else:
            parts.append(f"<b>Q = {Q:.2f}</b> &mdash; <i>advanced fuel, high-gain design</i>. Engineering is extreme.")
    else:
        # Honest, non-power-plant wording. Each reason gets a specific note.
        reasons = []
        if run_mode != "FULL_ACTOR_CONVERGED":
            reasons.append("actor did not fully converge")
        if pfus_source != "thermal_power":
            reasons.append(f"Pfus is from <b>{pfus_source}</b> (not post-transport thermal power)")
        if paux_source != "core_sources_thermal":
            reasons.append(f"Paux is from <b>{paux_source}</b> (not thermalized core_sources)")
        if delta_source != "boundary":
            reasons.append(f"&delta; is from <b>{delta_source}</b> (not the resolved boundary)")
        if reasons:
            parts.append(f"<b>Q = ?</b> &mdash; cannot report a final fusion gain for this run.<br>&nbsp;&nbsp;<i>{'; '.join(reasons)}.</i>")
        else:
            parts.append("<b>Q = ?</b> &mdash; could not compute fusion gain. Check the digest for raw values.")

    # Negative-Triangularity badge (when applicable)
    if delta_resolved is not None and not (isinstance(delta_resolved, float) and delta_resolved != delta_resolved):
        if delta_resolved < 0:
            if delta_source == "boundary":
                nt_h98_val = (r.get("params") or {}).get("nt_h98", 1.25)
                parts.append(
                    f'<span style="color:#7c3aed">🪞 <b>INVERTED-D (Negative Triangularity)</b></span> &mdash; '
                    f"resolved &delta; = {delta_resolved:.3f} (requested &delta; = {delta_requested:.2f}). "
                    f"<i>NT assumption in effect: H98 = {nt_h98_val} (driven by slider, not first-principles).</i>"
                )
            else:
                parts.append(
                    f'<span style="color:#7c3aed">🪞 <b>INVERTED-D (Negative Triangularity)</b></span> &mdash; '
                    f"<i>requested</i> &delta; = {delta_resolved:.2f} (boundary unresolved). Treat geometry as approximate."
                )

    # H98 / fGW commentary
    if H98 is not None and not (H98 != H98):
        if H98 >= 1.0:
            parts.append(f"H98 confinement factor = {H98:.2f} (at or above scaling-law prediction &mdash; good performance).")
        else:
            parts.append(f"H98 confinement factor = {H98:.2f} (below scaling-law prediction &mdash; plasma is performing worse than the empirical baseline).")
    if fGW is not None and not (fGW != fGW):
        if fGW < 0.8:
            parts.append(f"Greenwald fraction = {fGW:.2f} (well below density limit &mdash; you could push density higher for more fusion power).")
        elif fGW < 1.0:
            parts.append(f"Greenwald fraction = {fGW:.2f} (close to the empirical density limit &mdash; a well-tuned operating point).")
        else:
            parts.append(f"Greenwald fraction = {fGW:.2f} (above the empirical density limit &mdash; this is the disruption regime).")
    return "<br><br>".join(parts)


def qclass(Q):
    if Q is None or (Q != Q):
        return "q-na"
    if Q < 0.5: return "q-bad"
    if Q < 1.5: return "q-meh"
    if Q < 5:   return "q-good"
    return "q-great"


def render_failure_panel(result):
    """Render a failure-detail panel when the actor chain did not converge.

    Shows the coarse failure category and the short error string from the
    engine. Suppressed on a successful run (returns "").
    """
    cat = result.get("run_failure_category", "") or ""
    err = result.get("run_error_short", "") or ""
    if not cat and not err:
        return ""
    # Style the panel to match the warning palette used in make_caption.
    body = []
    if cat:
        body.append(
            f'<div><b>Failure category:</b> <code style="background:#fff7e0;'
            f'padding:1px 6px;border-radius:3px">{html.escape(cat)}</code></div>'
        )
    if err:
        body.append(
            f'<div style="margin-top:4px"><b>Error (first 200 chars):</b></div>'
            f'<pre style="background:#fff7e0;padding:6px;border-radius:3px;'
            f'white-space:pre-wrap;margin:2px 0 0;font-size:12px">{html.escape(err)}</pre>'
        )
    # Per-category hints. Keep these terse — they're for users who recognise
    # the category, not a from-scratch diagnostic guide.
    hints = {
        "QED_CURRENT_PROFILE_NONMONOTONIC":
            "Classic Inverted-D / NT wall. TEQUILA solved the equilibrium, but the "
            "computed Jt profile is inconsistent with the prescribed total current. "
            "Try raising B0 (6–8 T), lowering Ip (≤ 6 MA), or switching current-drive "
            "from EC to NBI in the actor settings.",
        "MHD_STABILITY":
            "MHD stability solver rejected the operating point. The pressure / "
            "current profile is not stable. Try lowering β_N or raising q95.",
        "SOLVER_NO_CONVERGENCE":
            "A solver (equilibrium, transport, or sources) did not converge in its "
            "iteration budget. Try relaxing the operating point (lower Pfus target, "
            "lower β_N, or different boundary shape).",
        "INIT_FAILURE":
            "FUSE.init() failed before any actor ran. Check the parameter ranges "
            "are physically reasonable (e.g. κ, δ, Ip, B0).",
    }
    if cat in hints:
        body.append(
            f'<div style="margin-top:6px;color:#5b4500"><b>Hint:</b> {hints[cat]}</div>'
        )
    inner = "\n      ".join(body)
    return (
        f'<div class="panel" style="background:#fff7e0;border-color:#f0c674;'
        f'margin-top:8px">\n'
        f'  <h3 style="margin-top:0;color:#7a5800">Run failure detail</h3>\n'
        f'  {inner}\n'
        f'</div>'
    )


def render_validity_panel(result):
    """Render a Q-validity explanation panel.

    Shows the four flags the engine used to compute q_valid, with a one-line
    reason for any flag that's false. Always rendered (even on a successful
    run) so the user can see which invariants held.
    """
    run_mode = result.get("run_mode", "UNKNOWN")
    q_valid = bool(result.get("q_valid", False))
    pfus_src = result.get("pfus_source", "unavailable")
    paux_src = result.get("paux_source", "unavailable")
    delta_src = result.get("delta_source", "unavailable")
    pfus_ok = bool(result.get("pfus_valid_for_q", False))
    paux_ok = bool(result.get("paux_valid_for_q", False))
    delta_ok = bool(result.get("delta_valid_for_q", False))

    def flag_row(label, ok, ok_str, bad_str, current):
        if ok:
            return (
                f'<div><span style="color:#1a7f37">✓</span> '
                f'<b>{label}:</b> {ok_str} '
                f'<span style="color:#888">[{html.escape(str(current))}]</span></div>'
            )
        else:
            return (
                f'<div><span style="color:#b35900">✗</span> '
                f'<b>{label}:</b> {bad_str} '
                f'<span style="color:#888">[{html.escape(str(current))}]</span></div>'
            )

    rows = [
        '<b>Q validity</b> &mdash; Q is only computed if every row below is green. '
        'This panel explains why a number is or isn\'t shown for Q.<br>',
        flag_row("Actor run", run_mode == "FULL_ACTOR_CONVERGED",
                 "full actor chain converged",
                 "actor did not fully converge; Q from this state is an upper-bound estimate",
                 run_mode),
        flag_row("P_fusion source", pfus_ok,
                 "post-transport thermal power (valid for Q)",
                 "pre-transport or fallback value (not valid for Q)",
                 pfus_src),
        flag_row("P_aux source", paux_ok,
                 "thermalized core_sources (valid for Q)",
                 "missing or non-thermalized; Paux is unknown",
                 paux_src),
        flag_row("δ source", delta_ok,
                 "resolved from boundary (the post-equilibrium truth)",
                 "fell back to the slider value; treat the geometry as approximate",
                 delta_src),
    ]
    if q_valid:
        rows.append(
            '<div style="margin-top:6px;color:#1a7f37">'
            '<b>All four invariants hold &rarr; Q above is a final integrated result.</b>'
            '</div>'
        )
    inner = "\n      ".join(rows)
    return (
        f'<div class="panel" style="background:#f6f8fa;border-color:#d0d7de;'
        f'margin-top:8px">\n'
        f'  <h3 style="margin-top:0">Q validity (v2 honest-reporting)</h3>\n'
        f'  {inner}\n'
        f'</div>'
    )


def render_bnd_diag_panel(result):
    """Render a boundary-diagnostics panel (R_geo, a, R_top/bottom, Miller δ).

    Mirrors the notebook's "Boundary diagnostics" cell. Lets the user verify
    the resolved δ against an independent coordinate-based calculation.
    """
    bd = result.get("bnd_diag") or {}
    if not isinstance(bd, dict) or not bd:
        return ""
    diag_status = bd.get("diag_status", "boundary_unavailable")
    if diag_status == "boundary_unavailable":
        return (
            '<div class="panel" style="background:#f6f8fa;border-color:#d0d7de;'
            'margin-top:8px">\n'
            '  <h3 style="margin-top:0">Boundary diagnostics</h3>\n'
            '  <div style="color:#888">Boundary not populated by the actor &mdash; '
            'no coordinate-based δ cross-check available for this run.</div>\n'
            '</div>'
        )

    def f4(x):
        try:
            x = float(x)
            if x != x:
                return "—"
            return f"{x:.4f}"
        except Exception:
            return "—"

    def f3(x):
        try:
            x = float(x)
            if x != x:
                return "—"
            return f"{x:.3f}"
        except Exception:
            return "—"

    R_geo = f4(bd.get("R_geo"))
    a_minor = f4(bd.get("a_minor"))
    R_top = f4(bd.get("R_top"))
    R_bottom = f4(bd.get("R_bottom"))
    delta_upper = f3(bd.get("delta_upper_miller"))
    delta_lower = f3(bd.get("delta_lower_miller"))
    delta_imas = f3(bd.get("delta_imas"))

    body = [
        f'<div><b>R_geo:</b> {R_geo} m, &nbsp; <b>a:</b> {a_minor} m '
        f'<span style="color:#888">(geometric axis &amp; minor radius from the boundary)</span></div>',
        f'<div><b>R_top:</b> {R_top} m, &nbsp; <b>R_bottom:</b> {R_bottom} m '
        f'<span style="color:#888">(R at the highest and lowest point of the outline)</span></div>',
        f'<div><b>δ_upper (Miller):</b> (R_geo &minus; R_top)/a = {delta_upper}</div>',
        f'<div><b>δ_lower (Miller):</b> (R_geo &minus; R_bottom)/a = {delta_lower}</div>',
        f'<div><b>δ_IMAS</b> (from <code>boundary.triangularity</code>): {delta_imas} '
        f'<span style="color:#888">(the authoritative δ)</span></div>',
    ]
    inner = "\n      ".join(body)
    return (
        f'<div class="panel" style="background:#f6f8fa;border-color:#d0d7de;'
        f'margin-top:8px">\n'
        f'  <h3 style="margin-top:0">Boundary diagnostics &mdash; coordinate-based δ cross-check</h3>\n'
        f'  {inner}\n'
        f'</div>'
    )


def render_result_panel(params, runtime):
    try:
        with open("/tmp/fuse_result.json") as f:
            result = json.load(f)
    except FileNotFoundError:
        return ERROR_TEMPLATE.format(message="Result JSON not found. Engine may have failed early.", stderr=""), 500
    try:
        with open("/tmp/fuse_result.txt") as f:
            digest = f.read()
    except FileNotFoundError:
        digest = "(digest missing)"

    Q = result.get("Q")
    try:
        Q = float(Q) if Q is not None else None
    except (TypeError, ValueError):
        Q = None

    ts = int(time.time())
    return RESULT_TEMPLATE.format(
        q=fmt(Q, "{:.2f}"),
        qclass=qclass(Q),
        pfus=fmt(result.get("Pfus_MW")),
        pfus_src=html.escape(str(result.get("pfus_source", "n/a"))),
        paux=fmt(result.get("Paux_MW")),
        paux_src=html.escape(str(result.get("paux_source", "n/a"))),
        pec_launched=fmt(result.get("Pec_launched_MW")),
        pheat=fmt(result.get("Pheat_MW")),
        te0=fmt(result.get("Te0_keV")),
        ti0=fmt(result.get("Ti0_keV")),
        ne0=fmt(result.get("ne0"), "{:.2e}"),
        r0=fmt(result.get("R0_m")),
        b0=fmt(result.get("B0_T")),
        delta_resolved=fmt(result.get("delta_resolved"), "{:.3f}"),
        delta_requested=fmt(result.get("delta_requested"), "{:.2f}"),
        q95=fmt(result.get("q95")),
        h98=fmt(result.get("H98")),
        fgw=fmt(result.get("fGW")),
        run_mode_short=html.escape(str(result.get("run_mode", "UNKNOWN"))),
        caption=make_caption(result),
        digest=html.escape(digest),
        ts=ts,
        runtime=f"{runtime:.0f}" if isinstance(runtime, (int, float)) else str(runtime),
        machine=html.escape(params.get("machine", "FPP") if params else "FPP"),
        failure_panel=render_failure_panel(result),
        validity_panel=render_validity_panel(result),
        bnd_diag_panel=render_bnd_diag_panel(result),
    ), 200


def render_form(params=None):
    params = params or {}
    def sel(m):
        return "selected" if params.get("machine") == m else ""
    last_link = ""
    if os.path.exists("/tmp/fuse_result.json") and not (state.proc and state.proc.poll() is None):
        try:
            with open("/tmp/fuse_result.json") as f:
                lr = json.load(f)
            Q = lr.get("Q")
            qstr = f"{Q:.2f}" if Q is not None and not (Q != Q) else "?"
            machine = lr.get("params", {}).get("machine", "FPP")
            last_link = (
                f'<div class="panel" style="background:#f0f8ff;border-color:#b3d4fc">'
                f'<h2 style="margin-top:0">Last result available</h2>'
                f'<p><a href="/result" style="color:#1a5dba;font-weight:600">View the last result page</a> '
                f'(machine: {html.escape(machine)}, Q = {qstr})</p>'
                f'</div>'
            )
        except Exception:
            pass
    form_html = FORM_HTML.format(
        fpp_sel=sel("FPP"), iter_sel=sel("ITER"), arc_sel=sel("ARC"),
        d3d_sel=sel("D3D"), step_sel=sel("STEP"),
        ip=params.get("ip", "8.0"),
        b0=params.get("b0", "4.7"),
        paux=params.get("paux", "90"),
        kappa=params.get("kappa", "1.85"),
        delta=params.get("delta", "0.5"),
        q95=params.get("q95", "3.5"),
        df=params.get("df", "0.5"),
        nt_h98=params.get("nt_h98", "1.25"),
        nt_h98_enabled_checked="" if str(params.get("nt_h98_enabled", "true")).lower() in ("0","false","no","off","") else "checked",
        # skip_actor defaults to false (full actor chain). The form re-displays
        # the user's last choice so they can re-run an equilibrium-only case
        # without unchecking/unchecking.
        skip_actor_checked="" if str(params.get("skip_actor", "false")).lower() in ("0","false","no","off","") else "checked",
        # Lightweight defaults to false (full init chain). Enable for fast
        # smoke tests; the form re-displays the user's last choice.
        lightweight_checked="" if str(params.get("lightweight", "false")).lower() in ("0","false","no","off","") else "checked",
        # Fast-init defaults to false (FPP default mesh). Enable for fast
        # equilibrium solves; the form re-displays the user's last choice.
        fast_init_checked="" if str(params.get("fast_init", "false")).lower() in ("0","false","no","off","") else "checked",
        last_result_link=last_link,
    )
    return HTML_PAGE.format(progress_or_form=form_html, result_section="")


def sse_encode(obj):
    return f"data: {json.dumps(obj)}\n\n".encode()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {fmt%args}", flush=True)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        params = {k: v[0] for k, v in qs.items()}

        if path == "/" or path == "":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(render_form().encode())
            return

        if path == "/run":
            # If a run is in progress, just send the progress page
            if state.proc is not None and state.proc.poll() is None:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(HTML_PAGE.format(progress_or_form=PROGRESS_HTML, result_section="").encode())
                return
            # Start a new run
            ok = start_run(params)
            if not ok:
                # Shouldn't happen given the check above, but safety
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"Could not start run.")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.format(progress_or_form=PROGRESS_HTML, result_section="").encode())
            return

        if path == "/progress":
            # SSE: stream log lines from the current run
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            try:
                # Send a comment to keep the connection open
                self.wfile.write(b": keep-alive\n\n")
                self.wfile.flush()
                # Drain the queue
                last_keepalive = time.time()
                while True:
                    try:
                        msg = state.log_q.get(timeout=15)
                    except queue.Empty:
                        # Send keep-alive
                        self.wfile.write(b": keep-alive\n\n")
                        self.wfile.flush()
                        last_keepalive = time.time()
                        continue
                    if msg[0] == "log":
                        kind, line, is_err = msg
                        # Parse PROGRESS: lines for percentage
                        if "PROGRESS:" in line:
                            # Format: [engine] PROGRESS: NN% text
                            try:
                                pct_str, text = line.split("PROGRESS:", 1)[1].strip().split(" ", 1)
                                percent = int(pct_str.rstrip("%"))
                                text = text.strip()
                                self.wfile.write(sse_encode({"type": "progress", "percent": percent, "text": text}))
                            except (ValueError, IndexError):
                                self.wfile.write(sse_encode({"type": "log", "line": line, "is_err": is_err}))
                        else:
                            self.wfile.write(sse_encode({"type": "log", "line": line, "is_err": is_err}))
                        self.wfile.flush()
                    elif msg[0] == "done":
                        kind, returncode, runtime = msg
                        if returncode == 0:
                            self.wfile.write(sse_encode({"type": "done", "returncode": returncode, "runtime": runtime}))
                        else:
                            # Try to get stderr
                            stderr_tail = ""
                            try:
                                if state.proc and state.proc.stderr:
                                    stderr_tail = state.proc.stderr.read()[-2000:] or ""
                            except Exception:
                                pass
                            self.wfile.write(sse_encode({"type": "error", "message": f"FUSE exited with code {returncode}", "stderr": stderr_tail}))
                        self.wfile.flush()
                        break
            except (BrokenPipeError, ConnectionResetError):
                pass
            return

        if path == "/result":
            # Always allow viewing the cached result. If a new run is in
            # progress, the user can switch to /run to see its progress.
            if not os.path.exists("/tmp/fuse_result.json"):
                self.send_response(302)
                self.send_header("Location", "/")
                self.end_headers()
                return
            runtime = (time.time() - state.start_time) if state.start_time else 0
            panel, code = render_result_panel({}, runtime)
            page = HTML_PAGE.format(progress_or_form="", result_section=panel)
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(page.encode())
            return

        if path == "/img/eq":
            self.serve_file("/tmp/fuse_result_eq.png", "image/png")
            return
        if path == "/img/profiles":
            self.serve_file("/tmp/fuse_result_profiles.png", "image/png")
            return

        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"Not found")

    def serve_file(self, path, content_type):
        try:
            with open(path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    print(f"[server] starting on http://{HOST}:{PORT}", flush=True)
    httpd = http.server.HTTPServer((HOST, PORT), Handler)
    httpd.serve_forever()
