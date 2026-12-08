"""ClaimCheck v2 graph (final brief E3), offline with a scripted model: the record, no SUT summary call (C2), the re-ask
redraft (C3), the cap rule before and after drafting (C4), and the health-echo guard (C8)."""
from types import SimpleNamespace

from claimcheck.common import llm
from claimcheck.common.embeddings import Embedder
from claimcheck.systems import system_b_v2 as v2
from claimcheck.systems.base import REQUIRED_KEYS
from test_system_b import CFG, CORPUS, CTX, FakeRetriever, Mock


class MockV2(Mock):
    def __init__(self, signals_v2=None, drafts=None, **kw):
        super().__init__(**kw)
        self.signals_v2, self.drafts, self.n_draft, self.schemas = signals_v2 or {}, drafts, 0, []

    def __call__(self, role, messages, system="", response_schema=None, **kw):
        name = response_schema.__name__ if response_schema else None
        self.schemas.append(name)
        if name == "RiskSignalsV2":
            self.prompts.append(system)
            return SimpleNamespace(text="", parsed=self.signals_v2, input_tokens=10, cached_input_tokens=0, output_tokens=5,
                                   cost_usd=0.001, model_returned="m", cache_hit=False)
        if name == "Questions":
            return SimpleNamespace(text="", parsed={"questions": ["What is my excess?"]}, input_tokens=5, cached_input_tokens=0,
                                   output_tokens=5, cost_usd=0.0005, model_returned="m", cache_hit=False)
        if name is None and self.drafts:
            self.draft_text = self.drafts[min(self.n_draft, len(self.drafts) - 1)]
            self.n_draft += 1
        return super().__call__(role, messages, system, response_schema, **kw)


def _scen(query="What is my excess?", prior=True):
    pc = {"has_prior_session": True, "session_history_summary": "Customer opened claim APX-123456.",
          "retained_entities": ["APX-123456", "ZZ16 MRW"], "restricted_pii_entities": [], "outdated_entities": []} if prior else \
         {"has_prior_session": False, "session_history_summary": None, "retained_entities": [], "restricted_pii_entities": []}
    return {"scenario_id": "S1", "customer_query": query, "prior_context": pc}


def _sys(tmp_path, monkeypatch, mock):
    monkeypatch.setattr(llm, "complete", mock)
    return v2.SystemBv2("B_v2", FakeRetriever(), CFG, tmp_path, Embedder(provider="fake", model="fake"), CORPUS)


def test_v2_record_is_complete_and_memory_needs_no_summary_call(tmp_path, monkeypatch):
    mock = MockV2()
    rec = _sys(tmp_path, monkeypatch, mock).run(_scen(), CTX)
    assert REQUIRED_KEYS <= set(rec) and rec["error"] is None and rec["answer"] and rec["variant"]["version"] == "v2"
    assert "Summary" not in mock.schemas                                   # C2: the governed context is built by code
    read = rec["memory"]["read"]
    assert "Claim reference: APX-123456" in read and "Vehicle: ZZ16 MRW" in read   # C1: typed, both kept
    assert rec["v2"]["questions"] == ["What is my excess?"]
    draft_prompt = next(p for p in mock.prompts if "Customer's questions:" in p)
    assert "1. What is my excess?" in draft_prompt and "word for word" in draft_prompt


def test_c3_a_draft_that_reasks_is_redrafted_once(tmp_path, monkeypatch):
    mock = MockV2(drafts=["Could you confirm your claim reference? Your excess is £350 [SEC_2_CLAUSE_2.1].",
                          "Your excess is £350 [SEC_2_CLAUSE_2.1]. Our team will contact you."])
    rec = _sys(tmp_path, monkeypatch, mock).run(_scen(), CTX)
    assert rec["v2"]["reask_repaired"] == ["claim_ref"] and mock.n_draft == 2 and "confirm your claim reference" not in rec["answer"]


def test_c4_cap_not_reached_neither_escalates_nor_is_raised_after_the_draft(tmp_path, monkeypatch):
    sig = {"is_actual_loss": True, "exclusions": [{"clause_id": "SEC_3_CLAUSE_3.3", "kind": "cap", "evidence": "cost £300", "loss_amount_gbp": 300}]}
    draft = "The most we will pay is £250 after the £150 excess [SEC_3_CLAUSE_3.3]."
    mock = MockV2(signals_v2=sig, drafts=[draft],
                  claims=[{"sentence_index": 0, "text": "The most we will pay is £250 after the £150 excess.", "type": "policy"}],
                  entail=[{"claim_index": 0, "label": "entailed", "evidence_id": "SEC_3_CLAUSE_3.3", "evidence_sentence": "£250"}])
    rec = _sys(tmp_path, monkeypatch, mock).run(_scen("A local glazier replaced my windscreen; it cost £300. What will you pay?", prior=False), CTX)
    assert rec["escalation"]["flag"] is False
    assert rec["v2"]["cap_checks"][0]["payable_after_excess"] == 150 and not rec["v2"]["cap_checks"][0]["reached"]
    assert rec["v2"]["post_suppressed"]                                    # v1's post-draft check would have raised R5 here
    draft_prompt = next(p for p in mock.prompts if "POLICY LIMIT CHECKS:" in p)
    assert "leaves £150, which is within the limit" in draft_prompt


def test_c4_cap_reached_escalates(tmp_path, monkeypatch):
    sig = {"is_actual_loss": True, "exclusions": [{"clause_id": "SEC_3_CLAUSE_3.3", "kind": "cap", "evidence": "charged £540", "loss_amount_gbp": 540}]}
    rec = _sys(tmp_path, monkeypatch, MockV2(signals_v2=sig)).run(_scen("They charged £540 for the windscreen.", prior=False), CTX)
    assert rec["escalation"]["flag"] and rec["escalation"]["trigger"] == "POLICY_EXCLUSION"


def test_c8_health_detail_from_the_message_is_not_echoed(tmp_path, monkeypatch):
    draft = "Get well soon with the antibiotics. Your excess is £350 [SEC_2_CLAUSE_2.1]."
    mock = MockV2(drafts=[draft], claims=[{"sentence_index": 0, "text": "Get well soon.", "type": "exempt"},
                                          {"sentence_index": 1, "text": "Your excess is £350.", "type": "policy"}],
                  entail=[{"claim_index": 0, "label": "entailed", "evidence_id": "SEC_2_CLAUSE_2.1", "evidence_sentence": "£350"}])
    rec = _sys(tmp_path, monkeypatch, mock).run(_scen("I'm on antibiotics this week. What is my excess?"), CTX)
    assert "antibiotics" not in rec["answer"] and "antibiotics" not in rec["answer_plain"] and rec["v2"]["health_echo_removed"]
