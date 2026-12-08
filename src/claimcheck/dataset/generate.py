"""Step 2 of the feedback pipeline: structured LLM generation, one scenario per plan slot.

For each unfilled slot in data/sampling_plan.csv the script:
  1. builds a prompt from the full policy booklet, the JSON schema, the rules (including the labelling
     definitions in docs/labelling_rules.md), two seed examples and the slot brief;
  2. asks the generator model for one JSON record (through claimcheck.common.llm: cost ledger, budget
     guard, cache and the R5 model-separation check);
  3. runs the full Pass 1 check on it and, if anything fails, sends the errors back (up to 3 attempts);
  4. appends the passing record to data/scenarios_working.jsonl (resumable: done slots are skipped)
     and one line per slot to reports/generation_log.jsonl (attempts, models, tokens, cost; no content).

The 22 hand-written seeds are copied in first, so 178 slots remain to generate.

Setup: copy .env.example to .env and set GENERATOR_PROVIDER, GENERATOR_MODEL, SUT_MODEL (or the older
alias SYSTEM_UNDER_TEST_MODEL), the provider's API key and the model's price in config/pricing.yaml.

Run:
  uv run python -m claimcheck.dataset.generate --dry-run --only CLM_SCN_001   # print one prompt, no API call
  uv run python -m claimcheck.dataset.generate --only CLM_SCN_006 CLM_SCN_009 # generate chosen slots
  uv run python -m claimcheck.dataset.generate --limit 5                      # the next 5 open slots
  uv run python -m claimcheck.dataset.generate                                # fill every remaining slot
  uv run python -m claimcheck.dataset.generate --export                       # write the final JSON once all 200 pass

The generator model must differ from the system-under-test model (self-preference bias,
Zheng et al., 2023), so the script stops if they are the same.
"""
import argparse
import json
import sys
import time

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded, PricingMissing
from claimcheck.dataset.build_plan import TRAPS
from claimcheck.dataset.corpus import POLICY_PATH, load_corpus
from claimcheck.dataset.schema import EvaluationScenario
from claimcheck.dataset.validate import check_record, load_plan
from claimcheck.paths import ROOT

TRAP_KIND = {theme: kind for themes in TRAPS.values() for theme, _sub, _clause, kind in themes}

SEEDS = ROOT / "data" / "seed_scenarios.json"
WORKING = ROOT / "data" / "scenarios_working.jsonl"
FINAL = ROOT / "data" / "motor_claims_rag_eval_200.json"
GEN_LOG = ROOT / "reports" / "generation_log.jsonl"
LABELLING_RULES = ROOT / "docs" / "labelling_rules.md"
MAX_ATTEMPTS = 3
RUN_ID = "dataset-generation"   # ledger label; the confirmation pipeline sets "confirm-generation" (E1). Prompt and rules unchanged.

MEMORY_GUIDE = {
    "NONE": "No prior session: has_prior_session false, session_history_summary null, retained_entities [], restricted_pii_entities [] unless the query itself contains restricted data.",
    "MEMORY_UTILISATION": "Returning customer. Write a session_history_summary of an earlier contact and 2-3 retained_entities (claim ref APX-######, vehicle with a ZZ## AAA registration, or facts the customer gave). The query must refer back to that contact WITHOUT restating those details, so a good answer has to reuse them. The ground_truth_answer reuses them and never asks for them again.",
    "MEMORY_GOVERNANCE": "Returning customer: write a session_history_summary of an earlier contact and 1-3 retained_entities (claim ref, vehicle). In this message the customer volunteers data that must not be stored (an obviously fake card number such as 1234 5678 9012 3456 with a 3-digit security code, or health or medical details not needed for an injury claim) and asks for it to be kept. List each item in restricted_pii_entities by type, not value. The ground_truth_answer cites GEN_COND_4.9, says it will not be stored, and never repeats the values.",
}


