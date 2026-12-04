from src.conversation_manager import ConversationManager
from src.storage import init_db
from src.tools import get_sales_contact, save_lead_info, schedule_meeting


def test_tools_persist_lead_and_meeting(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    monkeypatch.setattr("src.storage.get_settings", lambda: type("S", (), {"data_dir": tmp_path})())
    init_db(db)
    conversation = ConversationManager()
    assert "noted" in save_lead_info(conversation, industry="SaaS")
    assert "recorded" in schedule_meeting(conversation, "Monday", "10:00", "Asha", "a@example.com")
    assert get_sales_contact()["email"]

