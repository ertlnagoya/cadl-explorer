"""What the Designer takes from cadl 0.3.55 and 0.3.56: the shared form of the
Solidity norms monitor (0.3.55), and the interests and legal basis that
`cadl norms-eval` writes with the verdict of a norm (0.3.56, Appendix M, M.9)."""

from __future__ import annotations

import io
import zipfile

import pytest

cadl = pytest.importorskip("cadl")
if tuple(int(x) for x in cadl.__version__.split(".")[:3]) < (0, 3, 56):
    pytest.skip("interests and basis in the verdicts need cadl 0.3.56", allow_module_level=True)

from backend.services import design_runtime as runtime  # noqa: E402
from backend.services import design_service as ds  # noqa: E402

LATE = ('{"t": 0, "messages": [{"from": "RESPONDER", "to": "REMOTE_OPERATOR", '
        '"name": "emergency_call"}]}\n{"t": 45, "end": true}\n')


def _answer_call(example):
    out = runtime.norms_eval(ds.load_example(example), LATE, "RESPONDER_HOTLINE")
    assert not out.get("failure"), out.get("failure")
    norms = {n["id"]: n for n in out["report"]["norms"]}
    return norms["answer_call"]


def test_a_verdict_has_the_interests_and_basis_of_its_version():
    v1 = _answer_call("purpose av responder v1")
    assert v1["verdict"] == "violated"
    assert v1["serves"] == ["realtime_contact"]
    assert v1["basis"][0]["source"] == "veh38751_ab1777"
    assert v1["basis"][0]["provision"] == "(b)(1)(B)"
    v2 = _answer_call("purpose av responder v2")
    assert v2["basis"][0]["source"] == "veh38751_sb1246"


def test_without_purpose_a_verdict_has_no_such_keys():
    src = ds.load_example("norms robot delivery")
    contract = ds.norms_contracts(src)[0]
    trace = '{"t": 0}\n{"t": 10, "end": true}\n'
    out = runtime.norms_eval(src, trace, contract)
    assert not out.get("failure"), out.get("failure")
    assert all("serves" not in n and "basis" not in n for n in out["report"]["norms"])


def test_the_solidity_monitor_is_shared():
    assert runtime.supports_shared_solidity_monitor()
    z = zipfile.ZipFile(io.BytesIO(ds.export_codegen_zip(ds.load_example("norms robot delivery"),
                                                         "solidity")))
    monitor = z.read("DeliverySlaNormsMonitor.sol").decode()
    assert "contract CadlNormsMonitorFactory" in monitor