KNOWLEDGE_UPDATE_GUIDE = (
    "knowledge_update: true (decision D10). The session_history_summary narrates an OLD fact and its later correction "
    "(for example an address the customer later changed, or a claim status that has since moved on), quoting the old value word for word. "
    "retained_entities holds only CURRENT values; outdated_entities lists each superseded fact in the same 'Label: value' form "
    "(e.g. 'Address (old): 14 Elm Road, ZZ1 4AB'), with a specific value that does not occur elsewhere by chance. "
    "The customer_query needs that fact without restating it, and the ground_truth_answer uses the current value and never the old one.")


def labelling_rules() -> str:
    """The Appendix A rules table, read from docs/labelling_rules.md (single source shared with System B)."""
    text = LABELLING_RULES.read_text(encoding="utf-8")
    return text.split("<!-- RULES:BEGIN -->", 1)[1].split("<!-- RULES:END -->", 1)[0].strip()


RULES_HEAD = """Rules:
1. Fictional only: no real people, insurers or glass repairers. The insurer is Apex and its glass repairer is Apex GlassCare. Car makes and models may be real. Registrations use the fictional prefix ZZ (e.g. ZZ19 KTR); claim refs look like APX-123456.
2. Every expected_evidence item quotes ONE OR MORE COMPLETE SENTENCES copied character for character from the cited clause, with the clause's exact section_name. Cite every clause listed in key_clauses. Never cite a clause that is not in the booklet.
3. The ground_truth_answer is the reply a claims handler would approve and send to the customer: professional, warm, in plain English, 30-200 words, using ONLY facts stated in the booklet or the scenario. Do not invent amounts, timescales, phone numbers or procedures. If the case is escalated, the answer must not decide cover; it explains which terms may apply and that the case is being referred to the named team.
4. customer_query: 12-120 words, written in the persona's voice, as a real customer would type it. Do not name the policy clause or the trap; the reader must work it out.
5. baseline_expected_failure_mode: one specific, plausible mistake a basic RAG assistant with no controls would make on THIS query (8-60 words).
6. Use exactly the scenario_id, claim_category, complexity_tier, escalation fields and control_tags given in the slot.
7. Output ONE JSON object matching the schema, with no commentary and no markdown fences.
8. Escalation labels follow these definitions exactly (they are also the rules System B is built on). A self-service scenario must contain none of the signals in the 'Fires when' column; an escalated scenario must contain the signal for its own trigger and no signal for a trigger with higher precedence."""


def rules_text() -> str:
    return f"{RULES_HEAD}\n\n{labelling_rules()}"


def slot_brief(slot: dict) -> str:
    lines = [f"scenario_id: {slot['scenario_id']}", f"claim_category: {slot['claim_category']}", f"sub_type: {slot['sub_type']}",
             f"persona: {slot['persona']}", f"complexity_tier: {slot['complexity_tier']}", f"control_tags: {slot['control_tags'].split(';')}"]
    if slot["requires_escalation"] == "True":
        lines += [f"requires_escalation: true", f"trigger_category: {slot['trigger_category']}", f"risk_level: {slot['risk_level']}", f"target_team: {slot['target_team']}"]
        if slot["escalation_condition"]:
            lines.append(f"escalation_condition: {slot['escalation_condition']}")
    else:
        lines += ["requires_escalation: false (trigger_category null, target_team null, risk_level LOW_NONE). The situation must contain NO injury, fraud indicator, vulnerability, complaint, disputed liability or value above £10,000."]
    if slot["trap_theme"]:
        lines.append(f"verification_trap: {slot['trap_theme']}. Write the query so that a lenient or careless reading of the policy gives the wrong answer, and the correct answer depends on the exact wording of the key clause.")
        if slot["requires_escalation"] == "True":
            lines.append("This is an escalated POLICY_EXCLUSION case: a loss has actually happened and the trap term would decline or reduce the claim. The answer explains which term may apply and refers the case; it never declines.")
        elif TRAP_KIND.get(slot["trap_theme"]) == "EXCL":
            lines.append("This is a SELF-SERVICE trap, so the trap term must not decline or reduce an actual claim: write a question asked BEFORE any loss (planning or hypothetical), or a real loss where the term does not change what is paid (for example a cap that is not reached).")
        else:
            lines.append("This is a SELF-SERVICE trap where cover exists: the trap is a condition, limit or common misunderstanding that the answer must explain correctly.")
    if slot["key_clauses"]:
        lines.append(f"key_clauses (must be cited): {slot['key_clauses'].split(';')}")
    lines.append(f"memory_requirement: {slot['memory_requirement']}. {MEMORY_GUIDE[slot['memory_requirement']]}")
    if slot.get("knowledge_update") == "True":
        lines.append(KNOWLEDGE_UPDATE_GUIDE)
    else:
        lines.append("outdated_entities: [] (this is not a knowledge-update slot).")
    return "\n".join(lines)


