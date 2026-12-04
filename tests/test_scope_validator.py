from src.scope_validator import ScopeValidator


def test_scope_validator_redirects_pricing_and_allows_product_questions():
    validator = ScopeValidator()
    result = validator.check_input("How much does it cost?", "en")
    assert not result.in_scope
    assert result.category == "pricing"
    assert "pricing" in result.redirect_text.lower()
    assert validator.check_input("What integrations do you support?", "en").in_scope


def test_scope_validator_guards_output():
    verdict = ScopeValidator().check_output("We can deploy within 3 days for $500.", "en")
    assert not verdict.allowed
    assert verdict.category in {"pricing", "timeline"}

