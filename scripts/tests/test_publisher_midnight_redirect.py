"""KST midnight publication keeps its actual date and filename URL reachable."""

from datetime import datetime, timedelta, timezone

import pytest
import yaml
from auto_publish_news import _ensure_midnight_redirect

from scripts.check_kst_midnight import check_file


@pytest.mark.parametrize("hour", [0, 8, 9])
@pytest.mark.parametrize(
    "existing", ["", "redirect_from: /old/\n", "redirect_from:\n- /old/\n"]
)
def test_redirect_covers_resolved_filename_without_changing_date(
    tmp_path, hour, existing
):
    now = datetime(2026, 11, 6, hour, 12, tzinfo=timezone(timedelta(hours=9)))
    date = now.strftime("%Y-%m-%d %H:%M:%S %z")
    content = f'---\ntitle: "Keep quoted title"\ndate: {date}\n{existing}tags: [ai]\n---\nBody\n'
    # The explicit filename can differ from the requested publication date.
    filename = "2026-11-05-Override_Slug.md"
    result = _ensure_midnight_redirect(content, filename, now)
    assert f"date: {date}" in result
    assert 'title: "Keep quoted title"' in result
    assert result.endswith("\nBody\n")
    if hour >= 9:
        assert result == content
    else:
        fm = yaml.safe_load(result.split("---", 2)[1])
        assert "/posts/2026/11/05/Override_Slug/" in fm["redirect_from"]
        if existing:
            assert "/old/" in fm["redirect_from"]
        assert _ensure_midnight_redirect(result, filename, now) == result
    post = tmp_path / filename
    post.write_text(result)
    assert check_file(post) == []


def test_0623_kst_uses_next_day_filename_and_redirect(tmp_path):
    from scripts.blogwatcher_manifest import kst_publish_date

    now, day = kst_publish_date(datetime.fromisoformat("2026-12-19T21:23:00+00:00"))
    assert (day, now.hour, now.minute) == ("2026-12-20", 6, 23)
    post = tmp_path / f"{day}-Weekly_Digest.md"
    content = f"---\ntitle: Digest\ndate: {now:%Y-%m-%d %H:%M:%S %z}\n---\nBody\n"
    result = _ensure_midnight_redirect(content, post.name, now)
    assert "/posts/2026/12/20/Weekly_Digest/" in result
    post.write_text(result, encoding="utf-8")
    assert check_file(post) == []
