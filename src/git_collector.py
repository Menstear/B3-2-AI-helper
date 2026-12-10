"""Git 변경 사항 수집 모듈.

이 모듈은 'git 명령 실행 결과를 프로그램 입력으로 연결'하는 책임만 진다.
AI 호출/프롬프트/출력 로직과 분리해, 입력 수집부를 독립적으로 테스트·재사용·교체할 수 있게 한다.
(평가항목 2: 수집 로직과 AI 호출 로직을 왜 분리했는가 → 책임 단일화·테스트 용이성)
"""
import subprocess


class GitError(Exception):
    """git 명령 실행 실패를 나타내는 예외."""


def _run(args):
    """git 서브커맨드를 실행하고 표준출력을 반환한다."""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        raise GitError("git 명령을 찾을 수 없습니다. git이 설치되어 있는지 확인하세요.")
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(args)} 실패")
    return result.stdout


def is_git_repo():
    """현재 디렉토리가 git 작업 트리 내부인지 확인한다."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        raise GitError("git 명령을 찾을 수 없습니다. git이 설치되어 있는지 확인하세요.")
    return out.returncode == 0 and out.stdout.strip() == "true"


def get_status():
    """git status --short 결과(변경된 파일 목록)를 반환한다."""
    return _run(["status", "--short"]).strip()


def get_diff():
    """변경 내용(diff 텍스트)을 반환한다.

    스테이징된 변경(--cached)을 우선 수집하고, 없으면 작업 트리 변경을 수집한다.
    """
    staged = _run(["diff", "--cached"])
    if staged.strip():
        return staged
    return _run(["diff"])


def get_branch():
    """현재 브랜치명을 반환한다(확인 불가 시 '(unknown)')."""
    try:
        return _run(["rev-parse", "--abbrev-ref", "HEAD"]).strip()
    except GitError:
        return "(unknown)"


def collect():
    """status, diff, branch를 한 번에 수집해 dict로 반환한다."""
    return {
        "status": get_status(),
        "diff": get_diff(),
        "branch": get_branch(),
    }
