"""Japanese for the notes and witness explanations of `cadl norms-check`."""

from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path

import pytest

from backend.plotting.sequence import sequence_svg, trace_protocol
from views import _cadl_ja as ja

# texts as cadl 0.3.43 to 0.3.56 write them (cadl/norms_check.py)
NOTES = [
    "ROBOT[1..N] has 1 member(s) in the instance because --members does not give its size; "
    "the answers hold for that size only: give --members ROBOT=n to check more",
    "'ROBOT[1].length * ROBOT[1].width > 6' is not linear (a product of two quantities): "
    "ROBOT[1].length, ROBOT[1].width take the integers -1..7, a domain assumed from the "
    "literals of the predicate (as --domain ROBOT[1].length=-1..7); the answers hold only for "
    "traces whose numbers for them are such integers. Give --domain to choose another one",
    "index i is not bound; it is bound to 1 (use --bindings i=n)",
    "--members ROBOT=2: ROBOT is declared with 4 members; the answers (\"violable: no\" among "
    "them) hold for instances with 2 of them only",
    "--bindings j: the contract does not use the name j; the binding has no effect",
    "the index of ROBOT[k] is not bound: it matches every member, as in norms-eval",
    "ROBOT[3..4] belong to the domain of a quantifier or aggregate but not to the instance "
    "(--members): in the model they have no value",
    "ROBOT[*].load takes the integers 0..3 of --domain and the values that are not numbers: "
    "the answers hold for traces in which its numbers are such integers",
    "the 2 instances start at observations that the environment chooses, in any order, and "
    "share the observations, the message events and the quantities; each ends at an "
    "observation of its own",
    "the 3 instances start together at the first observation (--starts together) and share "
    "the observations, the message events and the quantities; each ends at an observation of "
    "its own (traces whose instances start at different observations are not covered)",
    "an instance that starts at observation s has at most 8 - s + 1 observations (the horizon "
    "8 is shared): a later start leaves a shorter instance, and a larger --horizon covers "
    "longer ones",
    "'max(a, b) * (c) > 3' is not linear (BinaryOp in arithmetic): a takes the integers 0..3, "
    "a domain assumed from the literals of the predicate (as --domain a=0..3); the answers "
    "hold only for traces whose numbers for it are such integers. Give --domain to choose "
    "another one",
    "no_entry: limit: 10 keeps a count from 0 to 11 per instance, which multiplies the number "
    "of states by up to 12",
]
EXPLANATIONS = [
    "replayed from the strategy of PRISM",
    "every instance that runs to the horizon violates the norm; this is the one without "
    "messages and without values",
    "at observation 3 every choice of the environment that activates the norm leads to a "
    "state from which every continuation that runs to the horizon violates it; this trace "
    "takes one of them and continues without messages and values",
    "after 2 observation(s) both norms are in force; keeping keep_out violates must_enter",
    "the strategy did not reach the state",
]


@pytest.fixture
def japanese(monkeypatch):
    monkeypatch.setattr(ja, "japanese", lambda: True)


@pytest.mark.parametrize("text", NOTES)
def test_every_note_of_norms_check_has_japanese(japanese, text):
    out = ja.note(text)
    assert out != text and not any(w in out for w in ("the answers", "instance", "Give"))


@pytest.mark.parametrize("text", EXPLANATIONS)
def test_every_witness_explanation_has_japanese(japanese, text):
    assert ja.explanation(text) != text


def test_the_names_and_numbers_are_kept(japanese):
    out = ja.note(NOTES[1])
    assert "'ROBOT[1].length * ROBOT[1].width > 6'" in out and "2 つの量の積" in out
    assert "-1..7" in out and "--domain ROBOT[1].length=-1..7" in out
    assert ja.note(NOTES[0]).count("ROBOT") == 3
    assert ja.claim("over_capacity activated") == "over_capacity が発効する"
    assert "keep_out を守ると must_enter に違反します" in ja.explanation(EXPLANATIONS[3])


def test_an_unknown_form_and_english_are_left_as_they_are(japanese, monkeypatch):
    assert ja.note("a note of a later cadl") == "a note of a later cadl"
    assert ja.claim("over_capacity reviewed") == "over_capacity reviewed"
    monkeypatch.setattr(ja, "japanese", lambda: False)
    assert ja.note(NOTES[0]) == NOTES[0] and ja.claim("x activated") == "x activated"


