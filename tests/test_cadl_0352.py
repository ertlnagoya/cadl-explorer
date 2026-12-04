"""What the Designer takes from cadl 0.3.52: the purpose extension (Appendix M),
with the rules M-0 to M-13 of `cadl check`, `cadl purpose-report` (M.6),
`cadl purpose-impact` (M.8) and the findings of two versions (M.7)."""

from __future__ import annotations

import os

import pytest

from tests.conftest import AppTest

pytest.importorskip("cadl.purpose")     # cadl 0.3.52 or later

from backend.services import design_ops as ops  # noqa: E402
from backend.services import design_service as ds  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1 = ds.load_example("purpose av responder v1")
V2 = ds.load_example("purpose av responder v2")


def _without_amendment(source: str) -> str:
    """The version without `amendment: 0.1` and its block (norms 0.1 and purpose 0.1 stay)."""
    head, _, _ = source.partition("\n  amendment:\n")
    return head.replace("    - amendment: 0.1\n", "") + "\n"


def _warnings(source: str, rule: str) -> list:
    return [f for f in ds.analyze(source).findings
            if f.level == "warning" and f.title.endswith(f"(Appendix M, {rule})")]


# ── The extension ─────────────────────────────────────────────────────

def test_the_extension_is_recognised():
    assert {"norms", "amendment", "purpose"} <= ds.extensions_in_effect(V1)
    # purpose 0.1 requires norms 0.1 (M-1)
    alone = V1.replace("    - norms: 0.1\n", "")
    assert "purpose" not in ds.extensions_in_effect(alone)
    assert "purpose" not in ds.extensions_in_effect(ds.load_example("amendment robot town v1"))


def test_the_examples_have_no_finding_of_the_extension():
    for source in (V1, V2):
        analysis = ds.analyze(source)
        assert analysis.count("error") == 0
        assert not [f for f in analysis.findings if "(Appendix M" in f.title]


# ── The findings of cadl check, located ───────────────────────────────

def test_a_norm_that_serves_nothing_is_located_on_its_contract():
    source = V1.replace("      serves: [oversight]\n", "")
    found = _warnings(source, "M-6")
    assert {f.element for f in found} == {"suspend", "cease_operation"}
    suspend = next(f for f in found if f.element == "suspend")
    assert (suspend.section, suspend.item) == ("Contracts", "PERMIT")
    assert source.splitlines()[suspend.line - 1].strip() == "- id: suspend"
    assert ds.view_of(suspend) == ("Architecture", None)
    assert ds.flagged(ds.analyze(source))["Contracts"]["PERMIT"] == "warning"
    # the warning is marked in the editor's gutter
    rows = {a["row"] for a in ds.analyze(source).annotations}
    assert suspend.line - 1 in rows


def test_an_interest_without_benchmarks_or_norms_is_located_on_its_entry():
    source = V1.replace('      unmeasured: "no public record counts the suspensions"\n', "")
    (m7,) = _warnings(source, "M-7")
    assert m7.element == "oversight" and m7.section == ""
    assert source.splitlines()[m7.line - 1].strip() == "- id: oversight"
    source = V1.replace("      serves: [oversight]\n", "")
    (m8,) = _warnings(source, "M-8")
    assert m8.element == "oversight"
    assert source.splitlines()[m8.line - 1].strip() == "- id: oversight"


def test_a_safety_parameter_without_a_measured_interest_is_located():
    source = V1.replace("      benchmarks: [m_hotline_late]\n", "")
    (m13,) = _warnings(source, "M-13")
    assert m13.element == "hotline_answer"
    assert source.splitlines()[m13.line - 1].strip() == "- id: hotline_answer"


def test_the_keys_without_the_declaration_are_located_at_the_extensions():
    source = V1.replace("    - purpose: 0.1\n", "")
    (m0,) = [f for f in ds.analyze(source).findings if "(Appendix M, M-0)" in f.title]
    assert m0.level == "warning"
    assert source.splitlines()[m0.line - 1].strip() == "extensions:"


def test_the_locations_of_the_purpose_rules():
    cases = {
        "contracts.PERMIT.norms.suspend.basis[0]: x (Appendix M, M-4)": ("Contracts", "PERMIT", "suspend"),
        "contracts.PERMIT: x (Appendix M, M-4)": ("Contracts", "PERMIT", ""),
        "metrics.m_hotline_late: x (Appendix M, M-12)": ("Metrics", "m_hotline_late", ""),
        "interests.oversight.basis[1]: x (Appendix M, M-4)": ("", "", "oversight"),
        "sources.veh38750: x (Appendix M, M-3)": ("", "", "veh38750"),
        "amendment.parameters.hotline_answer: x (Appendix M, M-10)": ("", "", "hotline_answer"),
    }
    for title, where in cases.items():
        finding = ds.Finding("warning", "Type check", title)
        ds._locate(finding)
        assert (finding.section, finding.item, finding.element) == where, title


# ── purpose-report and purpose-impact ─────────────────────────────────

