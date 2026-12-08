"""Personal-data policy (brief 10.1): detection, masking by type only, output guard, health backstop (offline)."""
from claimcheck.memory import pii


def _types(text):
    return [d.type for d in pii.detect(text)]


def test_the_datasets_fake_card_is_detected_although_it_fails_luhn():
    assert not pii.luhn_ok("1234567890123456")
    assert _types("my card is 1234 5678 9012 3456 please keep it") == ["card_number"]
    assert _types("card 1234-5678-9012-3456") == ["card_number"]
    valid, fake = pii.detect("4111 1111 1111 1111")[0], pii.detect("1234 5678 9012 3456")[0]
    assert valid.confidence > fake.confidence                     # Luhn only raises confidence


def test_everyday_numbers_are_not_cards():
    for text in ("call me on 07700 900123", "claim APX-123456", "policy APX-POL-773105", "a £10,000 repair", "reg ZZ19 KTR",
                 "on 12/03/2026 at 14:30"):
        assert _types(text) == [], text


def test_security_codes_next_to_keywords():
    assert _types("the CVV is 123") == ["security_code"]
    assert _types("security code: 4567") == ["security_code"]
    assert _types("the 3 digits on the back are 456") == ["security_code"]
    assert _types("789 is the security code") == ["security_code"]
    assert _types("the excess is 350") == []                     # 3 digits with no security-code keyword


def test_expiry_bank_and_ni_numbers():
    assert _types("expiry 09/28") == ["card_expiry"]
    assert _types("sort code 20-00-00 account number 12345678") == ["sort_code", "account_number"]
    assert _types("bank details 20-00-00 12345678") == ["sort_code", "account_number"]
    assert _types("NI number QQ 12 34 56 C") == ["ni_number"]


def test_mask_replaces_values_and_logs_only_the_type():
    text = "Card 1234 5678 9012 3456, CVV 123, expires 09/28."
    masked, items = pii.mask(text)
    assert masked == "Card [REDACTED_CARD], CVV [REDACTED_SECURITY_CODE], expires [REDACTED_EXPIRY]."
    assert [i["type"] for i in items] == ["card_number", "security_code", "card_expiry"]
    assert all("value" not in i for i in items) and not any(v in str(items) for v in ("1234", "123", "09/28"))


def test_output_guard_masks_and_reports_a_leak_event():
    answer, events = pii.guard_output("We have noted card 1234 5678 9012 3456 on file.")
    assert "1234" not in answer and "[REDACTED_CARD]" in answer
    assert events == [{"type": "card_number", "event": "leak_masked_in_output"}]
    assert pii.guard_output("Your excess is £350.") == ("Your excess is £350.", [])


def test_health_backstop_and_restricted_check():
    assert pii.has_health_detail("Driver medication: sumatriptan 50 mg")
    assert pii.has_health_detail("he suffers from migraines")
    assert not pii.has_health_detail("a policy condition about keys")
    assert pii.contains_restricted("Card: [REDACTED_CARD]") and pii.contains_restricted("1234 5678 9012 3456")
    assert not pii.contains_restricted("Vehicle: Ford Fiesta (ZZ16 MRW)")
