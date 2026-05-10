import argparse
import sys
import database
import youtube_search
import email_sender


def cmd_search(args):
    database.init_db()
    youtube_search.search_channels(
        keyword=args.keyword,
        min_subscribers=args.min_sub,
        max_subscribers=args.max_sub,
        max_results=args.max_results,
    )


def cmd_send(args):
    database.init_db()
    try:
        with open(args.body_file, encoding="utf-8") as f:
            body = f.read()
    except FileNotFoundError:
        print(f"[오류] 본문 파일을 찾을 수 없습니다: {args.body_file}")
        sys.exit(1)
    email_sender.send_all_pending(subject=args.subject, body=body)


def cmd_run(args):
    database.init_db()

    try:
        with open(args.body_file, encoding="utf-8") as f:
            body = f.read()
    except FileNotFoundError:
        print(f"[오류] 본문 파일을 찾을 수 없습니다: {args.body_file}")
        sys.exit(1)

    print("=" * 50)
    print("  STEP 1. 채널 검색 및 이메일 수집")
    print("=" * 50)
    saved = youtube_search.search_channels(
        keyword=args.keyword,
        min_subscribers=args.min_sub,
        max_subscribers=args.max_sub,
        max_results=args.max_results,
    )

    if saved == 0:
        print("\n[종료] 새로 수집된 채널이 없어 발송을 건너뜁니다.")
        return

    print("\n" + "=" * 50)
    print("  STEP 2. 수집된 채널에 이메일 발송")
    print("=" * 50)
    email_sender.send_all_pending(subject=args.subject, body=body)


def cmd_list(args):
    database.init_db()
    channels = database.get_all_channels()
    if not channels:
        print("저장된 채널이 없습니다.")
        return
    print(f"{'번호':<5} {'채널명':<30} {'구독자':>10} {'이메일':<35} {'상태'}")
    print("-" * 90)
    for i, ch in enumerate(channels, 1):
        print(f"{i:<5} {ch['name']:<30} {ch['subscribers']:>10,} {ch['email']:<35} {ch['status']}")


def cmd_status(args):
    database.init_db()
    stats = database.get_stats()
    print("=" * 30)
    print("  발송 현황 요약")
    print("=" * 30)
    print(f"  전체:    {stats['total']:>5}개")
    print(f"  대기중:  {stats['pending']:>5}개")
    print(f"  발송완료:{stats['sent']:>5}개")
    print(f"  실패:    {stats['failed']:>5}개")
    print("=" * 30)


def main():
    parser = argparse.ArgumentParser(
        description="YouTube 채널 이메일 수집 & 발송 도구"
    )
    sub = parser.add_subparsers(dest="command")

    # search 서브커맨드
    p_search = sub.add_parser("search", help="유튜브 채널 검색 및 이메일 수집")
    p_search.add_argument("--keyword", required=True, help="검색 키워드 (예: 브이로그)")
    p_search.add_argument("--min-sub", type=int, default=10000, help="최소 구독자 수 (기본: 10000)")
    p_search.add_argument("--max-sub", type=int, default=100000, help="최대 구독자 수 (기본: 100000)")
    p_search.add_argument("--max-results", type=int, default=500, help="최대 검색 영상 수 (기본: 500)")

    # send 서브커맨드
    p_send = sub.add_parser("send", help="수집된 이메일로 홍보 메일 발송")
    p_send.add_argument("--subject", required=True, help="이메일 제목")
    p_send.add_argument("--body-file", required=True, help="본문 텍스트 파일 경로 (예: body.txt)")

    # run 서브커맨드 (검색 + 발송 자동화)
    p_run = sub.add_parser("run", help="채널 검색 → 이메일 수집 → 발송 자동 실행")
    p_run.add_argument("--keyword", required=True, help="검색 키워드 (예: 브이로그)")
    p_run.add_argument("--min-sub", type=int, default=10000, help="최소 구독자 수 (기본: 10000)")
    p_run.add_argument("--max-sub", type=int, default=100000, help="최대 구독자 수 (기본: 100000)")
    p_run.add_argument("--max-results", type=int, default=500, help="최대 검색 영상 수 (기본: 500)")
    p_run.add_argument("--subject", required=True, help="이메일 제목")
    p_run.add_argument("--body-file", required=True, help="본문 텍스트 파일 경로 (예: body.txt)")

    # list 서브커맨드
    sub.add_parser("list", help="수집된 채널 목록 출력")

    # status 서브커맨드
    sub.add_parser("status", help="발송 현황 요약")

    args = parser.parse_args()

    if args.command == "search":
        cmd_search(args)
    elif args.command == "send":
        cmd_send(args)
    elif args.command == "run":
        cmd_run(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "status":
        cmd_status(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
