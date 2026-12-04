"""Presales actions usable by an agent or an API adapter."""

from typing import Any

import yaml

from config.settings import ROOT_DIR
from src.conversation_manager import ConversationManager
from src.storage import save_lead, save_meeting


def _knowledge() -> dict[str, Any]:
    return yaml.safe_load((ROOT_DIR / "config/knowledge/presale_knowledge_sheet.yaml").read_text(encoding="utf-8"))


def save_lead_info(conversation: ConversationManager, **fields: Any) -> str:
    conversation.update_entities(fields)
    save_lead(conversation.context.conversation_id, conversation.context.entities)
    return "Thanks. I’ve noted those details for our sales team."


def schedule_meeting(conversation: ConversationManager, preferred_day: str, preferred_time: str, contact_name: str, contact_phone_or_email: str) -> str:
    if not all(value.strip() for value in (preferred_day, preferred_time, contact_name, contact_phone_or_email)):
        raise ValueError("Meeting day, time, name, and contact are required")
    save_meeting(conversation.context.conversation_id, {"preferred_day": preferred_day, "preferred_time": preferred_time, "contact_name": contact_name, "contact": contact_phone_or_email})
    conversation.context.meeting_requested = True
    return "Thanks. I’ve recorded your preferred meeting time and contact details."


def get_sales_contact() -> dict[str, str]:
    return _knowledge()["sales_contact"]


def share_resource(topic: str) -> str:
    resources = _knowledge()["resources"]
    key = "case_studies" if "case" in topic.lower() else "docs"
    return resources[key]


def escalate(reason: str) -> str:
    contact = get_sales_contact()
    return f"I’ll have the sales team help with that. You can reach {contact['name']} at {contact['email']}."

