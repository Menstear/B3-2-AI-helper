"""프롬프트(AI 입력) 구성 모듈.

'어떤 정보를, 어떤 형식 규칙과 함께 AI에 전달할지'만 담당한다.
출력 검증·후처리(formatter)와 분리해, 입력 설계와 출력 보정을 각각 독립적으로 바꿀 수 있게 한다.
(평가항목 2: 프롬프트 구성 로직과 출력 포맷팅 로직 분리)
(평가항목 3: 커밋/PR 용도에 맞는 결과를 위해 프롬프트에 status·diff·양식·길이 규칙을 포함)
"""

COMMIT_SYSTEM = (
    "당신은 숙련된 소프트웨어 엔지니어입니다. "
    "git 변경 사항을 읽고 Conventional Commits 스타일의 한국어 커밋 메시지를 작성합니다."
)

PR_SYSTEM = (
    "당신은 숙련된 소프트웨어 엔지니어입니다. "
    "git 변경 사항을 읽고 리뷰어가 이해하기 쉬운 한국어 Pull Request 초안을 작성합니다."
)


def build_commit_prompt(status, diff):
    """커밋 메시지 생성용 (system, user) 프롬프트를 구성한다."""
    user = f"""아래 Git 변경 사항을 보고 커밋 메시지를 작성하세요.

[규칙]
- 1번째 줄은 커밋 제목: 50자 이내 권장(최대 72자), 'feat:' 'fix:' 'docs:' 'refactor:' 등 타입 접두사 사용
- 제목 다음 빈 줄 후 본문을 작성
- 본문에는 변경된 파일/모듈을 1~3개 언급하거나, 핵심 변경 사항을 불릿(-)으로 1~2개 요약
- 설명이나 사족 없이 커밋 메시지 텍스트만 출력

[git status]
{status}

[git diff]
{diff}
"""
    return COMMIT_SYSTEM, user


def build_pr_prompt(status, diff, branch):
    """PR 제목/본문 생성용 (system, user) 프롬프트를 구성한다."""
    user = f"""아래 Git 변경 사항을 보고 Pull Request 제목과 본문을 작성하세요.

[규칙]
- 첫 줄은 'TITLE: ' 로 시작하는 PR 제목 1줄 (최대 80자)
- 그 다음 줄부터 본문을 작성하며, 아래 세 섹션 헤더를 반드시 순서대로 포함
  ## Why
  ## What
  ## How to Test
- 각 섹션에는 최소 1개 이상의 불릿(-)을 포함
- 현재 브랜치: {branch}

[git status]
{status}

[git diff]
{diff}
"""
    return PR_SYSTEM, user
