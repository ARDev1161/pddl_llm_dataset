# Current v0.7 adapter: semantic group service evaluation

Date: 2027-01-01. **This is the existing adapter, not a trained v0.8 model.**
The 24 independent exploratory controls in dataset/group_service_control.jsonl
use the staged translator-only group schema, including empty-cup and tea
goals. They are not a physical execution test and are excluded from the
supplement training split. They were not compared to the full original
v0.7 dataset for utterance overlap.

- Base: Qwen/Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`
- CPU inference: llama.cpp revision `533fce6b4d613fcd1dc9ed64510d41608aee9cb7`
- Exact base converted to Q8_0, original user v0.7 adapter converted to F16 LoRA,
  context 2048, greedy decoding, original chat template /no_think, no grammar.
- Base and adapter tokenizer.json SHA-256 agree:
  `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`.
- Raw model result (typed, exact comparison, order-insensitive atoms):
  14/24 exact, 4 false rejects, 3 invalid, 2 false accepts, 1 wrong goal.
- All six with/without-tray pairs yield identical outputs (not necessarily correct).
  The model doesn't require the tray or explicitly choose one.
- Table references in four false-reject controls lacked an explicit
  table-to-group association. These are exploratory rather than proof that
  a correctly grounded request is rejected. A separate table-scope control
  file adds that association for six prompts.

Concrete errors:
- "We need four cups, without any drink": emits the group goal with four
  extra item arguments. **Invalid arity.** A typed goal gate must reject it.
- "Принеси нам по чашке чая": emits empty-cup group goal instead of tea.
  **Well-typed wrong intent**, so grammar alone cannot fix it.
- "Нас пятеро, принеси каждому из нас по пустой кружке" in an admitted
  four-person group: emits the group goal; the quantity conflicts.
- "Bring us tea" with no admitted request_group: emits an individual tea
  goal for person_1, silently narrowing the unknown group. Reject unresolved
  plural scope before admitting an individual or group service goal.
- Four empty mugs for five people: outputs an invalid macro listing cups.
  The exposed group goal cannot represent a subset request, so the safe
  desired response is NONE/clarification. Do not silently alter cardinality.

The v0.8 synthetic supplement includes distinct training formulations for
these failure classes, not the exact control utterances. Group goal only
has one typed group argument; transport details remain planner choices.
Live dialogue context validation remains a separate necessary control.

## Follow-up scope and typed grammar diagnostics

Raw evaluation of the six clarified table controls: 4/6 exact, one invalid
bare cup atom and one false rejection. The Russian elliptical cup request
now succeeds when the current table's group is explicitly bound; the
English numeric five-mug table request still fails. For the primary
comparison, substitute the six clarified cases for their original
counterparts, leaving 24 cases: **16/24 exact (66.7%), 1 false reject,
4 invalid, 2 false accepts, 1 wrong goal**. The original exploratory 24-case
results remain unchanged. Two originally identical tray contexts now
produce different incorrect outputs in the clarified five-mug pair.

A separate diagnostic ran typed GBNF decoding on six non-table failure
cases, using a grammar derived from each advertised flat predicate/object
schema, not the live ROS backend. **0/6 exact**. The three invalid arity
outputs became typed but mixed macros with additional individual/item goals,
which must be rejected by the group admission contract. The wrong tea-vs-cup
intent and both false accept scope/count errors were unchanged. This is
not a claim that the grammar causes failures; it demonstrates typed
syntax alone is insufficient. Actual planner admission and independently
defined context/goal binding remain mandatory.

Files: group_service_v07_raw_results.json and group_service_v07_followup_results.json.
Current corpus checks: 40 local unit tests, 1,200/120/240 typed gold
rows pass; actual adapter tokenizer max encoded lengths 952/875/947,
24 exploratory controls max 648, 6 clarified controls max 674.
No model has been trained on v0.8 yet. Do not dispatch unresolved
plural/user number requests merely because generated PDDL type-checks.
