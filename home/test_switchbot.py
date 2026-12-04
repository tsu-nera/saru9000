import switchbot


def test_headers_sign_token_time_and_nonce():
    h = switchbot.headers("token", "secret")
    assert h["Authorization"] == "token"
    assert h["t"].isdigit() and len(h["nonce"]) == 32
    assert h["sign"]