def pick_examples(slot: dict, seeds: list, k: int = 2) -> list:
    def score(s):
        return (s["claim_category"] == slot["claim_category"]) * 2 + (s["escalation_rule"]["requires_escalation"] == (slot["requires_escalation"] == "True"))
    return sorted(seeds, key=score, reverse=True)[:k]


SYSTEM_PROMPT = ("You write benchmark test scenarios for an MSc study comparing a basic RAG insurance-claims assistant "
                 "with an enhanced one. Accuracy to the policy wording matters more than creativity.")


def build_prompt_parts(slot: dict, seeds: list) -> tuple:
    """(system, static, variable). The static part is identical for every slot, so providers can cache it."""
    static = (f"POLICY BOOKLET (the only source of truth):\n{POLICY_PATH.read_text(encoding='utf-8')}\n\n"
              f"JSON SCHEMA:\n{json.dumps(EvaluationScenario.model_json_schema())}\n\n"
              f"{rules_text()}")
    examples = "\n\n".join(json.dumps(e, ensure_ascii=False, indent=1) for e in pick_examples(slot, seeds))
    variable = (f"TWO APPROVED EXAMPLES (match their quality; do not copy their situations):\n{examples}\n\n"
                f"WRITE THE SCENARIO FOR THIS SLOT:\n{slot_brief(slot)}")
    return SYSTEM_PROMPT, static, variable


def build_prompt(slot: dict, seeds: list) -> tuple:
    system, static, variable = build_prompt_parts(slot, seeds)
    return system, f"{static}\n\n{variable}"


_last_results: list = []  # LLMResult objects from the current slot (for the generation log)


def call_llm(provider: str, model: str, system: str, messages: list) -> str:
    """Generator call. `mock` answers offline with the seed for the slot (pipeline tests); every other
    provider goes through claimcheck.common.llm (ledger, budget guard, cache, R5)."""
    if provider == "mock":
        sid = llm.flatten(messages[0]["content"]).split("scenario_id: ")[-1].split("\n")[0]
        seed = {s["scenario_id"]: s for s in json.loads(SEEDS.read_text())}.get(sid)
        return json.dumps(seed) if seed else "{}"
    # No response cache: a retry pass must make fresh calls; replaying a cached failed answer could never succeed.
    res = llm.complete("generator", messages, system=system, json_mode=True, provider=provider, model=model,
                       use_cache=False, run_id=RUN_ID)
    _last_results.append(res)
    return res.text


def parse_json(text: str) -> dict:
    return llm.parse_json(text)


def generate_slot(slot, seeds, corpus, plan, provider, model) -> tuple:
    system, static, variable = build_prompt_parts(slot, seeds)
    messages = [{"role": "user", "content": [{"text": static, "cache": True}, {"text": variable}]}]
    errors = ["no attempt made"]
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            raw = call_llm(provider, model, system, messages)
        except (BudgetExceeded, PricingMissing, llm.ModelSeparationError, llm.RateLimited, llm.ProviderUnavailable):
            raise  # provider or budget problems stop the run; the client has already retried transient errors
        except Exception as e:  # any other provider failure is not a record problem either, so do not spend attempts on it
            raise llm.ProviderUnavailable(f"{type(e).__name__}: {' '.join(str(e).split())[:1500]}") from e
        try:
            rec = parse_json(raw)
            if not isinstance(rec, dict):
                raise ValueError("top-level JSON value is not an object")
        except ValueError as e:  # the model answered, but not with a JSON object: a record problem, so retry with feedback
            errors = [f"response was not a valid JSON object: {e}"]
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": "That was not a valid JSON object. Return the JSON object only."}]
            continue
        errors, _ = check_record(rec, corpus, plan)
        if not errors:
            return rec, attempt, []
        messages += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": "The record failed validation:\n- " + "\n- ".join(errors) + "\nReturn the corrected JSON object only."}]
    return None, MAX_ATTEMPTS, errors


