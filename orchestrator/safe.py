"""Safe agent runner: one bad LLM call must never kill the demo.

For every agent call:
  1. run it with a timeout            (NAJDA_AGENT_TIMEOUT seconds, default 30)
  2. check its output against schemas.py
  3. on an error or invalid output: retry ONCE, telling the agent what was wrong (state["contract_errors"])
  4. on a timeout: skip the retry (a second wait would stall the demo)
  5. still failing: use the stub's mock JSON and record it, so the UI can show "fallback used"
Set NAJDA_STRICT=1 while developing: no fallback, the error is raised so you see the real problem.
"""
import concurrent.futures as cf
import os

from pydantic import ValidationError

from schemas import OUTPUT_MODELS, check

_POOL = cf.ThreadPoolExecutor(max_workers=16, thread_name_prefix="agent")


def timeout_seconds():
    return float(os.getenv("NAJDA_AGENT_TIMEOUT", "30"))


def strict():
    return os.getenv("NAJDA_STRICT", "") == "1"


def _errors(e):
    if isinstance(e, ValidationError):
        return [f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]
    return [f"{type(e).__name__}: {e}"]


def attempt(name, fn, state, timeout):
    """One try. Returns (clean_output, errors, timed_out)."""
    future = _POOL.submit(fn, state)
    try:
        out = future.result(timeout=timeout)
    except cf.TimeoutError:
        return None, [f"timed out after {timeout:g}s"], True
    except Exception as e:
        return None, _errors(e), False
    if not isinstance(out, dict):
        return None, ["the agent must return a dict"], False
    if name in OUTPUT_MODELS:
        try:
            return check(name, out), [], False          # clean: contract keys only, defaults filled in
        except ValidationError as e:
            return None, _errors(e), False
    return dict(out), [], False


def run_safely(name, fn, fallback, state, log):
    """Returns (output, audit_notes, fallback_record_or_None)."""
    timeout = timeout_seconds()
    notes = []
    out, errs, timed_out = attempt(name, fn, state, timeout)
    if out is None and not timed_out:
        notes.append(log(name, "system", event="retry", errors=errs))
        out, errs, timed_out = attempt(name, fn, {**state, "contract_errors": errs}, timeout)
    if out is not None:
        return out, notes, None
    if strict():
        raise RuntimeError(f"agent '{name}' failed: {errs}")
    fb = fallback(state)
    fb = check(name, fb) if name in OUTPUT_MODELS else dict(fb)
    return fb, notes, {"agent": name, "errors": errs}
