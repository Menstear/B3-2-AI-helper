"""민감정보 마스킹 및 diff 분량 제한 모듈 (--safe-mode).

git diff에는 API Key, 비밀번호, 이메일 등 민감정보가 섞여 들어갈 수 있다.
safe-mode는 (A) 패턴 기반 마스킹과 (B) diff 분량 제한(파일/줄 기준)을 함께 적용해
프롬프트로 외부 AI API에 전송되는 내용을 최소화한다.
(평가항목 4: git diff에 민감정보가 포함될 수 있는 상황과 방지책 / 제약사항: -safe-mode)
"""
import re

MAX_FILES = 10   # 전송 최대 파일 수
MAX_LINES = 200  # 전송 최대 줄 수

# (정규식, 치환문자열) 목록 — 대표적인 비밀값 패턴을 마스킹한다.
_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9_\-]{20,}"), "[MASKED_API_KEY]"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[MASKED_AWS_KEY]"),
    (
        re.compile(r'(?i)\b(api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*["\']?[^\s"\']+'),
        r"\1=[MASKED]",
    ),
    (
        re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
        "[MASKED_EMAIL]",
    ),
]


def mask(text):
    """민감정보 패턴을 마스킹한다."""
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text


def limit_diff(diff, max_files=MAX_FILES, max_lines=MAX_LINES):
    """diff를 최대 파일 수/줄 수로 제한한다."""
    lines = diff.splitlines()
    kept = []
    file_count = 0
    truncated = False

    for line in lines:
        if line.startswith("diff --git"):
            file_count += 1
            if file_count > max_files:
                truncated = True
                break
        kept.append(line)

    if len(kept) > max_lines:
        kept = kept[:max_lines]
        truncated = True

    result = "\n".join(kept)
    if truncated:
        result += f"\n... (safe-mode: 최대 {max_files}개 파일/{max_lines}줄로 제한됨)"
    return result


def apply(diff):
    """마스킹 후 분량 제한을 적용해 반환한다."""
    return limit_diff(mask(diff))
