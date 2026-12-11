"""Export: the design, its report, simulator configs, runtime code and analyses."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime

import streamlit as st

from backend.plotting.architecture import architecture_to_dot, regimes_to_dot
from backend.plotting.sequence import participants, sequence_svg
from backend.services import design_graph as graph
from backend.services import design_amend as amend
from backend.services import design_contracts as dcon
from backend.services import design_stamp as stamp
from backend.services import design_readback as readback
from backend.services import design_runtime as runtime
from backend.services import design_service as ds
from backend.services import design_workspace as workspace
from backend.services.cadl_service import MAX_SOURCE_CHARS
from cadl_sim.sos_dsl import build_lifecycle_view, lifecycle_to_dot, monitors_summary
from views._design.common import *  # noqa: F401,F403
from views._design.common import _md
from views._design.cache import *  # noqa: F401,F403
from views._design.cache import _NotCached, _uncached
from views._i18n import t


def _sim_summary(text: str) -> str:
    """The verdict of sim-validate with its counts on one line: "Validation OK: the
    design · SoS: X (Acknowledged) · Actors: 3 · ..."."""
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return " · ".join(lines[:8])


@st.cache_data(show_spinner=False, max_entries=16)
def _sim_validate_kept(source: str) -> dict:
    from backend.services.design_runtime import sim_validate
    return _uncached(sim_validate(source))


def _sim_validate(source: str) -> dict:
    try:
        return _sim_validate_kept(source)
    except _NotCached as e:
        return e.result


def _to_explorer(source: str):
    try:
        ss.custom_cadl = ds.to_explorer_yaml(source)
    except Exception as e:
        ss.design_to_explorer_error = t("Could not convert the design: {e}").format(e=e)
        return
    ss.custom_cadl_a = ""
    ss.explorer_from_designer = True
    ss.design_go_explorer = True


LANGUAGE = {".py": "python", ".sol": "solidity", ".rego": "rego", ".cs": "csharp", ".json": "json",
            ".yaml": "yaml", ".yml": "yaml", ".md": "markdown", ".cedar": "text", ".txt": "text",
            ".toml": "toml", ".sh": "bash"}


def _preview(archive: bytes, target: str):
    """The files of the generated archive, one at a time."""
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        names = [i.filename for i in zf.infolist() if not i.is_dir()]
        if not names:
            return
        with st.expander(t("Look at the generated files") + f" ({len(names)})"):
            key = f"design_code_file_{target}"
            if ss.get(key) not in names:
                ss[key] = names[0]
            name = st.selectbox(t("File"), names, key=key)
            info = zf.getinfo(name)
            text = zf.read(info)[:200_000].decode("utf-8", errors="replace")
            suffix = "." + name.rsplit(".", 1)[-1] if "." in name else ""
            st.code(text, language=LANGUAGE.get(suffix, "text"), line_numbers=True)
            if info.file_size > 200_000:
                st.caption(t("Only the beginning of the file is shown."))


def _to_violations():
    ss.vt_ir_source = "designer"
    ss.design_go_violations = True


def _has_lifecycle(analysis) -> bool:
    contracts = ((analysis.ir or {}).get("institution") or {}).get("contracts") or []
    return any(c.get("lifecycle") for c in contracts)


