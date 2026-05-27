from apps.api.app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("RecForge123!")
    assert verify_password("RecForge123!", hashed)


def test_access_token_roundtrip() -> None:
    token = create_access_token("123")
    payload = decode_access_token(token)
    assert payload["sub"] == "123"
