"""Copy this file to agents/<agent name>.py (agent1, agent2, agent3, agent4, validator) and fill in run().

Rules
- Return ONLY the contract keys for your agent (see schemas.py). The orchestrator adds the audit entry
  and the loop counters itself, so do not return audit, status or validator_runs.
- Do not import orchestrator.py (it imports you).
- No need to catch your own errors: the orchestrator times you out, retries you once and falls back to
  mock JSON. On the retry, state["contract_errors"] lists what was wrong with your previous output.
- Test before you commit:  python check_agent.py <agent name>
"""


def run(state: dict) -> dict:
    raise NotImplementedError
