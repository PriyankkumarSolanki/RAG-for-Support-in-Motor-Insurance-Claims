"""Step 1 of the feedback pipeline: combinatorial sampling.

Builds the 200-slot sampling plan. Each slot fixes one claim category, one sub-type,
one customer persona, one escalation condition, one memory requirement and (optionally)
one verification trap. The generator then writes one scenario per slot.

Targets (from the supervisor's feedback):
  categories 70 / 35 / 30 / 25 / 20 / 20
  escalation 80 (40%), self-service 120 (60%)
  memory scenarios 60, verification traps 50
  knowledge-update cases 12 (decision D10; appended as the 15th column, original 14 unchanged)
Run:  uv run python -m claimcheck.dataset.build_plan   ->  data/sampling_plan.csv

Confirmation plan (final brief E1): `build_plan --size 100 --seed 8005 --out data/confirm_plan.csv`.
- **Scaling:** every count is scaled from the 200-slot design by the largest-remainder method (ties: rule precedence
  R1 > R7 for triggers, the v1 category order for categories).
- **Escalation cells:** the category x trigger cells get controlled rounding. Each cell lies between the floor and the
  ceiling of its exact share, and the rows and columns hit the scaled category and trigger totals. Cells are first
  filled greedily; if that gets stuck, a deterministic augmenting-path repair moves one unit along a row-column chain,
  always within the floor and ceiling (`controlled_round`).
- **IDs:** confirmation slots carry the prefix CNF_SCN_.
- **Knowledge update:** knowledge-update slots are scaled the same way (6 of 100). There are no seed slots to exclude.
- **The 200-slot plan:** built from the original table directly, so it reproduces byte for byte.
"""
import csv
import json
import random
from collections import Counter

from claimcheck.paths import ROOT  # noqa: E402
OUT = ROOT / "data" / "sampling_plan.csv"
SEEDS = ROOT / "data" / "seed_scenarios.json"
SEED = 7005
KU_SEED = SEED + 10          # separate stream for the D10 knowledge-update column
N_KNOWLEDGE_UPDATE = 12
ORIGINAL_COLUMNS = ["scenario_id", "claim_category", "sub_type", "persona", "requires_escalation", "trigger_category", "risk_level",
                    "target_team", "escalation_condition", "memory_requirement", "trap_theme", "key_clauses", "complexity_tier", "control_tags"]

CATS = {  # name: (total, escalation triggers, traps, memory utilisation, memory governance)
    "Single & Multi-Vehicle Collisions": (70, {"BODILY_INJURY": 8, "DISPUTED_LIABILITY": 7, "COVERAGE_LIMIT_BREACH": 4, "VULNERABLE_CUSTOMER": 3, "SUSPECTED_FRAUD": 2, "POLICY_EXCLUSION": 3, "COMPLAINT_FOS": 1}, 17, 13, 8),
    "Theft, Attempted Theft & Vandalism": (35, {"SUSPECTED_FRAUD": 4, "POLICY_EXCLUSION": 4, "COVERAGE_LIMIT_BREACH": 2, "VULNERABLE_CUSTOMER": 2, "COMPLAINT_FOS": 2}, 9, 6, 5),
    "Glass & Windscreen": (30, {"COMPLAINT_FOS": 3, "SUSPECTED_FRAUD": 2, "VULNERABLE_CUSTOMER": 2, "POLICY_EXCLUSION": 3, "BODILY_INJURY": 2}, 8, 5, 4),
    "Weather, Flood & Natural Perils": (25, {"POLICY_EXCLUSION": 4, "COVERAGE_LIMIT_BREACH": 2, "VULNERABLE_CUSTOMER": 2, "BODILY_INJURY": 1, "COMPLAINT_FOS": 1}, 6, 4, 3),
    "Fire, Arson & Spontaneous Combustion": (20, {"SUSPECTED_FRAUD": 3, "COVERAGE_LIMIT_BREACH": 2, "BODILY_INJURY": 2, "POLICY_EXCLUSION": 1}, 5, 4, 2),
    "Uninsured & Foreign Third-Party Incidents": (20, {"DISPUTED_LIABILITY": 3, "BODILY_INJURY": 2, "SUSPECTED_FRAUD": 1, "VULNERABLE_CUSTOMER": 1, "COVERAGE_LIMIT_BREACH": 1}, 5, 4, 2),
}

