import os
import sys

from langgraph.types import Command

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from check_agent import check_one  # noqa: E402
from orchestrator import build_graph  # noqa: E402
from registry import load_real  # noqa: E402

FULL = {"family": {"transport": "difficult"}, "teacher": {"math": "struggling"},
        "staff": {"tutoring": "none"}}

GOOD_AGENT2 = '''
def run(state):
    return {"barrier_report": {"confirmed": [{"factor": "transport", "source": "family_survey"}]}}
'''
BAD_AGENT2 = '''
def run(state):
    return {"barrier_report": {"hypotheses": [{"factor": "pedagogical", "reason": "possible dyslexia"}]}}
'''
ALWAYS_FAILS_VALIDATOR = '''
def run(state):
    return {"validation": {"passed": False, "issues": ["always fails"]}}
'''


def make_pkg(tmp_path, monkeypatch, pkg, files):
    d = tmp_path / pkg
    d.mkdir()
    (d / "__init__.py").write_text("")
    for name, code in files.items():
        (d / f"{name}.py").write_text(code)
    monkeypatch.syspath_prepend(str(tmp_path))


def drive_to_plan_lock(graph):
    cfg = {"configurable": {"thread_id": "R"}, "recursion_limit": 50}
    graph.invoke({"case_id": "R"}, cfg)
    graph.invoke(Command(resume={"action": "approve"}), cfg)
    graph.invoke(Command(resume=FULL), cfg)
    graph.invoke(Command(resume={"action": "validate"}), cfg)
    return cfg


def test_no_agents_folder_means_all_stubs(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    overrides, sources = load_real(package="no_such_pkg", forced=set())
    assert overrides == {} and set(sources.values()) == {"stub"}


def test_real_agent_is_picked_up_and_force_stub_wins(tmp_path, monkeypatch):
    make_pkg(tmp_path, monkeypatch, "pkg_a", {"agent2": GOOD_AGENT2})
    overrides, sources = load_real("pkg_a", forced=set())
    assert "agent2" in overrides and sources["agent2"] == "real" and sources["agent3"] == "stub"
    overrides, sources = load_real("pkg_a", forced={"agent2"})
    assert overrides == {} and sources["agent2"] == "stub"


def test_broken_files_fall_back_to_stubs_instead_of_crashing(tmp_path, monkeypatch, capsys):
    make_pkg(tmp_path, monkeypatch, "pkg_b", {
        "agent1": "def run(state:\n",                          # syntax error
        "agent2": "import library_that_is_not_installed\n",    # missing dependency
        "agent3": "x = 1\n"})                                  # no run()
    overrides, sources = load_real("pkg_b", forced=set())
    assert overrides == {} and sources["agent1"] == sources["agent2"] == sources["agent3"] == "stub"
    out = capsys.readouterr().out
    assert "agent1" in out and "library_that_is_not_installed" in out and "no run" in out


def test_real_agent_runs_in_the_graph_and_gets_an_audit_entry(tmp_path, monkeypatch):
    make_pkg(tmp_path, monkeypatch, "pkg_c", {"agent2": GOOD_AGENT2})   # returns no audit itself
    graph = build_graph(load_real("pkg_c", forced=set())[0])
    cfg = drive_to_plan_lock(graph)
    snap = graph.get_state(cfg)
    assert snap.next == ("plan_lock",)
    assert "agent2" in [a["node"] for a in snap.values["audit"]]
    assert snap.values["barrier_report"]["confirmed"][0]["factor"] == "transport"


def test_loop_cap_still_works_with_a_real_validator(tmp_path, monkeypatch):
    make_pkg(tmp_path, monkeypatch, "pkg_d", {"validator": ALWAYS_FAILS_VALIDATOR})  # no counter inside
    graph = build_graph(load_real("pkg_d", forced=set())[0])
    cfg = drive_to_plan_lock(graph)
    snap = graph.get_state(cfg)
    assert snap.next == ("plan_lock",)                     # did not loop forever
    assert snap.values["validator_runs"] == 3
    assert snap.tasks[0].interrupts[0].value["escalated"] is True


def test_check_agent_pass_fail_and_missing(tmp_path, monkeypatch):
    make_pkg(tmp_path, monkeypatch, "pkg_e", {"agent2": GOOD_AGENT2, "validator": ALWAYS_FAILS_VALIDATOR})
    ok, _ = check_one("agent2", "pkg_e")
    assert ok
    make_pkg(tmp_path, monkeypatch, "pkg_f", {"agent2": BAD_AGENT2})
    ok, msgs = check_one("agent2", "pkg_f")
    assert not ok and any("dyslexia" in m for m in msgs)
    ok, msgs = check_one("agent4", "pkg_e")
    assert not ok and "not found" in msgs[0]