def export(c):
    source, analysis, file_stem = c.source, c.analysis, c.file_stem
    if ss.pop("design_go_explorer", False):
        st.switch_page("views/explorer.py")
    if ss.pop("design_go_violations", False):
        st.switch_page("views/violations.py")
    if not analysis.ok:
        st.warning(t("The design has errors; generated files may be incomplete."))
    st.markdown(t("**Design**"))
    e1, e2, e3 = st.columns(3)
    e1.download_button(
        t("CADL source (.cadl)"), source, file_name=f"{file_stem}.cadl",
        mime="text/yaml", width="stretch", key="export_cadl")
    e2.download_button(
        t("Simulator IR (JSON)"), ds.export_ir_json(analysis),
        file_name=f"{file_stem}.ir.json", mime="application/json", width="stretch",
        help=t("The same file `cadl sim-ir --format json` produces; the Contract Lifecycle page reads it."))
    e3.download_button(
        t("Simulator IR (YAML)"), ds.export_ir_yaml(analysis),
        file_name=f"{file_stem}.ir.yaml", mime="text/yaml", width="stretch")

    st.markdown(t("**Design report**"))
    r1, r2 = st.columns([2, 3], vertical_alignment="center")
    r1.download_button(
        t("Design report (HTML)"),
        ds.build_report(source, analysis, datetime.now().strftime("%Y-%m-%d %H:%M"),
                        runs=ss.get("design_runs") or []),
        file_name=f"{file_stem}.report.html", mime="text/html", width="stretch",
        type="primary")
    r2.caption(
        t("One page with the checks, diagrams, contracts, protocols and source. "
        "Open it in a browser and print to get a PDF. The graph diagrams are "
        "drawn when the page opens and need a network connection.")
    )

    st.markdown(t("**Simulator config**"))
    s1, s2 = st.columns([2, 3], vertical_alignment="bottom")
    sim_target = s1.selectbox(t("Target"), list(ds.SIM_TARGETS), format_func=ds.SIM_TARGETS.get,
                              key="design_sim_target")
    try:
        sim_config = ds.export_sim_config(source, sim_target)
    except Exception as e:
        s2.error(t("Cannot generate: {e}").format(e=e))
    else:
        s2.download_button(
            t("Download the {target} simulator config").format(target=ds.SIM_TARGETS[sim_target]), sim_config,
            file_name=f"{file_stem}.sim.{sim_target}.txt", width="stretch")
    validated = _sim_validate(source)
    (st.caption if validated["ok"] else st.warning)(
        (":material/check_circle: " if validated["ok"] else ":material/warning: ")
        + t("`cadl sim-validate`:") + " " + _md(_sim_summary(validated["text"])),
        help=validated["text"] or None)

    st.markdown("**" + t("Run in the Explorer") + "**")
    x1, x2 = st.columns([2, 3], vertical_alignment="center")
    x1.button(t("Open this design in the Explorer"), on_click=_to_explorer, args=(source,),
              width="stretch", icon=":material/compare_arrows:")
    x2.caption(t(
        "The Explorer runs a synthetic model of the robot delivery town on this design (as "
        "design B) against a template (design A). It reads only the SoS type, the motivation "
        "profile and ρ; to compare two of your designs, use **Compare two designs** under "
        "**Versions**."))
    if ss.get("design_to_explorer_error"):
        st.error(ss.pop("design_to_explorer_error"))

    st.markdown("**" + t("Run with injected faults") + "**")
    v1, v2 = st.columns([2, 3], vertical_alignment="center")
    v1.button(t("Open this design in the Violation Timeline"), on_click=_to_violations,
              width="stretch", icon=":material/timeline:",
              disabled=not (analysis.parsed and _has_lifecycle(analysis)))
    v2.caption(t(
        "The Violation Timeline runs the SoS-DSL runtime on this design's IR with injected "
        "faults and shows whether the runtime's report names the fault. It needs a contract "
        "with `lifecycle:` and `monitors:`. Its proposals of deadlines and monitor periods come "
        "back to the **Change** stage, where you apply them with the reason for your decision."))

    st.markdown(t("**Runtime code**"))
    extensions = ds.extensions_in_effect(source)
    targets = dict(ds.CODEGEN_TARGETS)
    if "agents" in extensions:
        targets.update(ds.AGENT_CODEGEN_TARGETS)
    c1, c2 = st.columns([2, 3], vertical_alignment="bottom")
    labels = {k: t(v) for k, v in targets.items()}     # translated once, for the selectbox
    if ss.get("design_code_target") not in targets:
        ss.design_code_target = next(iter(targets))
    code_target = c1.selectbox(t("Target"), list(targets),
                               format_func=labels.get, key="design_code_target")
    versions = ()
    if (code_target in runtime.CODEGEN_VERSION_TARGETS and runtime.supports_codegen_versions()):
        from views._design.trace import run_versions
        versions, _ = run_versions(
            source, "design_code", title=t("Versions of the run for this target (amendment 0.1)"),
            time_base=False, caption=t(
                "With the other versions of the run (`cadl codegen --version`, cadl 0.3.36), the "
                "OPA and Solidity norms monitors and the Unity C# lifecycle code hold every "
                "version and follow the version in force that the host names: the key `version` "
                "of an observation (OPA), `setVersion` (Solidity) or `SetVersion` (Unity C#). "
                "Without them, a contract whose running instances switch to this version gets "
                "no monitor, and Unity C# refuses the file. The Python target applies the "
                "versions at run time (`run_versions`)."))
    try:
        code_zip = cached_codegen(source, code_target, versions)
    except Exception as e:
        c2.error(t("Cannot generate: {e}").format(e=e))
    else:
        c2.download_button(
            t("Download the {target} (.zip)").format(target=labels[code_target]), code_zip,
            file_name=f"{file_stem}.{code_target}.zip", mime="application/zip",
            width="stretch")
        _preview(code_zip, code_target)
    notes = []
    if "norms" in extensions:
        if ds.supports_max_states():     # cadl 0.3.32 or later
            notes.append(t("With norms 0.1, the Python runtime includes `norms_monitor.py`, an online "
                         "monitor of the norms and of every `assume` / `guarantee` item. The OPA "
                         "and Solidity targets include a norms monitor per contract "
                         "(`norms_monitor_<contract>.rego`, `<Contract>NormsMonitor.sol`) that "
                         "follows the norms observation by observation (Appendix D, D.5); a "
                         "contract with a quantifier, an aggregate, a wildcard or range reference "
                         "in a norm, a counts-as rule or an `assume:` item gets none. The "
                         "Solidity monitor also refuses `*`, `/`, literals with more than six "
                         "decimals, and a monitor whose code exceeds the size limits of the EVM "
                         "(cadl 0.3.32; temporal operators may be nested and combined in any "
                         "number, but the gas of an observation can then grow with the "
                         "observations inside a window, so a deployment should bound them); the Rego "
                         "monitor refuses `/`. The warnings below say which. Unity C# leaves out "
                         "the items with `within`, `throughout` or `until`."))
        else:
            notes.append(t("With norms 0.1, the Python runtime includes `norms_monitor.py`, an online "
                         "monitor of the norms and of every `assume` / `guarantee` item. The OPA "
                         "and Solidity targets include a norms monitor per contract "
                         "(`norms_monitor_<contract>.rego`, `<Contract>NormsMonitor.sol`) that "
                         "follows the norms observation by observation (Appendix D, D.5); a "
                         "contract with a quantifier, an aggregate, a wildcard or range reference "
                         "in a norm, a counts-as rule or an `assume:` item gets none. The "
                         "Solidity monitor also refuses `*`, `/`, literals with more than six "
                         "decimals, a content with six or more temporal operators, `until` inside "
                         "or around another temporal operator, an operand that joins a nested "
                         "operator with other parts, and a monitor whose code exceeds the size "
                         "limits of the EVM (cadl 0.3.31; `within` and `throughout` may be nested "
                         "at any depth); the Rego "
                         "monitor refuses `/`. The warnings below say which. Unity C# leaves out "
                         "the items with `within`, `throughout` or `until`."))
    if "norms" in extensions and runtime.supports_shared_solidity_monitor():
        notes.append(t("The Solidity norms monitor is in its shared form (cadl 0.3.55): "
                       "`<Contract>NormsMonitor.sol` holds the model in data contracts, one "
                       "implementation and `CadlNormsMonitorFactory`, which creates a clone per "
                       "contract instance (`create(reporter)`). `cadl codegen -t solidity "
                       "--per-instance` generates one monitor per instance, as before 0.3.55."))
    if runtime.supports_codegen_versions() and "regimes" in extensions:
        notes.append(t("Every target follows the current regime (cadl 0.3.36). An observation "
                       "names it with the key `regime` (OPA), as do a policy input (agent "
                       "policies) and a line of the trace of `agents-run`; the orchestrator sets "
                       "it with `setRegime` (Solidity) and the host with `CadlRegimes.Set` (Unity "
                       "C#). A gateway takes the first regime from `--init` and later ones from "
                       "its inbox (`cadl mcp-regime`). While a contract is not in force its clock "
                       "stops and it sees nothing. `amend` is refused where regimes take an "
                       "enforced contract out of force. The regime controller of the Python "
                       "target refuses a transition whose safety invariant does not hold."))
    if runtime.supports_codegen_versions() and "amendment" in extensions:
        notes.append(t("The OPA, Solidity and Unity C# targets follow the versions of the run "
                       "chosen above (cadl 0.3.36); the Python target writes `version.py` and "
                       "applies the versions at run time. cadl refuses, with the reason: in the "
                       "Solidity monitor, versions whose lifecycles or actors differ; at the "
                       "agent boundary (`agents-run`, the gateways), a version whose rule for a "
                       "changed contract is `keep` or `switch` with `in_states:` while an "
                       "instance of that contract runs."))
    if (not runtime.supports_codegen_versions() and runtime.supports_run_versions()
            and ({"regimes", "amendment"} & set(extensions))):
        notes.append(t("cadl leaves out what cannot follow the current regime or version. With a "
                       "warning, it does not generate the OPA and Solidity norms monitors of a "
                       "contract that some regime suspends, or whose running instances switch to "
                       "a version that names `previous:`. It refuses the whole output of Unity "
                       "C# for a file in which a regime suspends a contract with `lifecycle:` or "
                       "`monitors:`, or in which a contract with `lifecycle:` switches to such a "
                       "version, and the outputs of the agent boundary (agent policies, "
                       "`agents-run`, the gateways) for a file in which a regime suspends an "
                       "enforced contract. The Python target follows both: its regime controller "
                       "refuses a transition whose safety invariant does not hold, and with "
                       "amendment 0.1 it writes `version.py` (cadl 0.3.33, 0.3.34)."))
    if "agents" in extensions:
        notes.append(t("The agent policies (agents 0.1) decide the messages at the enforcement "
                     "point; the Cedar policies cover the statically decidable norms only. "
                     "cadl also runs the contract in front of agents: `cadl mcp-gateway` "
                     "decides every tool call of an MCP agent and `cadl a2a-gateway` every "
                     "message of an A2A agent, holding the calls that need approval, and "
                     "`cadl audit-verify` checks their tamper-evident audit log "
                     "([Appendix G]({url}docs/spec/appendix-g-agents), G.8, G.11, "
                     "G.13). The Explorer does not run them.").format(url=SPEC_URL))
    for note in notes:
        st.caption(note)
    monitors = cached_monitor_notes(source, code_target, versions) if "norms" in extensions else None
    if monitors and (monitors["files"] or monitors["warnings"]):
        if monitors["files"]:
            st.caption(t("Norms monitors in this archive:") + " "
                       + ", ".join(f"`{f}`" for f in monitors["files"]) + ".")
        for warning in monitors["warnings"]:
            st.warning(_md(warning), icon=":material/warning:")

    if "stochastic" in extensions:
        st.markdown(t("**Stochastic model (PRISM)**"))
        m1, m2 = st.columns([2, 3], vertical_alignment="bottom")
        m1.caption(t("The `model:` block (stochastic 0.1) as PRISM model and properties files, "
                   "one pair per design, for PRISM or Storm (`cadl model-export`)."))
        try:
            prism = cached_prism(source)
        except Exception as e:
            m2.error(t("Cannot export: {e}").format(e=e))
        else:
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for name, text in prism.items():
                    zf.writestr(name, text)
            m2.download_button(t("Download {n} PRISM files (.zip)").format(n=len(prism)), buffer.getvalue(),
                               file_name=f"{file_stem}.prism.zip", mime="application/zip",
                               width="stretch")

    st.markdown(t("**Analyses**"))
    with st.expander(t("Regime map")):
        try:
            regimes = ds.regime_map(source)
        except Exception as e:
            regimes = None
            st.error(t("Cannot build the regime map: {e}").format(e=e))
        if regimes is None:
            st.caption(t("This design has no top-level `transitions:` between governance regimes."))
        else:
            st.code(regimes["text"], language="text")
            st.download_button(
                t("Regime map (DOT)"), regimes["dot"], file_name=f"{file_stem}.regimes.dot")
    with st.expander(t("IEC 62853 dependability summary")):
        try:
            report = ds.iec62853_report(source)
        except Exception as e:
            st.error(t("Cannot build the summary: {e}").format(e=e))
        else:
            if report.get("disclaimer"):
                st.caption(report["disclaimer"])
            st.json(report, expanded=2)
            st.download_button(
                t("Summary (JSON)"), json.dumps(report, indent=2, ensure_ascii=False),
                file_name=f"{file_stem}.iec62853.json", mime="application/json")