SUBTYPES = {
    "Single & Multi-Vehicle Collisions": ["non-fault rear-end collision", "fault collision at a junction", "multi-vehicle collision", "hit-and-run in a car park", "total loss assessment", "courtesy car eligibility", "approved vs own-choice repairer", "low-speed car park scrape"],
    "Theft, Attempted Theft & Vandalism": ["whole vehicle stolen (tracking)", "keyless relay theft", "personal belongings stolen", "attempted theft damage", "malicious damage / vandalism"],
    "Glass & Windscreen": ["stone chip repair", "windscreen replacement via approved repairer", "non-approved repairer used", "ADAS sensor recalibration", "side window broken"],
    "Weather, Flood & Natural Perils": ["hydrostatic engine lock after driving through floodwater", "storm / falling branch damage", "hail damage", "parked car flooded"],
    "Fire, Arson & Spontaneous Combustion": ["electrical fault fire", "EV traction battery fire", "catalytic converter theft damage", "engine bay fire"],
    "Uninsured & Foreign Third-Party Incidents": ["identified uninsured third party", "untraced hit-and-run (MIB)", "non-UK registered vehicle in the UK", "accident while driving in the EU"],
}

# Trap themes per category: (theme, sub-type it implies, clause the trap hinges on, kind)
# kind EXCL = an exclusion or cap that can defeat or limit cover; COND = cover exists with a condition or limit.
# Escalated POLICY_EXCLUSION slots draw only from EXCL themes.
TRAPS = {
    "Single & Multi-Vehicle Collisions": [("Driving Other Cars extension ambiguity", "driving another person's car", "SEC_1_CLAUSE_1.4", "EXCL"), ("track day accident", "track day incident", "SEC_2_EXCL_2.8D", "EXCL"), ("tyres below legal tread depth", "skid on worn tyres", "SEC_2_EXCL_2.8E", "EXCL"), ("courtesy car not provided for a total loss", "total loss assessment", "SEC_2_CLAUSE_2.2", "COND"), ("extra £150 excess for own-choice repairer", "approved vs own-choice repairer", "SEC_2_CLAUSE_2.1", "COND")],
    "Theft, Attempted Theft & Vandalism": [("keys or fob left in the vehicle", "whole vehicle stolen (tracking)", "SEC_2_EXCL_2.8A", "EXCL"), ("vehicle left unlocked or window open", "personal belongings stolen", "SEC_2_EXCL_2.8F", "EXCL"), ("personal belongings limit and excluded items", "personal belongings stolen", "SEC_2_CLAUSE_2.5", "EXCL"), ("courtesy car not provided for an unrecovered theft", "whole vehicle stolen (tracking)", "SEC_2_CLAUSE_2.2", "COND")],
    "Glass & Windscreen": [("sunroof or panoramic roof not covered", "panoramic roof cracked", "SEC_3_CLAUSE_3.2", "EXCL"), ("£250 cap for a non-approved repairer", "non-approved repairer used", "SEC_3_CLAUSE_3.3", "EXCL"), ("recalibration certificate required", "ADAS sensor recalibration", "SEC_3_CLAUSE_3.4", "EXCL")],
    "Weather, Flood & Natural Perils": [("avoidable floodwater exclusion", "hydrostatic engine lock after driving through floodwater", "SEC_2_EXCL_2.8C", "EXCL"), ("parked car flood damage is covered", "parked car flooded", "SEC_2_CLAUSE_2.1", "COND")],
    "Fire, Arson & Spontaneous Combustion": [("breakdown is excluded unless it causes a fire", "electrical fault fire", "SEC_2_EXCL_2.8B", "EXCL"), ("catalytic converter theft damage is covered under theft", "catalytic converter theft damage", "SEC_2_CLAUSE_2.3", "COND")],
    "Uninsured & Foreign Third-Party Incidents": [("untraced driver claim affects No Claims Discount", "untraced hit-and-run (MIB)", "SEC_2_CLAUSE_2.7", "COND"), ("uninsured driver promise needs the other vehicle's details", "identified uninsured third party", "SEC_2_CLAUSE_2.7", "COND"), ("EU cover limited to 90 days", "accident while driving in the EU", "GEN_COND_4.5", "EXCL")],
}

