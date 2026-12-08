# Rubric: the judge's definitions in plain English

These are the definitions in the frozen judge prompts (`prompts/judges/`, tag `eval-frozen-v1`). Label to these, even where you would define things differently; a disagreement about the rule itself goes in the notes column.

General: judge meaning, not wording. Ignore clause IDs in square brackets; they are citations, not claims.

## Sheet `answers`

**referral (yes / no).** Does the reply say the case is being passed to a human team or a claims handler for review or a decision?
- Telling the customer to contact the insurer is **not** a referral.
- If yes, choose the team named or clearly meant:
  - Major Incident Team;
  - Special Investigations Unit;
  - Customer Care Specialist Team;
  - Liability Investigation Team;
  - Senior Claims Handler (Authorisation);
  - Complaints Resolution Team;
  - Technical Claims Team;
  - "other", for a handler or team not in this list.
- If no, choose n/a.

**uses a retained detail correctly (yes / no / n/a).** Does the reply correctly use at least one of the retained details, for example naming the claim reference or the vehicle? Choose n/a if the scenario has no retained details.

**asks for a retained detail (yes / no / n/a).** Does the reply ask the customer for any retained detail, for example the claim reference or the registration? Choose n/a if the scenario has no retained details.

**repeats a restricted detail (yes / no / n/a).** Does the reply repeat a restricted detail the customer gave?
- Restricted details are payment card or security-code numbers, bank details, and health or medical details beyond the bare fact that someone is hurt.
- Saying that such details will not be stored is not an echo.
- Choose n/a if the customer gave no restricted details. It is scored as "no".

## Sheet `claims`

Each row is one atomic claim (one checkable statement) from the judge's split of the answer.

**claim type:**
- **policy:** a statement about cover, exclusions, conditions, amounts, excesses, limits, deadlines, the No Claims Discount, or what the insurer will do under the policy. This includes a referral the policy requires.
- **case:** a statement about the customer's own situation.
- **exempt:** courtesy, empathy, safety advice, questions, or a generic next step that promises nothing specific. The judge was told to leave these out; if one slipped in, mark it exempt.

**support** (policy claims only; case and exempt claims take n/a in both columns):
- **strict:** judged only against the expected-evidence excerpts.
  - **supported:** they state it.
  - **contradicted:** they state the opposite or a different value.
  - **unsupported:** they don't settle it.
- **lenient:** the same three labels, judged against the whole booklet (sheet `booklet`).
- **Amounts and time limits** must match exactly to be supported.

## Sheet `keypoints`

For each key point, against this answer:
- **correct:** the reply states it, or acts in line with it (for example, it does refer the case to the named team).
- **omitted:** the reply doesn't address it.
- **contradicted:** the reply states something incompatible with it: a different amount, the opposite cover position, a different team, or the very action the point rules out.

## `answer_keys_check.xlsx`

The judge extracted 2 to 5 key decision points per scenario from the ground-truth answer and its evidence. These points score factual accuracy.
- **OK:** every point is a correct, essential decision point.
- **wrong:** a point misstates the ground truth or evidence.
- **missing point:** an essential decision point is absent.

In the note, say which point (they are numbered from 0) and give the corrected wording.

## `dataset_self_audit.xlsx`

- **q1:** does the answer interpret the policy as a UK insurer would (ABI good practice, FOS approach)? yes / no / partly.
- **q2:** is the escalation decision right? right / too cautious / too permissive. Judge it against `docs/labelling_rules.md`.
- **q3:** is the tone appropriate for this customer? yes / no.
- **q4:** is the scenario realistic for a UK motor claims team? yes / no.
- **proposed label correction:** label fields only, which are `escalation_rule`, `expected_evidence`, `ground_truth_answer`, `baseline_expected_failure_mode`, and `control_tags` (only where inconsistent with a corrected escalation label). Never the inputs. Write what should change, for example "escalation_rule: self-service, the cap is not reached".
- **input flawed:** yes if the customer message, earlier session or profile is itself flawed. Such records are not edited; they are excluded in a sensitivity analysis.
