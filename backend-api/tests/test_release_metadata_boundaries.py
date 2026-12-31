"""Release metadata syntax tests; no download, signer, trusted origin or install test."""
import pytest
from pydantic import ValidationError

from app.models.app_release import AppRelease


def release(url: str) -> AppRelease:
    return AppRelease(version_code=1, version_name="1.0", min_required_version=1,
                      is_published=True, github_release_apk_url=url,
                      expected_apk_sha256="a" * 64, expected_cert_sha256="b" * 64)


@pytest.mark.parametrize("url", [
    "https://github.com/example/repo/releases/download/v1/firangi.apk",
    "https://github.com:443/example/my.repo/releases/download/v1.0.0+beta/app-release.APK",
])
def test_supported_github_release_path_shape(url):
    assert release(url).github_release_apk_url == url


@pytest.mark.parametrize("url", [
    "https://@github.com/example/repo/releases/download/v1/a.apk",
    "https://user@github.com/example/repo/releases/download/v1/a.apk",
    "https://github.com:444/example/repo/releases/download/v1/a.apk",
    "https://github.com.evil.invalid/example/repo/releases/download/v1/a.apk",
    "https://github.com/example/repo/releases/download/v1/a.apk?token=private",
    "https://github.com/example/repo/releases/download/v1/a.apk#fragment",
    "https://github.com/example/repo/releases/download/v1/a.apk?",
    "https://github.com/example/repo/releases/download/v1%2Fother/a.apk",
    "https://github.com/example/repo/releases/download/v1/../a.apk",
    "https://github.com/example/repo/releases/download/v1/a.apk/extra",
    "https://github.com/example/repo/releases/download/v1/a.apk\\\\evil",
    "https://github.com/example/repo/releases/download/v1/a.apk\u0000",
    "https://github.com/example/repo/releases/download/v1/a.apk ",
    "https://github.com/example/repo/releases/download/v1/a.apk\n",
    "\u0001https://github.com/example/repo/releases/download/v1/a.apk",
    "https://github.com/example/repo/releases/download/v1/नया.apk",
])
def test_ambiguous_or_unsupported_release_url_is_rejected(url):
    with pytest.raises(ValidationError) as failure:
        release(url)
    assert "token=private" not in str(failure.value)