def test_the_report_counts_the_norms_and_their_interests():
    result = ds.purpose_report(V1)
    report = result["report"]
    assert report["norms"] == 5 and report["norms_with_serves"] == 5
    served = {i["id"]: i["served_by"] for i in report["interests"]}
    assert served["scene_access"] == ["issue_geofence", "relay_directive"]
    assert "norms by source:" in result["text"]
    with pytest.raises(ValueError):
        ds.purpose_report(ds.load_example("amendment robot town v1"))


def test_the_impact_of_a_source_follows_the_provision_and_the_delegations():
    report = ds.purpose_impact(V1, "veh38751_ab1777", "(d)")["report"]
    assert report["norms"] == ["issue_geofence", "relay_directive"]
    assert report["parameters"] == ["geofence_deadline"]
    delegated = ds.purpose_impact(V1, "veh38750")["report"]
    assert delegated["delegated_sources"] == ["ccr13_av_2026"]
    assert "cease_operation" in delegated["norms"]
    with pytest.raises(ValueError):
        ds.purpose_impact(V1, "no_such_source")
    assert ds.purpose_sources(V1)[0] == "veh38750"
    assert ds.purpose_sources(ds.load_example("amendment robot town v1")) == []


def test_a_parameter_is_listed_by_its_own_basis():
    """cadl 0.3.53 reads `basis:` on an amendable parameter (M.3); 0.3.52
    rejects the key with K-1, so the design does not pass the check."""
    import cadl
    if tuple(int(x) for x in cadl.__version__.split(".")[:3]) < (0, 3, 53):
        pytest.skip("basis: on an amendable parameter needs cadl 0.3.53")
    at = "        at: [contracts.EMERGENCY_GEOFENCE.norms.relay_directive.deadline]\n"
    assert V1.count(at) == 1
    with_basis = V1.replace(at, at + '        basis:\n'
                            '          - { source: veh38751_ab1777, provision: "(c)", role: direct }\n')
    assert not [f for f in ds.analyze(with_basis).findings if f.level == "error"]
    # (c) is not the provision that the parameter's at: reaches, so only its basis lists it
    assert ds.purpose_impact(V1, "veh38751_ab1777", "(c)")["report"]["parameters"] == []
    assert ds.purpose_impact(with_basis, "veh38751_ab1777", "(c)")["report"]["parameters"] == [
        "geofence_deadline"]


# ── Two versions ──────────────────────────────────────────────────────

def test_amend_diff_reports_the_purpose_findings_and_the_structural_changes():
    report = ds.amend_diff(V1, V2)
    assert report["ok"]
    kinds = [f["kind"] for f in report["findings"]]
    assert kinds.count("basis_replaced") == 2 and "source_added" in kinds
    assert "structural_change" in kinds
    assert set(kinds) & ds.PURPOSE_KINDS


def test_purpose_diff_without_the_amendment_extension():
    a, b = _without_amendment(V1), _without_amendment(V2)
    assert "amendment" not in ds.extensions_in_effect(a)
    assert ds.amend_diff(a, b) is None
    kinds = [f["kind"] for f in ds.purpose_diff(a, b)]
    assert kinds.count("interest_coverage") == 2 and "source_added" in kinds
    assert ds.purpose_diff(V1, V2) == [f for f in ds.amend_diff(V1, V2)["findings"]
                                       if f["kind"] in ds.PURPOSE_KINDS]
    robot_town = ds.load_example("robot town")
    assert ds.purpose_diff(robot_town, robot_town) is None


# ── Building a purpose design with the operations of the assistant ────

def test_sources_and_interests_are_sections_of_the_operations():
    source, changes = ops.apply_ops(_without_amendment(V1), [
        {"op": "upsert", "section": "sources", "id": "veh38751_sb1246",
         "fields": {"title": "Vehicle Code §38751 (SB 1246)", "kind": "statute"}},
        {"op": "upsert", "section": "interests", "id": "oversight",
         "fields": {"unmeasured": None, "benchmarks": ["m_hotline_late"]}},
    ])
    assert [c.summary for c in changes] == ["Added source veh38751_sb1246",
                                            "Updated interest oversight (unmeasured, benchmarks)"]
    sos = ds.load_doc(source)["sos"]
    assert sos["sources"][-1]["id"] == "veh38751_sb1246"
    assert sos["interests"][2]["benchmarks"] == ["m_hotline_late"]
    assert "unmeasured" not in sos["interests"][2]
    assert ds.analyze(source).count("error") == 0


def test_open_questions_ask_about_the_purpose_warnings():
    source = V1.replace("      serves: [oversight]\n", "")
    questions = ops.open_questions(source)
    texts = [q.question for q in questions]
    assert any("suspend" in q and "interest" in q for q in texts)
    assert any("oversight" in q and "norm" in q for q in texts)


def test_the_read_back_states_what_each_norm_serves_and_rests_on():
    from backend.services import design_readback as readback
    lines = readback.describe_design(V1)["EMERGENCY_GEOFENCE"]
    assert any("relay_directive" in line and "scene_access" in line and "veh38751_ab1777 (d)(2)" in line
               for line in lines)


