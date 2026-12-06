from win_dev_doctor.checks.dotfiles_secrets import DotfilesSecretsCheck, scan_dotfiles_for_secrets
from win_dev_doctor.models import Status


def test_scan_dotfiles_detects_plaintext_without_exposing_secret(tmp_path) -> None:
    (tmp_path / ".npmrc").write_text(
        "//registry.npmjs.org/:_authToken=npm_super_secret_123\n", encoding="utf-8"
    )
    (tmp_path / ".pypirc").write_text(
        "[pypi]\nusername = __token__\npassword = pypi-secret-xyz\n", encoding="utf-8"
    )
    (tmp_path / ".netrc").write_text(
        "machine github.com login user password gh_secret_abc\n", encoding="utf-8"
    )

    checked, findings = scan_dotfiles_for_secrets(home=tmp_path)
    assert len(checked) == 3
    assert len(findings) == 3
    joined = "\n".join(findings)
    assert "npm_super_secret_123" not in joined
    assert "pypi-secret-xyz" not in joined
    assert "gh_secret_abc" not in joined


def test_scan_dotfiles_allows_env_placeholders_and_comments(tmp_path) -> None:
    (tmp_path / ".npmrc").write_text(
        "# comment\n//registry.npmjs.org/:_authToken=${NPM_TOKEN}\n", encoding="utf-8"
    )
    checked, findings = scan_dotfiles_for_secrets(home=tmp_path)
    assert len(checked) == 1
    assert findings == []


def test_dotfiles_check_info_when_no_files(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("win_dev_doctor.checks.dotfiles_secrets.Path.home", lambda: tmp_path)
    res = DotfilesSecretsCheck().run()
    assert res.status == Status.INFO
