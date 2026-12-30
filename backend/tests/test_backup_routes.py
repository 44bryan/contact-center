from tests.test_api import API, admin, client  # noqa: F401


def test_a_new_backup_key_is_offered_once_and_the_file_can_be_downloaded(client, admin, tmp_path, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    from app.core.reports import decrypt_backup
    assert client.post(f"{API}/backups/new-key").status_code == 401
    key = client.post(f"{API}/backups/new-key", headers=admin).json()["key"]
    assert len(key) == 44
    s = get_settings()
    monkeypatch.setattr(s, "backup_key", key)
    monkeypatch.setattr(s, "backup_dir", str(tmp_path))
    made = client.post(f"{API}/backups/run", headers=admin)
    assert made.status_code == 200
    rec = made.json()
    got = client.get(f"{API}/backups/{rec['id']}/download", headers=admin)
    assert got.status_code == 200 and b"attachment" in got.headers["content-disposition"].encode()
    assert decrypt_backup(got.content, key, rec["sha256"])  # a real, readable backup
    assert client.get(f"{API}/backups/{rec['id']}/download").status_code == 401
