from config.settings import get_settings, load_scenario


def test_default_settings_and_scenario():
    settings = get_settings()
    assert settings.scenario == "presale"
    scenario = load_scenario()
    assert scenario["name"] == "presale"
    assert "supported_languages" in scenario


def test_context_models_are_serializable():
    from src.models import ConversationContext, Turn

    context = ConversationContext()
    context.turns.append(Turn(role="user", text="Hello"))
    data = context.model_dump()
    assert data["turns"][0]["text"] == "Hello"

