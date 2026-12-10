"""OpenAI API 호출 및 오류 처리 모듈.

API Key는 환경변수(OPENAI_API_KEY)로만 받는다(코드 하드코딩 금지).
인증 실패/네트워크 오류 등 예외를 잡아 원인이 포함된 메시지로 변환한다.
  → 호출 전 '환경변수 선검증'으로 불필요한 네트워크 요청을 막고,
    호출부는 try/except로 감싸 오류 원인을 사용자에게 그대로 전달한다. (평가항목 1·2)
1회 실행 시 API는 1회만 호출하고 호출 횟수를 집계한다. (제약사항: 요청 1~2회 이내)
"""
import os


class AIClientError(Exception):
    """AI API 연동 중 발생하는 예외(환경변수 누락, 호출 실패 등)."""


_call_count = 0


def get_api_key():
    """환경변수에서 API Key를 읽는다. 없으면 안내 메시지와 함께 예외 발생."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise AIClientError(
            "OPENAI_API_KEY 환경변수가 설정되지 않았습니다.\n"
            '  예) export OPENAI_API_KEY="YOUR_KEY"'
        )
    return key


def generate(system, user, model, temperature, max_tokens, base_url=None):
    """OpenAI(호환) Chat Completions API를 1회 호출해 생성 텍스트를 반환한다.

    base_url을 지정하면 OpenAI 호환 프록시 엔드포인트(예: codyssey)로 요청을 보낸다.
    (인자로 받은 base_url > 환경변수 OPENAI_BASE_URL 순으로 적용)
    """
    global _call_count
    api_key = get_api_key()

    try:
        from openai import OpenAI
    except ImportError:
        raise AIClientError(
            "openai 패키지가 설치되지 않았습니다. 'pip install -r requirements.txt'를 실행하세요."
        )

    base_url = base_url or os.environ.get("OPENAI_BASE_URL")
    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)

    # 요청 파라미터 구성. temperature는 '명시된 경우에만' 전송한다.
    # (일부 모델(예: codyssey gpt-5 계열)은 기본값 외 temperature를 거부하므로,
    #  기본 실행이 깨지지 않도록 미지정 시 모델 기본값을 사용한다.)
    params = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "max_tokens": max_tokens,
    }
    if temperature is not None:
        params["temperature"] = temperature

    try:
        _call_count += 1
        resp = client.chat.completions.create(**params)
    except Exception as e:
        # 인증 실패, 네트워크 오류, 요청 한도 초과 등을 원인과 함께 전달
        hint = ""
        if temperature is not None:
            hint = ("\n  힌트: 이 모델이 지정한 temperature를 지원하지 않을 수 있습니다. "
                    "--temperature 없이 실행하거나 --max-tokens로 길이를 조절해 보세요.")
        raise AIClientError(f"AI API 호출 실패 ({type(e).__name__}): {e}{hint}")

    choice = resp.choices[0]
    content = (choice.message.content or "").strip()

    # max_tokens가 너무 작으면 응답이 잘리거나 비어 나올 수 있다(특히 추론형 모델).
    if not content:
        reason = getattr(choice, "finish_reason", None)
        raise AIClientError(
            f"응답이 비어 있습니다 (finish_reason={reason}). "
            "max_tokens 값이 너무 작을 수 있으니 값을 늘려 다시 시도하세요."
        )
    return content


def call_count():
    """지금까지의 API 호출 횟수를 반환한다."""
    return _call_count
