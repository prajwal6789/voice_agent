from src.language_detector import LanguageManager, detect_script, parse_explicit_command


def test_explicit_language_command_switches_immediately():
    manager = LanguageManager()
    decision = manager.observe("Hindi mein baat karo")
    assert decision.language == "hi"
    assert decision.switched


def test_romanized_hindi_requires_two_turns():
    manager = LanguageManager()
    assert manager.observe("mujhe demo chahiye").language == "en"
    decision = manager.observe("aap kaise karte ho")
    assert decision.language == "hi"


def test_script_detection_and_borrowed_word_do_not_flap():
    manager = LanguageManager()
    assert detect_script("नमस्ते, आप कैसे हैं?") == "hi"
    assert manager.observe("Google Calendar integration").language == "en"
    assert parse_explicit_command("English please") == "en"