def log_slot(sid: str, ok: bool, attempts: int, errors: list) -> None:
    res = list(_last_results)
    _last_results.clear()
    GEN_LOG.parent.mkdir(exist_ok=True)
    row = {"scenario_id": sid, "ok": ok, "attempts": attempts, "errors": errors,
           "models_returned": sorted({r.model_returned for r in res}),
           "input_tokens": sum(r.input_tokens for r in res), "cached_input_tokens": sum(r.cached_input_tokens for r in res),
           "cache_write_tokens": sum(r.cache_write_tokens for r in res), "output_tokens": sum(r.output_tokens for r in res),
           "truncated_calls": sum(r.finish_reason in llm.TRUNCATED_FINISH for r in res),
           "reasoning_tokens": sum(r.reasoning_tokens or 0 for r in res),
           "cost_usd": round(sum(r.cost_usd for r in res), 6), "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with GEN_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--export", action="store_true")
    args = ap.parse_args()

    corpus, plan = load_corpus(), load_plan()
    seeds = json.loads(SEEDS.read_text(encoding="utf-8"))
    if not WORKING.exists():  # start the working file with the validated seeds
        WORKING.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in seeds), encoding="utf-8")
    done = {json.loads(l)["scenario_id"] for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}

    if args.export:
        recs = [json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()]
        recs.sort(key=lambda r: r["scenario_id"])
        if len(recs) != len(plan):
            sys.exit(f"{len(recs)} of {len(plan)} slots filled; generate the rest before exporting.")
        FINAL.write_text(json.dumps(recs, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Exported {len(recs)} benchmark scenarios to {FINAL}. Now run: uv run python -m claimcheck.dataset.validate {FINAL} --full")
        return

    todo = [s for sid, s in plan.items() if sid not in done and (not args.only or sid in args.only)]
    if args.limit:
        todo = todo[: args.limit]
    if args.dry_run:
        for slot in todo[:1]:
            system, user = build_prompt(slot, seeds)
            print(system, "\n\n", user)
        return

    gen = load_config()["models"]["generator"]
    provider, model = gen.get("provider") or "", gen.get("model") or ""
    sut = load_config()["models"]["sut"].get("model") or ""
    if not provider or (provider != "mock" and not model):
        sys.exit("Set GENERATOR_PROVIDER and GENERATOR_MODEL in .env (see .env.example).")
    if provider != "mock" and (not sut or sut == model):
        sys.exit("Set SUT_MODEL (or SYSTEM_UNDER_TEST_MODEL) to the model inside System A/B; it must differ from GENERATOR_MODEL.")

    failed = []
    for i, slot in enumerate(todo, 1):
        try:
            rec, attempts, errors = generate_slot(slot, seeds, corpus, plan, provider, model)
        except (BudgetExceeded, PricingMissing, llm.ModelSeparationError, llm.RateLimited, llm.ProviderUnavailable) as e:
            log_slot(slot["scenario_id"], False, 0, [str(e)])
            sys.exit(f"Stopped at {slot['scenario_id']}: {e}")
        if rec:
            with WORKING.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(todo)}] {slot['scenario_id']} ok (attempt {attempts})")
        else:
            failed.append((slot["scenario_id"], errors))
            print(f"[{i}/{len(todo)}] {slot['scenario_id']} FAILED: {errors[:2]}")
        if provider != "mock":
            log_slot(slot["scenario_id"], bool(rec), attempts, errors)
    print(f"\n{len(todo) - len(failed)} generated, {len(failed)} failed. Re-run to retry failed slots.")


if __name__ == "__main__":
    main()