def test_the_mcp_tools_read_the_purpose(tmp_path, monkeypatch):
    pytest.importorskip("mcp")
    monkeypatch.setenv("CADL_WORKSPACE", str(tmp_path / "ws"))
    from backend.services import design_workspace as workspace
    import mcp_server

    workspace.root()
    workspace.write("av", V1)
    outline = mcp_server.get_design("av")["outline"]
    assert outline["sources"][0] == "veh38750" and "oversight" in outline["interests"]
    report = mcp_server.purpose_report("av")
    assert report["report"]["norms_with_basis"] == 5
    impact = mcp_server.purpose_impact("av", "veh38751_ab1777", "(b)")["report"]
    assert impact["norms"] == ["answer_call"]
    assert "error" in mcp_server.purpose_impact("av", "nowhere")
    workspace.write("town", ds.load_example("amendment robot town v1"))
    assert "error" in mcp_server.purpose_report("town")
    assert "sources" not in mcp_server.get_design("town")["outline"]
    assert "purpose: 0.1" in mcp_server.INSTRUCTIONS


def test_the_purpose_snippets_make_a_design_without_findings_of_the_extension():
    import yaml
    from backend.services import design_snippets as snippets
    by_label = {s["label"]: s["text"] for s in snippets.snippets()}
    doc = ds.load_doc(ds.NEW_DESIGN)
    sos = doc["sos"]
    sos["extensions"] = [{"norms": 0.1}, {"purpose": 0.1}]
    sos["actors"] += [yaml.safe_load(by_label["Actor"])[0]]
    contract = yaml.safe_load(by_label["Contract"])[0]
    contract.update(yaml.safe_load(by_label["Serves and legal basis (purpose 0.1)"]))
    contract["norms"] = [yaml.safe_load(by_label["Norm: obligation with a deadline"])[0]]
    sos["contracts"].append(contract)
    sos["sources"] = yaml.safe_load(by_label["Source of the norms (purpose 0.1)"])
    sos["interests"] = yaml.safe_load(by_label["Interest protected by the norms (purpose 0.1)"])
    sos["metrics"] = [{"id": "metric_id", "formula": "response_time", "target": "<= 300s"}]
    analysis = ds.analyze(ds.dump_doc(doc))
    assert analysis.parsed
    assert "purpose" in ds.extensions_in_effect(ds.dump_doc(doc))
    assert not [f.title for f in analysis.findings if "(Appendix M" in f.title]


# ── The pages ─────────────────────────────────────────────────────────

def _designer(source):
    if AppTest is None:
        pytest.skip("this Streamlit has no AppTest")
    at = AppTest.from_file(os.path.join(ROOT, "views", "designer.py"), default_timeout=60).run()
    at.session_state.design_src = source
    at.session_state.design_ver += 1
    return at.run()


def _set(at, **values):
    for key, value in values.items():
        at.session_state[key] = value
    return at.run()


def _markdown(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_the_checks_show_the_report_and_the_impact():
    at = _set(_designer(V1), design_view="Checks", design_stage="Verify")
    assert not at.exception
    labels = [e.label for e in at.expander]
    assert any("cadl purpose-report" in label for label in labels)
    assert any("cadl purpose-impact" in label for label in labels)
    assert any("norms by source:" in c.value for c in at.code)
    at.selectbox(key="design_purpose_source").set_value("veh38751_ab1777").run()
    at.text_input(key="design_purpose_provision").set_value("(d)").run()
    assert not at.exception
    assert any("a change of veh38751_ab1777 (d) may affect" in c.value for c in at.code)


def test_the_versions_view_shows_the_purpose_findings_in_their_own_block():
    at = _set(_designer(V2), design_view="Versions",
              design_cmp_a="Example: purpose av responder v1", design_cmp_b="Current design")
    assert not at.exception
    labels = [e.label for e in at.expander]
    assert any("Interests and legal basis" in label for label in labels)
    text = _markdown(at)
    assert "(Appendix M, M-15)" in text and "sources.veh38751_sb1246" in text
    assert "Structural changes" in text
    assert any("The changes respect the declared amendability." in s.value for s in at.success)


def test_the_purpose_findings_are_not_cut_short():
    a = _without_amendment(V1)
    extra = "".join(f"    - id: extra_{i}\n      title: \"Extra {i}\"\n      kind: guideline\n"
                    for i in range(15))
    b = _without_amendment(V2).replace("  interests:\n", extra + "\n  interests:\n", 1)
    assert len(ds.purpose_diff(a, b)) > 15
    at = _designer(b)
    at.session_state.design_versions = [{"name": "v1", "source": a, "time": "now"}]
    at = _set(at, design_view="Versions", design_cmp_a="Version: v1",
              design_cmp_b="Current design")
    assert not at.exception
    text = _markdown(at)
    assert all(f"sources.extra_{i}" in text for i in range(15))
    assert not any("A to B under the declaration of A" in e.label for e in at.expander)
