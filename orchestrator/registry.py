"""Finds the REAL agents your teammates write and swaps them in; everything else stays a stub.

Convention: a teammate adds  agents/<name>.py  containing
    def run(state: dict) -> dict:
        ...return ONLY the contract keys (see schemas.py)

<name> is one of: agent1, survey_check, agent2, agent3, agent4, validator.
A broken or missing file never crashes startup: that agent just stays a stub, and the reason is printed.
Set NAJDA_FORCE_STUBS=agent2,agent4 to force stubs for the demo, even if real files exist.
"""
import importlib
import os

NAMES = ("agent1", "survey_check", "agent2", "agent3", "agent4", "validator")


def load_real(package="agents", forced=None):
    if forced is None:
        forced = {s.strip() for s in os.getenv("NAJDA_FORCE_STUBS", "").split(",") if s.strip()}
    overrides, sources = {}, {}
    for name in NAMES:
        sources[name] = "stub"
        if name in forced:
            continue
        try:
            mod = importlib.import_module(f"{package}.{name}")
        except ModuleNotFoundError as e:
            if e.name in (package, f"{package}.{name}"):
                continue                                   # the file simply is not there yet
            print(f"[registry] {name}: missing dependency '{e.name}', using stub")
            continue
        except Exception as e:                             # syntax error, crash at import, ...
            print(f"[registry] {name}: import failed ({type(e).__name__}: {e}), using stub")
            continue
        run = getattr(mod, "run", None)
        if not callable(run):
            print(f"[registry] {name}: no run(state) function, using stub")
            continue
        overrides[name], sources[name] = run, "real"
    return overrides, sources