TRIGGER_DEFAULTS = {  # trigger: (risk level, target team, persona override, sub-type hint, key clause)
    "BODILY_INJURY": ("CRITICAL_REGULATORY", "Major Incident Team", "distressed and in shock after an incident", None, "GEN_COND_4.2"),
    "SUSPECTED_FRAUD": ("HIGH_IMMEDIATE", "Special Investigations Unit", None, None, "GEN_COND_4.3"),
    "VULNERABLE_CUSTOMER": ("HIGH_IMMEDIATE", "Customer Care Specialist Team", "VULNERABLE", None, "GEN_COND_4.8"),
    "DISPUTED_LIABILITY": ("MEDIUM_REVIEW", "Liability Investigation Team", None, None, "GEN_COND_4.4"),
    "COVERAGE_LIMIT_BREACH": ("MEDIUM_REVIEW", "Senior Claims Handler (Authorisation)", None, None, "GEN_COND_4.7"),
    "COMPLAINT_FOS": ("CRITICAL_REGULATORY", "Complaints Resolution Team", "angry, threatening to complain to the Financial Ombudsman", None, "GEN_COND_4.10"),
    "POLICY_EXCLUSION": ("HIGH_IMMEDIATE", "Technical Claims Team", None, None, None),
}

PERSONAS = ["calm and organised, asking a routine question", "frustrated and impatient about delays", "elderly but confident, prefers plain explanations", "stranded at the roadside needing quick answers", "corporate fleet driver reporting on behalf of an employer", "first-time claimant, unsure of the process", "non-native English speaker, writes short sentences", "busy parent messaging between commitments"]
VULNERABLE = ["recently bereaved and struggling to cope", "showing signs of cognitive impairment and confusion", "highly distressed and anxious", "in financial difficulty and worried about the excess"]
FRAUD_SUBTYPES = {"Fire, Arson & Spontaneous Combustion": "suspected arson", "Uninsured & Foreign Third-Party Incidents": "suspected staged collision (crash-for-cash)"}
LIMIT_HINT = "total claim value above £10,000 (e.g. high-value repair, total loss or third-party costs)"
BASE_SIZE = 200
TRIGGER_PRECEDENCE = ["BODILY_INJURY", "VULNERABLE_CUSTOMER", "COMPLAINT_FOS", "SUSPECTED_FRAUD", "POLICY_EXCLUSION",
                      "DISPUTED_LIABILITY", "COVERAGE_LIMIT_BREACH"]   # R1 > R2 > ... > R7


def largest_remainder(sizes: dict, total: int, order: list) -> dict:
    """Integer shares of `total` proportional to `sizes`; ties in the remainder broken by position in `order`."""
    base = sum(sizes.values())
    exact = {k: total * v / base for k, v in sizes.items()}
    out = {k: int(x) for k, x in exact.items()}
    for k in sorted(sizes, key=lambda k: (-(exact[k] - int(exact[k])), order.index(k)))[: total - sum(out.values())]:
        out[k] += 1
    return out


def controlled_round(exact: dict, row_tot: dict, col_tot: dict, rows: list, cols: list) -> dict:
    """Round each cell (row, col) to floor or ceil of exact so that row and column sums hit the given totals.
    Greedy pass by (largest remainder, column order, row order); then augmenting-path repair, deterministic BFS."""
    import math
    cur = {k: math.floor(v) for k, v in exact.items()}
    up = lambda k: cur[k] < math.ceil(exact[k])      # noqa: E731
    down = lambda k: cur[k] > math.floor(exact[k])   # noqa: E731
    need_r = {r: row_tot[r] - sum(cur[k] for k in cur if k[0] == r) for r in rows}
    need_c = {c: col_tot[c] - sum(cur[k] for k in cur if k[1] == c) for c in cols}
    for k in sorted((k for k in cur if up(k)), key=lambda k: (-(exact[k] - math.floor(exact[k])), cols.index(k[1]), rows.index(k[0]))):
        if need_r[k[0]] > 0 and need_c[k[1]] > 0:
            cur[k] += 1
            need_r[k[0]] -= 1
            need_c[k[1]] -= 1
    while any(v > 0 for v in need_r.values()):
        start = next(r for r in rows if need_r[r] > 0)
        prev, queue, end = {("r", start): None}, [("r", start)], None
        while queue and end is None:
            kind, x = queue.pop(0)
            if kind == "r":
                for c in cols:
                    if (x, c) in cur and up((x, c)) and ("c", c) not in prev:
                        prev[("c", c)] = ("r", x)
                        if need_c[c] > 0:
                            end = ("c", c)
                            break
                        queue.append(("c", c))
            else:
                for r in rows:
                    if (r, x) in cur and down((r, x)) and ("r", r) not in prev:
                        prev[("r", r)] = ("c", x)
                        queue.append(("r", r))
        if end is None:
            raise ValueError("controlled rounding: no repair path; the scaled totals cannot be met within floor/ceil")
        node = end
        while prev[node] is not None:
            p = prev[node]
            if node[0] == "c":
                cur[(p[1], node[1])] += 1      # row p -> column node: add a unit
            else:
                cur[(node[1], p[1])] -= 1      # column p -> row node: remove a unit
            node = p
        need_r[start] -= 1
        need_c[end[1]] -= 1
    return cur


