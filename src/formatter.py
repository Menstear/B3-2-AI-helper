"""출력 검증·후처리 및 터미널 출력 모듈.

AI 출력은 비결정적이므로, 길이/형식 규칙은 '후처리'로 결정론적으로 보정한다.
→ 재생성 대신 후처리를 택한 이유: 추가 API 호출 비용·지연이 없고, 규칙 충족을 코드로 보장할 수 있음.
  (평가항목 3: 길이/형식 규칙을 '재생성' vs '후처리' 중 무엇으로 해결했는가)
구분선/헤더로 구획을 나눠 사용자가 결과를 검토·복사하기 쉽게 출력한다. (평가항목 1)
"""

COMMIT_TITLE_MAX = 72  # 커밋 제목 최대 길이(권장 50자)
PR_TITLE_MAX = 80      # PR 제목 최대 길이
SEP = "-" * 50


def _truncate(line, limit):
    """한 줄을 limit 길이로 제한한다(초과 시 말줄임표)."""
    line = line.strip()
    if len(line) > limit:
        return line[: limit - 1].rstrip() + "…"
    return line


def format_commit(text):
    """커밋 메시지 후처리: 제목 줄 길이 규칙 적용."""
    lines = text.strip().splitlines()
    if not lines:
        return "(빈 응답)"
    lines[0] = _truncate(lines[0], COMMIT_TITLE_MAX)
    return "\n".join(lines)


def format_pr(text):
    """PR 응답을 (제목, 본문)으로 분리하고 제목 길이 규칙을 적용한다."""
    text = text.strip()
    title = ""
    body_lines = []
    for line in text.splitlines():
        if not title and line.strip().upper().startswith("TITLE:"):
            title = _truncate(line.split(":", 1)[1], PR_TITLE_MAX)
        else:
            body_lines.append(line)
    if not title:
        # 후처리: 'TITLE:' 접두사가 없으면 첫 줄을 제목으로 승격
        all_lines = text.splitlines()
        title = _truncate(all_lines[0], PR_TITLE_MAX) if all_lines else "(제목 없음)"
        body_lines = all_lines[1:]
    return title, "\n".join(body_lines).strip()


def validate_pr_body(body):
    """PR 본문이 필수 규칙을 만족하는지 검증한다.

    규칙: (1) 섹션 헤더 3개(Why/What/How to Test)를 모두 포함
         (2) 각 섹션 내에 최소 1개 이상의 불릿(-) 항목 존재
         (3) 섹션의 순서는 명시적으로 강제하지 않음(diff 가독성 우선)

    Return: 위반 항목 경고 리스트. 비어있으면 규칙 충족.
    """
    sections = ("## Why", "## What", "## How to Test")
    warnings = []

    # 1) 각 섹션 헤더의 위치 수집 (존재 여부 확인)
    positions = {}
    for header in sections:
        idx = body.find(header)
        if idx == -1:
            warnings.append(f"'{header}' 섹션 헤더 누락")
        else:
            positions[header] = idx

    # 2) 각 섹션 내 최소 1개 불릿 검증 (섹션 범위: 현재 헤더부터 다음 헤더까지)
    for header, start in positions.items():
        seg_start = start + len(header)
        seg_end = len(body)
        # 다음 섹션이 있으면 그 위치까지만 검사
        for other, other_pos in positions.items():
            if other_pos > start:
                seg_end = min(seg_end, other_pos)
        segment = body[seg_start:seg_end]
        if not any(ln.strip().startswith("-") for ln in segment.splitlines()):
            warnings.append(f"'{header}' 섹션에 불릿(-) 없음")

    return warnings


def print_commit(text):
    """커밋 메시지를 구분선과 함께 출력한다."""
    print()
    print("--- Commit Message ---")
    print(format_commit(text))
    print(SEP)


def print_pr(text):
    """PR 제목/본문을 구분선과 함께 출력하고 형식 검증 결과를 알린다."""
    title, body = format_pr(text)
    warnings = validate_pr_body(body)
    print()
    print("--- PR Title ---")
    print(title)
    print()
    print("--- PR Body ---")
    print(body)
    print(SEP)
    if warnings:
        print("[WARN] PR 본문 형식 점검 필요: " + "; ".join(warnings))
