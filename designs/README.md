# Example designs

CADL designs offered under *Example design* on the Designer page.

They are copies of the examples in the upstream CADL repository
(<https://github.com/ertlnagoya/cadl/tree/master/examples>, Apache-2.0),
kept identical to them. `sos_dsl_robot_delivery.cadl`,
`a_sos_robot_delivery.cadl` and `c_sos_taxi_fleet.cadl` were last
synchronised with `cadl` master after ertlnagoya/cadl#26 and #27, which
declare every message of the examples in their interfaces (#26 also adds the
protocol `DeliveryOrder`); `supply_chain.cadl` has not changed upstream
since `cadl-lang` 0.3.14. All four are identical to `cadl-lang` 0.3.31. Any `*.cadl` file
placed here appears in the list.

Three examples of the extensions added in `cadl-lang` 0.3.19 and 0.3.20 are
copies of the upstream files of 0.3.22 (unchanged in 0.3.31):

- `norms_robot_delivery.cadl` (norms 0.1, Appendix F): obligations with a
  contrary-to-duty obligation, a prohibition, a permission, a power and a
  `counts_as:` rule. **Read-back** states the norms; the violation of
  `report_failure` moves the contract to `Violated`, which the **Checks**
  count as a way to reach that state; **Monitoring coverage** counts its
  guarantee as watched by the norms monitor of the generated Python code;
  under **Versions**, comparing two versions with norms shows what the
  amendment does to the norms (`cadl norms-diff`).
- `agents_tool_governance.cadl` (agents 0.1, Appendix G): an LLM agent, tool
  servers and an enforced contract. **Export** offers the agent policies
  (Rego and Cedar). The Designer's **Checks** warn that the SoS has no type.
- `stochastic_robot_delivery.cadl` (stochastic 0.1, Appendix H): a `model:`
  block with two designs. **Export** writes it as PRISM files.

Four examples of the extensions added in `cadl-lang` 0.3.23 to 0.3.25 are
copies of the upstream files of 0.3.25 (unchanged in 0.3.31):

- `games_grounding_robot_delivery.cadl` (games 0.1 and grounding 0.1,
  Appendices I and J): a strategic model whose sanction comes from a norm.
  **Read-back** states the players, profiles, payoffs and equilibrium
  queries; **Checks** shows `cadl norms-indices` and runs `cadl game-check`
  (with the equilibrium maps on request) on a button.
- `grounding_robot_delivery.cadl` (grounding 0.1, Appendix J): information
  items, `shares:` and magnitudes. **Read-back** states the derived indices
  (α̂ = 5/8, β̂ = 1/2, χ = 1/3); the **Checks** keep cadl's warning J-7 that
  the declared β differs from its index.
- `norms_no_double_assignment.cadl` (norms 0.1, F.5): a prohibition with
  quantifiers. Under **Export**, the OPA and Solidity targets warn that this
  contract gets no norms monitor.
- `norms_check_conflict.cadl` (norms 0.1, F.12): norms in conflict, a
  reparation that cannot be kept and a power that is never exercised, which
  `cadl norms-check` under **Checks** finds where PRISM is installed.

Two examples added in `cadl-lang` 0.3.28 are copies of its upstream
files (unchanged in 0.3.31):

- `norms_check_linear.cadl` (norms 0.1, F.12): linear arithmetic, `sum` and
  `avg` without a domain, and a product of two quantities in `no_oversize`,
  whose answers hold only under the domain that cadl assumes from the
  literals. Under **Checks**, give the members `ROBOT=2`; the table marks
  `no_oversize` with `*`.
- `norms_check_starts.cadl` (norms 0.1, F.12): a conflict that needs two
  instances starting at different observations. Under **Checks**, give the
  members `ROBOT=2` and 2 instances; with the starts `together` the
  conflict is not found.

Two examples added in `cadl-lang` 0.3.32 are copies of its upstream files:

- `amendment_robot_town_v1.cadl` and `amendment_robot_town_v2.cadl`
  (amendment 0.1, Appendix K): the robot town of the Course D hands-on with
  its amendable parameters declared under `amendment.parameters` (layer,
  who decides, range, step, the places that hold each value), and version 2
  of its rules (`block_k` 3 → 2). **Versions** lists the declared
  parameters; save one as a version and compare the two to see
  `cadl amend-diff`. The **Checks** keep the warning that OPERATOR is a
  party to no contract.

Two examples added in `cadl-lang` 0.3.34, also copies of upstream files:

- `amendment_norms_v1.cadl` and `amendment_norms_v2.cadl` (norms 0.1 and
  amendment 0.1, K.11): the orders of the robot town; version 2 shortens the
  pickup deadline from 120 s to 90 s from period 2, and an order under way
  switches to it only while it is `Assigned`. Under **Traces**, the traces
  `amendment_norms_v1_a_switch` and `_b_keep` (in `traces/`) are judged with
  version 2 as another version of the run and a period of 3600s, which the
  page fills in from the comment of the file.
- `measurements/amendment_robot_town_v1_measurements.jsonl` (from
  `examples/measurements/amendment_robot_town.jsonl`): measured values of the
  metrics of the robot town, one met, not met and not judged each at least.
  Under **Measurements**, with `amendment_robot_town_v1` open, version 2 is
  chosen and the length of a period is 3600s, which the page fills in for
  this example (the measurements name periods, and the file does not say how
  long one is).

Two examples for `cadl-lang` 0.3.35 and 0.3.36, made from the test data
`tests/data/agents_versions_v1.cadl` and `_v2.cadl` of cadl:

- `agents_versions_v1.cadl` and `agents_versions_v2.cadl` (norms 0.1, agents
  0.1 and amendment 0.1): the agent governance example with two versions.
  Version 2 lets the planner read files from period 2 on; it names no
  `previous:`, so cadl takes version 1 from the effective times (cadl
  0.3.35). Under **Agents**, the trace `agents_versions_v1_a_switch` (in
  `traces/`) is replayed with version 2 and a period of 3600s, which the page
  fills in: the first two calls `read_file` are denied and the last two
  allowed.

Two examples added in `cadl-lang` 0.3.52, copies of its upstream files:

- `purpose_av_responder_v1.cadl` and `purpose_av_responder_v2.cadl` (norms
  0.1, amendment 0.1 and purpose 0.1, Appendix M, M.10): driverless vehicles
  and emergency response officials under California Vehicle Code §38751.
  The files declare the sources the norms rest on (`sources:`), the
  interests the norms protect with the metrics that measure them
  (`interests:`), and for each contract and norm what it serves (`serves:`)
  and its legal basis (`basis:`). Version 2 rests on the SB 1246 version of
  §38751 and adds the acknowledgement of a geofencing message. Under
  **Checks**, `cadl purpose-report` lists the interests and the norms that
  serve them, and `cadl purpose-impact` says what a change of a source may
  affect (for example `veh38751_ab1777` at `(d)`). Under **Versions**, compare
  version 1 (A) with version 2 (B): the section on interests and legal basis
  lists the norms whose basis is replaced while they stay the same (M-15)
  and the norms that now serve an interest (M-14), and the amendment section
  lists two structural changes for `LEGISLATURE` (`amendment.structure`,
  cadl-lang 0.3.51). **Read-back** states what each norm serves and its
  legal basis.

They are upstream examples of the extensions, so they keep their findings
on the **Structure** and **Control structure** views (for example, no
contract of the first two names a decision holder).

`supply_chain.cadl` is left as it is on purpose: it is the example of
findings on the **Control structure** view. MANUFACTURER controls WAREHOUSE
but gets no message back and has no monitor of it (an open loop), and
MANUFACTURER decides for RETAILER without sending it a control action. The
other designs here, apart from the examples of the extensions, have no
findings on that view; on the **Structure** view,
`robot_town.cadl` keeps the note "Nobody decides under DELIVERY_SLA.", since
that contract has no `decision_holder`.

`robot_town.cadl` is a copy of `cadl/robot_town.cadl` in the Robot Town
repository (<https://github.com/ertlnagoya/cadl-robot-town>, Apache-2.0;
last synchronised after ertlnagoya/cadl-robot-town#8, which marks the
deadlines of `DELIVERY_SLA` — its guarantees and its lifecycle — as
amendable in the contract layer),
the starting rules of Course D of the hands-on course
(<https://www.ertl.jp/cadl-spec/docs/handson/robot-town-tutorial>).
`robot_town.constitution.yaml` is a copy of that repository's
`constitution.yaml`: the layer (rule, contract), safety flag, range and step
of each `# @amend:` name. The **Versions** view lists the amendable
parameters, checks them against that constitution (or one you upload) and
amends a value in place, keeping the comments. The steward and the council
of the course write amended versions to `runs/<name>/v1.cadl`, `v2.cadl`,
...; add them all at once under **Versions → Add CADL files as versions**
(they are put in the order of their names) and compare any two there. The
history of the amendable values then also counts, per parameter, the
amendments, the steps moved in all, the largest move and the reversals —
the quantities of Exercise 12-1 of the course. The exercise divides by the
original `step`, so choose the constitution before its step was changed (the
`constitution.yaml` restored with `git checkout`, or **Use the Robot Town
constitution**); a constitution with the changed step counts in that step.

## Traces

`traces/` holds recorded runs of three examples, copies of the upstream files
in `examples/traces/` of `cadl-lang` 0.3.31. The Designer offers them under
**Verify → Traces** (`cadl norms-eval`) and **Verify → Agents**
(`cadl agents-run`) when the design in the editor is that example:

- `norms_robot_delivery_*.jsonl` (a to e): fulfilled, repaired, violated,
  excused and reassigned instances of `DELIVERY_SLA`.
- `norms_no_double_assignment_*.jsonl` (a to c).
- `agents_tool_governance_*.jsonl` (a to c): a hold that is approved, one that
  is rejected and one that times out.
- `agents_versions_v1_a_switch.jsonl`: four calls `read_file` half an hour
  apart, two before and two after version 2 takes effect.