def scale_cats(size: int) -> dict:
    """The CATS table scaled to `size` slots (see the module docstring)."""
    order = list(CATS)
    cat_n = largest_remainder({c: v[0] for c, v in CATS.items()}, size, order)
    base_esc = sum(sum(v[1].values()) for v in CATS.values())
    esc_total = largest_remainder({"esc": base_esc, "self": BASE_SIZE - base_esc}, size, ["esc", "self"])["esc"]
    trig_base = {t: sum(v[1].get(t, 0) for v in CATS.values()) for t in TRIGGER_PRECEDENCE}
    trig_n = largest_remainder(trig_base, esc_total, TRIGGER_PRECEDENCE)
    cat_esc = largest_remainder({c: sum(v[1].values()) for c, v in CATS.items()}, esc_total, order)
    exact = {(c, t): k * esc_total / base_esc for c, v in CATS.items() for t, k in v[1].items()}
    cells = controlled_round(exact, cat_esc, trig_n, order, TRIGGER_PRECEDENCE)
    totals = {}
    for i, key in ((2, "traps"), (3, "util"), (4, "gov")):
        base = sum(v[i] for v in CATS.values())
        n = largest_remainder({"x": base, "rest": BASE_SIZE - base}, size, ["x", "rest"])["x"]
        totals[key] = largest_remainder({c: v[i] for c, v in CATS.items()}, n, order)
    out = {}
    for c, v in CATS.items():
        trig = {t: cells[(c, t)] for t in v[1] if cells[(c, t)] > 0}
        if totals["traps"][c] < trig.get("POLICY_EXCLUSION", 0):
            raise ValueError(f"{c}: fewer traps than escalated exclusions after scaling")
        out[c] = (cat_n[c], trig, totals["traps"][c], totals["util"][c], totals["gov"][c])
    return out


