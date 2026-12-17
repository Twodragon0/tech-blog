"""Publication metadata follows rendered news, without promoting event ads."""

from datetime import datetime, timezone

import yaml

from scripts.news import content_generator as generator


def _item(title: str, category: str = "security") -> dict:
    return {
        "title": title,
        "title_ko": title,
        "summary": "출처에 기반한 보안 운영 소식입니다.",
        "summary_ko": "출처에 기반한 보안 운영 소식입니다.",
        "source": "fixture",
        "source_name": "Fixture Source",
        "category": category,
        "url": "https://example.com/fixture",
    }


def _generate(monkeypatch, items: list[dict], categorized: dict) -> tuple[dict, str]:
    monkeypatch.setattr(
        generator,
        "generate_news_section",
        lambda item, number, **kwargs: f"### {number} {item['title']}\n\n",
    )
    result = generator.generate_post_content(
        items, categorized, datetime(2026, 11, 13, 9, tzinfo=timezone.utc)
    )
    _, raw, body = result.split("---", 2)
    return yaml.safe_load(raw), body


def test_promotional_story_is_retained_but_not_a_priority(monkeypatch) -> None:
    promo = _item("웨비나: Identity Blind Spots가 어떻게 SOC를 위험에 빠뜨리는지")
    incident = _item("Xloader 피싱 메일 주의")
    cloud = _item("Chrome Enterprise 의료 기술 보호", "cloud")
    front, body = _generate(
        monkeypatch,
        [promo, incident, cloud],
        {"security": [promo, incident], "cloud": [cloud]},
    )
    highlights = front["summary_card"]["highlights"]
    assert [entry["title"] for entry in highlights] == [
        incident["title"],
        cloud["title"],
    ]
    table = body.split("### 이번 주 하이라이트", 1)[1].split("---", 1)[0]
    assert promo["title"] not in table
    assert promo["title"] in body
    assert "Identity" not in front["image_alt"]
    assert "Identity" not in front["description"]


def test_all_promotions_have_neutral_highlights_without_dropping_body(
    monkeypatch,
) -> None:
    promo = _item("Webinar: Identity Blind Spots")
    front, body = _generate(monkeypatch, [promo], {"security": [promo]})
    assert front["summary_card"]["highlights"] == [
        {"source": "", "title": "오늘의 주요 뉴스를 확인하세요"}
    ]
    table = body.split("### 이번 주 하이라이트", 1)[1].split("---", 1)[0]
    assert "Webinar" not in table
    assert promo["title"] in body


def test_metadata_does_not_name_unrendered_fourth_story(monkeypatch) -> None:
    shown = [
        _item("Xloader 피싱 메일 주의"),
        _item("Linux 커널 보안 업데이트"),
        _item("Chrome 보호 개선"),
    ]
    hidden = _item("Critical BYOVD Ransomware Zero-Day Attack")
    front, body = _generate(
        monkeypatch, shown + [hidden], {"security": shown + [hidden]}
    )
    assert f"### 1.4 {hidden['title']}" not in body
    assert "BYOVD" not in front["title"]
    assert "BYOVD" not in front["image_alt"]
    assert "BYOVD" not in front["description"]


def test_dangling_adverbial_and_conjunction_filtered_in_metadata(monkeypatch) -> None:
    pg = _item("PostgreSQL, 인증된 RCE 가능하게 하는 22년 된 버그 포함 52개 결함 패치")
    sckit = _item("SCKit, ScreenConnect 악용해 원격 접근 배포 및 기술자 세션 노려")
    mior = _item(
        "New Mior 및 Skyfall 공격으로 악성 클라우드 호스트가 AMD SEV-SNP VM에서 비밀 정보 탈취 가능"
    )
    front, _ = _generate(
        monkeypatch,
        [pg, sckit, mior],
        {"security": [pg, sckit, mior]},
    )
    assert "가능하게" not in front["description"]
    assert "배포 및 등" not in front["description"]
    assert "배포 및 등" not in front["excerpt"]
    highlight_titles = [h["title"] for h in front["summary_card"]["highlights"]]
    assert mior["title"] in highlight_titles


def test_korean_verb_ending_typos_normalized() -> None:
    item = _item("SCKit, ScreenConnect 악용해 원격 접근 배포 및 기술자 세션 노려")
    item["summary"] = (
        "SCKit은 ScreenConnect를 악용해 무단 원격 접근을 배포하고 기술자 세션을 표적으로 삼합니다."
    )
    summary = generator._korean_brief_summary(item)
    assert "삼합니다" not in summary
    assert "표적으로 삼습니다." in summary
    assert (
        generator._normalize_korean_verb_endings(
            "원격 접근 배포 및 등 공격자가 세션을 표적으로 삼한다."
        )
        == "원격 접근 배포 등 공격자가 세션을 표적으로 삼는다."
    )


def test_check_title_truncation_flags_adverbial_and_connective_endings() -> None:
    from scripts.check_posts import check_title_truncation

    assert check_title_truncation("PostgreSQL, 인증된 RCE 가능하게, SCKit")
    assert check_title_truncation("SCKit, 원격 접근 배포 및, 패치")
    assert check_title_truncation("권한 상승을 수행하도록, 보안 패치")
    assert not check_title_truncation("PostgreSQL, 인증된 RCE, SCKit")
    assert not check_title_truncation("보안을 더 안전하게")
    assert not check_title_truncation("클라우드 보안, 운영을 더 안전하게")
