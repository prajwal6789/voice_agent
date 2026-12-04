from src.conversation_manager import ConversationManager


def test_turns_entities_and_switches_are_retained():
    manager = ConversationManager()
    manager.add_turn("user", "We handle support calls")
    manager.update_entities({"industry": "SaaS", "company_size": None})
    manager.record_switch("en", "hi", "explicit command")
    assert len(manager.context.turns) == 1
    assert manager.context.entities == {"industry": "SaaS"}
    assert manager.current_language == "hi"
    assert manager.to_dict()["language_switches"][0]["to"] == "hi"