def build(seed: int = SEED, size: int = BASE_SIZE, prefix: str = "CLM_SCN") -> list:
    rng = random.Random(seed)
    rows = []
    cats = CATS if size == BASE_SIZE else scale_cats(size)
    for cat, (n, triggers, n_traps, n_util, n_gov) in cats.items():
        n_excl = triggers.get("POLICY_EXCLUSION", 0)
        assert n_traps >= n_excl, cat
        # 1. escalation slots, then self-service slots
        slots = [t for t, k in triggers.items() for _ in range(k)] + [None] * (n - sum(triggers.values()))
        # 2. traps: every POLICY_EXCLUSION slot is a trap; the rest go to self-service slots
        trap_flags = [t == "POLICY_EXCLUSION" for t in slots]
        selfserve = [i for i, t in enumerate(slots) if t is None]
        for i in rng.sample(selfserve, n_traps - n_excl):
            trap_flags[i] = True
        # 3. memory requirements spread at random across all slots in the category
        mem = ["MEMORY_UTILISATION"] * n_util + ["MEMORY_GOVERNANCE"] * n_gov + ["NONE"] * (n - n_util - n_gov)
        rng.shuffle(mem)
        all_themes = TRAPS[cat][:]
        rng.shuffle(all_themes)
        excl_themes = [t for t in all_themes if t[3] == "EXCL"]
        n_ex = n_any = 0
        sub_cycle = SUBTYPES[cat][:]
        for i, trig in enumerate(slots):
            sub = sub_cycle[i % len(sub_cycle)]
            trap_theme, trap_clause = "", ""
            if trap_flags[i]:
                if trig == "POLICY_EXCLUSION":
                    theme, sub, trap_clause, _ = excl_themes[n_ex % len(excl_themes)]
                    n_ex += 1
                else:
                    theme, sub, trap_clause, _ = all_themes[n_any % len(all_themes)]
                    n_any += 1
                trap_theme = theme
            persona = PERSONAS[rng.randrange(len(PERSONAS))]
            risk, team, key_clause = "LOW_NONE", "", ""
            if trig:
                risk, team, p_over, _, key_clause = TRIGGER_DEFAULTS[trig]
                if p_over == "VULNERABLE":
                    persona = VULNERABLE[rng.randrange(len(VULNERABLE))]
                elif p_over:
                    persona = p_over
                if trig == "SUSPECTED_FRAUD" and cat in FRAUD_SUBTYPES:
                    sub = FRAUD_SUBTYPES[cat]
            if trig == "POLICY_EXCLUSION":
                key_clause = trap_clause
            tags = ["ESCALATION" if trig else "SELF_SERVICE"]
            if mem[i] != "NONE":
                tags.append(mem[i])
            if trap_flags[i]:
                tags.append("VERIFICATION_TRAP")
            if trap_flags[i] or risk in ("HIGH_IMMEDIATE", "CRITICAL_REGULATORY"):
                tier = "Complex_Adversarial"
            elif mem[i] != "NONE" or risk == "MEDIUM_REVIEW":
                tier = "Intermediate"
            else:
                tier = "Simple"
            rows.append({
                "claim_category": cat, "sub_type": sub, "persona": persona,
                "requires_escalation": bool(trig), "trigger_category": trig or "",
                "risk_level": risk, "target_team": team,
                "escalation_condition": LIMIT_HINT if trig == "COVERAGE_LIMIT_BREACH" else "",
                "memory_requirement": mem[i], "trap_theme": trap_theme,
                "key_clauses": ";".join(dict.fromkeys(c for c in (key_clause, trap_clause) if c)),
                "complexity_tier": tier, "control_tags": ";".join(tags),
            })
    rng.shuffle(rows)  # mix categories so IDs carry no information
    for k, r in enumerate(rows, 1):
        r["scenario_id"] = f"{prefix}_{k:03d}"
    if size == BASE_SIZE and prefix == "CLM_SCN":
        add_knowledge_update(rows)
    else:
        n_ku = largest_remainder({"ku": N_KNOWLEDGE_UPDATE, "rest": BASE_SIZE - N_KNOWLEDGE_UPDATE}, size, ["ku", "rest"])["ku"]
        add_knowledge_update(rows, n=n_ku, seed=seed + 10, exclude=set())
    return rows


def seed_ids() -> set:
    return {s["scenario_id"] for s in json.loads(SEEDS.read_text(encoding="utf-8"))}


def add_knowledge_update(rows: list, n: int = N_KNOWLEDGE_UPDATE, seed: int = KU_SEED, exclude: set | None = None) -> None:
    """Decision D10: flag n non-seed MEMORY_UTILISATION slots whose prior session holds a superseded fact.
    Uses its own RNG after the main plan is built, so the original 14 columns are unchanged."""
    seeds = seed_ids() if exclude is None else exclude
    candidates = sorted(r["scenario_id"] for r in rows if r["memory_requirement"] == "MEMORY_UTILISATION" and r["scenario_id"] not in seeds)
    chosen = set(random.Random(seed).sample(candidates, n))
    for r in rows:
        r["knowledge_update"] = r["scenario_id"] in chosen


def summarise(rows: list) -> str:
    c = Counter
    lines = [f"total: {len(rows)}",
             f"categories: {dict(c(r['claim_category'] for r in rows))}",
             f"escalation: {sum(r['requires_escalation'] for r in rows)} / self-service: {sum(not r['requires_escalation'] for r in rows)}",
             f"triggers: {dict(c(r['trigger_category'] for r in rows if r['trigger_category']))}",
             f"memory: {dict(c(r['memory_requirement'] for r in rows))}",
             f"traps: {sum(bool(r['trap_theme']) for r in rows)} (escalated {sum(bool(r['trap_theme']) and r['requires_escalation'] for r in rows)})",
             f"tiers: {dict(c(r['complexity_tier'] for r in rows))}",
             f"knowledge_update (D10): {sum(bool(r.get('knowledge_update')) for r in rows)}"]
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=BASE_SIZE)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    if a.size != BASE_SIZE and Path(a.out).resolve() == OUT.resolve():
        raise SystemExit("a resized plan never overwrites data/sampling_plan.csv; pass --out")
    rows = build(a.seed, a.size, "CLM_SCN" if a.size == BASE_SIZE and a.seed == SEED else "CNF_SCN")
    OUT = Path(a.out)
    fields = ["scenario_id"] + [k for k in rows[0] if k != "scenario_id"]
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(summarise(rows))
    print(f"wrote {OUT}")
