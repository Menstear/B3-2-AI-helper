"""AI 기반 Git 커밋/PR 자동 생성 CLI (진입점).

사용법:
  python main.py commit [옵션]   # 커밋 메시지 초안 생성
  python main.py pr     [옵션]   # PR 제목/본문 초안 생성

옵션: --model, --temperature, --max-tokens, --safe-mode
전체 흐름: Git 수집 → (safe-mode) → 프롬프트 구성 → AI 1회 호출 → 검증·후처리 출력
"""
import argparse
import sys

try:
    # .env 파일이 있으면 자동 로드(선택 사항)
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from src import ai_client, formatter, git_collector, prompt_builder, safe_mode


def build_parser():
    """commit / pr 서브커맨드와 공통 옵션을 가진 argparse 파서를 만든다."""
    parser = argparse.ArgumentParser(
        description="AI 기반 Git 커밋/PR 자동 생성기"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("commit", "pr"):
        p = sub.add_parser(name, help=f"{name} 초안 생성")
        # 재현성/실험 용이성을 위해 API 파라미터를 CLI 옵션으로 노출 (평가항목 2)
        # 과제 예시(-temperature)와 표준(--temperature)을 모두 허용
        p.add_argument("--model", "-model", default="gpt-5.4-mini",
                       help="사용할 모델 (기본: gpt-5.4-mini)")
        p.add_argument("--temperature", "-temperature", type=float, default=None,
                       help="생성 다양성(낮을수록 일관적). 미지정 시 모델 기본값 사용. "
                            "※ 일부 모델은 기본값만 지원")
        default_tokens = 1000 if name == "commit" else 1500
        p.add_argument("--max-tokens", "-max-tokens", type=int, default=default_tokens,
                       help=f"최대 토큰 수 (기본: {default_tokens})")
        p.add_argument("--safe-mode", "-safe-mode", action="store_true",
                       help="민감정보 마스킹 + diff 분량 제한 후 전송")
        p.add_argument("--base-url", "-base-url", default=None,
                       help="OpenAI 호환 프록시 엔드포인트 주소 "
                            "(미지정 시 환경변수 OPENAI_BASE_URL 사용, 그것도 없으면 공식 OpenAI)")
    return parser


def main():
    args = build_parser().parse_args()

    # 1. Git 변경 사항 수집
    try:
        if not git_collector.is_git_repo():
            print("[ERROR] 현재 디렉토리는 Git 저장소가 아닙니다. 프로젝트 루트에서 실행하세요.")
            sys.exit(1)
        data = git_collector.collect()
    except git_collector.GitError as e:
        print(f"[ERROR] Git 명령 실행 실패: {e}")
        sys.exit(1)

    status, diff = data["status"], data["diff"]

    # 변경 사항이 없으면 종료
    if not status and not diff.strip():
        print("[INFO] 변경 사항이 없습니다. 생성하지 않고 종료합니다.")
        sys.exit(0)

    file_count = len([ln for ln in status.splitlines() if ln.strip()])
    print(f"[INFO] Git status 수집 완료: {file_count}개 파일 변경 감지")
    print(f"[INFO] Git diff 수집 완료: {len(diff.splitlines())}줄")

    # 2. safe-mode (선택): 민감정보 마스킹 + 분량 제한
    if args.safe_mode:
        diff = safe_mode.apply(diff)
        print("[INFO] safe-mode 적용: 민감정보 마스킹 및 diff 분량 제한")

    # 3. 프롬프트 구성
    if args.command == "commit":
        system, user = prompt_builder.build_commit_prompt(status, diff)
    else:
        print(f"[INFO] 현재 브랜치: {data['branch']}")
        system, user = prompt_builder.build_pr_prompt(status, diff, data["branch"])

    # 4. AI API 호출 (1회)
    print("[INFO] AI API 요청 중...")
    try:
        text = ai_client.generate(
            system, user, args.model, args.temperature, args.max_tokens,
            base_url=args.base_url,
        )
    except ai_client.AIClientError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    print(f"[DONE] 생성 완료 (AI API 호출 {ai_client.call_count()}회)")

    # 5. 검증·후처리 후 구분선과 함께 출력
    if args.command == "commit":
        formatter.print_commit(text)
    else:
        formatter.print_pr(text)


if __name__ == "__main__":
    main()
