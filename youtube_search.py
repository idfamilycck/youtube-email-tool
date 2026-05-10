import re
from googleapiclient.discovery import build
import config
import database

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


def _extract_email(text):
    emails = EMAIL_RE.findall(text or "")
    return emails[0] if emails else None


def search_channels(keyword, min_subscribers=10000, max_subscribers=100000, max_results=50):
    config.validate()
    youtube = build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)

    print(f"[검색] 키워드: '{keyword}' | 구독자 범위: {min_subscribers:,} ~ {max_subscribers:,}명")

    # 1단계: 영상 제목으로 검색 → 채널 ID 수집
    channel_ids = []
    next_page = None
    fetched = 0

    while fetched < max_results:
        batch = min(50, max_results - fetched)
        res = youtube.search().list(
            q=keyword,
            type="video",
            part="snippet",
            maxResults=batch,
            pageToken=next_page,
        ).execute()

        for item in res.get("items", []):
            ch_id = item["snippet"]["channelId"]
            if ch_id not in channel_ids:
                channel_ids.append(ch_id)

        fetched += len(res.get("items", []))
        next_page = res.get("nextPageToken")
        if not next_page:
            break

    if not channel_ids:
        print("[결과] 검색된 영상이 없습니다.")
        return 0

    print(f"[검색] 영상에서 수집된 채널 {len(channel_ids)}개 분석 중...")

    # 2단계: 채널 상세 정보 (구독자 수 + description)
    saved = 0
    skipped = 0

    for i in range(0, len(channel_ids), 50):
        batch_ids = channel_ids[i : i + 50]
        detail_res = youtube.channels().list(
            id=",".join(batch_ids),
            part="snippet,statistics",
        ).execute()

        for item in detail_res.get("items", []):
            ch_id = item["id"]
            name = item["snippet"]["title"]
            desc = item["snippet"].get("description", "")
            subs = int(item["statistics"].get("subscriberCount", 0))

            if subs < min_subscribers or subs > max_subscribers:
                continue

            email = _extract_email(desc)
            if not email:
                continue

            if database.save_channel(ch_id, name, subs, email):
                print(f"  [저장] {name} | 구독자 {subs:,} | {email}")
                saved += 1
            else:
                skipped += 1

    print(f"\n[완료] 신규 저장 {saved}개 / 중복 스킵 {skipped}개")
    return saved
