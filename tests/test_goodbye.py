from src.agent import is_goodbye


def test_goodbye_phrases_are_detected():
    assert is_goodbye("Thanks, goodbye")
    assert not is_goodbye("नमस्ते, मैं आपके प्रोडक्ट के बारे में जानना चाहता हूँ")


def test_goodbye_detection_does_not_match_embedded_words():
    assert not is_goodbye("Can you explain the buyback policy?")

