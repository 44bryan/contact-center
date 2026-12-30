from tests.test_api import API, admin, client  # noqa: F401


def test_controlled_mode_limits_uploads_to_text_unless_the_hospital_opts_in(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "app_mode", "sandbox")  # any mode other than demo is a controlled environment
    files = {"file": ("scan.png", b"not really an image", "image/png")}
    blocked = client.post(f"{API}/knowledge/upload", headers=admin, files=files, data={"title": "x"})
    assert blocked.status_code == 415 and "ALLOW_RICH_UPLOADS" in blocked.text
    monkeypatch.setenv("ALLOW_RICH_UPLOADS", "true")
    allowed = client.post(f"{API}/knowledge/upload", headers=admin, files=files, data={"title": "x"})
    assert allowed.status_code != 415   # it gets past the gate and is refused for what it is (not a readable image)
