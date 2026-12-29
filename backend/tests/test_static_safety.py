"""The built site is served by a catch-all route: it must never hand out files from outside the site folder."""
from app.main import site_file


def test_site_file_never_leaves_the_site_folder(tmp_path):
    site = tmp_path / "static"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<html></html>")
    (tmp_path / "secret.txt").write_text("JWT_SECRET=x")
    assert site_file(site, "index.html") == (site / "index.html").resolve()
    assert site_file(site, "../secret.txt") is None
    assert site_file(site, "assets/../../secret.txt") is None
    assert site_file(site, "../../../../etc/passwd") is None
    assert site_file(site, "missing.js") is None
