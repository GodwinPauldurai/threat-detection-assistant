from aegis_coverage.query_types import PROSE, RAW_STRING, classify_query_type


def test_registry_path_is_raw_string():
    assert classify_query_type(r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run") == RAW_STRING


def test_encoded_command_line_is_raw_string():
    assert classify_query_type("powershell -enc SQBFAFgAIAAoAE4AZQB3AC0ATwBiAGoA") == RAW_STRING


def test_short_log_fragment_is_raw_string():
    assert classify_query_type("logon type 9 NTLM") == RAW_STRING


def test_prose_sentence_is_prose():
    assert classify_query_type("An attacker is reading memory from the process that caches logon secrets.") == PROSE


def test_prose_question_is_prose():
    assert classify_query_type("How do we detect remote execution over the admin share?") == PROSE


def test_longer_unpunctuated_description_is_still_prose():
    assert classify_query_type("rundll32 spawned a child process and then made an outbound connection") == PROSE