def test_the_sequence_diagram_takes_its_words():
    records = [{"t": 0}, {"t": 1, "state": "A", "end": True}]
    words = {"no message": "メッセージなし", "state": "状態", "end": "トレースの終わり",
             "no actor": "（アクターなし）"}
    steps = trace_protocol(records, words=words)["steps"]
    assert [s["content"] for s in steps] == ["t = 0: メッセージなし", "t = 1 · 状態 A · トレースの終わり"]
    assert "（アクターなし）" in sequence_svg({"steps": steps}, words=words)
    assert "(no actor)" in sequence_svg({"steps": steps})
    assert "まだ" in sequence_svg({"steps": []}, words={"no steps": "まだステップがありません"})


def test_a_reason_of_cadl_in_arithmetic(japanese):
    assert "算術の中の BinaryOp" in ja.note(next(n for n in NOTES if "BinaryOp" in n))


def test_the_count_of_a_large_limit(japanese):
    out = ja.note(next(n for n in NOTES if ": limit: " in n))
    assert out.startswith("no_entry：limit: 10 では") and "その内容が起きた回数を 0 から 11 まで" in out
    assert "最大で 12 倍" in out


def _form(node, built=None):
    """The text of a string or f-string, with {} for each value put in.

    Anything else is built elsewhere; its source goes into `built`.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
    if built is not None:
        built.add(ast.unparse(node))
    return None


def _fstrings(node):
    return {f for x in ast.walk(node) if isinstance(x, ast.JoinedStr) for f in [_form(x)]}


def _forms_of_norms_check(path):
    """The notes and witness explanations that cadl/norms_check.py can write.

    A note is the text given to `_note` or `notes.append`, or an f-string in
    the "notes" of the report (with the lists named there); an explanation is
    the fourth argument of `_witness` or a text put in "explanation".
    """
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    notes, explanations, built = set(), set(), set()
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        lists = {}
        for n in ast.walk(func):
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                lists.setdefault(n.targets[0].id, set()).update(_fstrings(n.value))
        for n in ast.walk(func):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args:
                if n.func.attr == "_note" or (n.func.attr == "append"
                                              and getattr(n.func.value, "attr", "") == "notes"):
                    notes.add(_form(n.args[0], built))
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_witness" and len(n.args) > 3:
                explanations.add(_form(n.args[3], built))
            if isinstance(n, ast.Dict):
                for k, v in zip(n.keys, n.values):
                    if isinstance(k, ast.Constant) and k.value == "notes":
                        notes |= _fstrings(v)
                        for name in ast.walk(v):
                            if isinstance(name, ast.Name):
                                notes |= lists.get(name.id, set())
                    if isinstance(k, ast.Constant) and k.value == "explanation":
                        explanations.add(_form(v, built))
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript) \
                    and getattr(n.targets[0].slice, "value", None) == "explanation":
                explanations.add(_form(n.value, built))
    return notes - {None}, explanations - {None}, built


def _matches(form, samples):
    pattern = ".*".join(re.escape(part) for part in form.split("{}"))
    return any(re.fullmatch(pattern, s) for s in samples)


def test_every_form_of_the_installed_cadl_has_japanese():
    """A note or explanation that a newer cadl adds or rewords fails here.

    Each form must match one of NOTES or EXPLANATIONS, which the tests above
    check have Japanese; add the new text there and its form to _cadl_ja.py.
    """
    spec = importlib.util.find_spec("cadl.norms_check") if importlib.util.find_spec("cadl") else None
    if spec is None or not spec.origin:
        pytest.skip("cadl is not installed")
    notes, explanations, built = _forms_of_norms_check(spec.origin)
    # fewer would mean that cadl writes them in another way, which this test misses
    assert len(notes) >= 11 and len(explanations) >= 5
    # the texts that are not strings where they are noted: `_note(text)` keeps
    # its argument, and a report passes on the notes of its model (`note`, the
    # loop variable) and the explanation given to `_witness` (`explain`); a
    # new name here is a text this test cannot read, so look at it in cadl
    assert built <= {"text", "note", "explain"}
    assert [f for f in sorted(notes) if not _matches(f, NOTES)] == []
    assert [f for f in sorted(explanations) if not _matches(f, EXPLANATIONS)] == []
