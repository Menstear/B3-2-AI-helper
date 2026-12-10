# AI 기반 Git 커밋/PR 자동 생성기

Git 변경 사항(`git status`, `git diff`)을 수집해 OpenAI API로 **커밋 메시지**와
**Pull Request 초안**을 자동 생성하는 터미널 CLI 도구입니다.

---

## 1. 설치 및 실행 방법

```bash
# 1) Python 3.10 이상 확인
python3 --version

# 2) 의존성 설치
pip install -r requirements.txt
```

이 도구는 **Git이 초기화된 프로젝트 루트 디렉토리**에서 실행해야 합니다.

## 2. 환경변수(API Key) 설정 방법

API Key는 **환경변수로만** 관리하며 코드에 하드코딩하지 않습니다.

```bash
# 방법 A) 셸 환경변수로 직접 설정
export OPENAI_API_KEY="YOUR_KEY"

# 방법 B) .env 파일 사용
cp .env.example .env     # 파일 열어 키 입력
```

> `.env`는 `.gitignore`에 포함되어 저장소에 커밋되지 않습니다.

**OpenAI 호환 프록시(codyssey 등)를 쓰는 경우** base URL을 함께 지정해야 합니다.
codyssey에서 발급한 키(`sk-cody-...`)는 공식 `api.openai.com`이 아니라 아래 주소로 보내야 인증됩니다.

```bash
# .env 에 추가 (권장)
OPENAI_BASE_URL=https://copa.codyssey.kr/v1

# 또는 실행 시 옵션으로
python main.py commit --base-url https://copa.codyssey.kr/v1
```

## 3. 사용 예시

```bash
# 커밋 메시지 생성
python main.py commit

# PR 제목/본문 생성
python main.py pr

# 파라미터 변경(모델/다양성/길이) + 안전 모드
python main.py commit --model gpt-4o-mini --temperature 0.2 --max-tokens 400
python main.py pr --safe-mode
```

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` | `gpt-5.4-mini` | 사용할 모델 |
| `--temperature` | (미지정) | 생성 다양성(낮을수록 일관적). 미지정 시 모델 기본값 사용 |
| `--max-tokens` | commit `1000` / pr `1500` | 응답 최대 토큰 수 |
| `--base-url` | 환경변수 `OPENAI_BASE_URL` | OpenAI 호환 프록시 엔드포인트 주소 |
| `--safe-mode` | off | 민감정보 마스킹 + diff 분량 제한(최대 10파일·200줄) |

> 과제 예시 표기(`-temperature` 등 단일 대시)도 함께 허용합니다.
>
> ⚠️ 일부 모델(codyssey의 `gpt-5` 계열 등)은 **기본값 외 `temperature`를 거부**합니다.
> 그래서 `--temperature`는 명시했을 때만 전송하며, 출력 길이/디테일 차이는 `--max-tokens`로 재현할 수 있습니다.

## 4. 출력 예시

### 커밋 메시지 (`python main.py commit`)

```
[INFO] Git status 수집 완료: 3개 파일 변경 감지
[INFO] Git diff 수집 완료: 128줄
[INFO] AI API 요청 중...
[DONE] 생성 완료 (AI API 호출 1회)

--- Commit Message ---
feat: Git 변경 사항 기반 커밋 메시지 자동 생성 기능 추가

- git diff 결과를 수집해 AI 입력 컨텍스트로 전달
- 커밋 메시지 타입 접두사(feat/fix 등) 규칙 적용
--------------------------------------------------
```

### PR 초안 (`python main.py pr`)

```
[INFO] 현재 브랜치: feature/commit-pr-generator
[INFO] AI API 요청 중...
[DONE] 생성 완료 (AI API 호출 1회)

--- PR Title ---
feat: 커밋/PR 자동 생성 기능 추가

--- PR Body ---
## Why
- 커밋/PR 작성에 드는 시간을 줄이고 형식을 일관화하기 위함

## What
- git status/diff 수집 및 AI 호출 로직 추가
- 커밋/PR 생성 명령 및 출력 형식 검증 구현

## How to Test
- export OPENAI_API_KEY="YOUR_KEY"
- python main.py commit / python main.py pr 실행 후 출력 확인
--------------------------------------------------
```

### 오류 / 변경 없음 상황

```
[ERROR] OPENAI_API_KEY 환경변수가 설정되지 않았습니다.
  예) export OPENAI_API_KEY="YOUR_KEY"
```
```
[INFO] 변경 사항이 없습니다. 생성하지 않고 종료합니다.
```

## 5. 주의사항 (운영 관점)

- **민감정보 보호:** `git diff`에는 API Key·비밀번호·이메일 등이 섞일 수 있습니다.
  `--safe-mode`로 해당 패턴을 마스킹하고 전송 분량(최대 10파일·200줄)을 제한하세요.
- **비용/요청 횟수:** `commit`/`pr` 명령은 각각 **AI API를 1회만 호출**하며, 호출 횟수를
  로그로 출력합니다. `--max-tokens`를 낮추면 비용을 줄일 수 있습니다.
- **생성물은 초안입니다:** AI 결과는 최종 정답이 아니며, 사용자가 **검토 후** 적용해야 합니다.

---

## 6. 설계 설명 (FAQ)

**Q. Git 수집 로직과 AI 호출 로직을 왜 분리했나?**
`git_collector`(입력 수집)와 `ai_client`(외부 호출)는 책임이 다릅니다. 분리하면 각 부분을
독립적으로 테스트·교체(예: 다른 AI 제공자로 변경)할 수 있고, 한쪽 변경이 다른 쪽에 영향을 주지 않습니다.

**Q. 프롬프트 구성과 출력 포맷팅을 어떻게 분리했나?**
`prompt_builder`는 "AI에 무엇을 보낼지"(입력), `formatter`는 "결과를 규칙에 맞게 어떻게 다듬어
보여줄지"(출력)를 담당합니다. AI 출력은 비결정적이므로, 입력 설계와 결정론적 출력 보정을 나눕니다.

**Q. API 파라미터를 CLI 옵션으로 둔 이유는?**
같은 입력 + 같은 옵션이면 결과를 **재현**할 수 있고, 옵션만 바꿔가며 품질을 **실험**하기 쉽습니다.

**Q. temperature / max_tokens의 영향은?**
`temperature`가 높으면 표현이 다양·창의적이고 낮으면 일관·안정적입니다(커밋/PR은 일관성이 중요).
단, codyssey의 `gpt-5` 계열 등 일부 모델은 기본값 외 temperature를 지원하지 않아, 본 도구는
temperature를 명시했을 때만 전송합니다. `max_tokens`는 응답 최대 길이를 제한하며(커밋 1000,
PR 1500 기본), 이 값을 바꾸면 출력 길이·디테일 차이를 재현할 수 있습니다. 추론형 모델은 내부
추론에 토큰을 소모하므로 값을 너무 낮추면 응답이 잘릴 수 있어, 빈 응답은 안내 메시지로 처리합니다.

**Q. 길이/형식 규칙을 '재생성' 대신 '후처리'로 해결한 이유는?**
후처리는 추가 API 호출 비용·지연 없이 제목 길이·형식 규칙 충족을 **결정론적으로 보장**할 수 있기
때문입니다. `formatter`가 제목 길이를 잘라내고 PR 섹션/불릿 누락을 점검합니다.

**Q. 오류 처리는 어떻게 했나?**
API Key 누락은 호출 **전에** 검증해 불필요한 네트워크 요청을 막고, 호출부는 `try/except`로 감싸
인증 실패·네트워크 오류 등의 **원인을 포함한 메시지**를 출력한 뒤 종료합니다.

**Q. 커밋/PR 용도에 맞는 결과를 위해 프롬프트에 어떤 정보를 포함했고 왜?**
`git status`(변경 파일 목록)와 `git diff`(실제 변경 내용)를 근거 데이터로 넣고, 커밋/PR 각각의
**양식·길이·불릿 규칙**을 함께 명시했습니다. 근거(diff)가 있어야 요약이 사실에 기반하고, 양식을
프롬프트에 넣어야 후처리 부담을 줄이면서 원하는 구조(제목/섹션)로 출력되기 때문입니다.

**Q. AI가 생성한 커밋/PR 텍스트를 바로 쓰지 않고 검토해야 하는 이유는?**
- AI는 diff를 **잘못 해석하거나 사실과 다른 내용(환각)** 을 쓸 수 있습니다.
- 변경의 **의도·배경**은 diff에 드러나지 않으므로 사람이 보완해야 합니다.
- diff에 **민감정보**가 섞여 생성물에 노출될 수 있습니다.
- 그래서 본 도구는 결과를 **"초안"으로 출력만** 하고 커밋/PR 반영은 사용자가 검토 후 직접 합니다.

**Q. git diff에 민감정보가 포함될 수 있는 상황과 방지책은?**
`.env`·설정 파일·하드코딩된 키/비밀번호·테스트용 개인정보 등이 변경에 포함되면 diff에 그대로
실립니다. 방지책으로 `--safe-mode`에서 (A) API Key·이메일·`secret/token/password` 패턴을
**마스킹**하고, (B) 전송 분량을 **최대 10파일·200줄로 제한**해 외부 전송량을 줄입니다. 근본적으로는
`.gitignore`로 비밀 파일을 추적에서 제외하는 것이 우선입니다.

**Q. 실제 팀 프로젝트에 적용한다면 가장 먼저 추가/개선할 기능과 그 근거는?**
1순위는 **팀 커밋/PR 컨벤션 설정 파일(prefix·섹션·톤) 지원**입니다. 자동 생성의 가치는 "일관성"에
있는데, 팀마다 규칙이 달라 이를 맞추지 못하면 매번 손봐야 해 자동화 효과가 사라지기 때문입니다.
그다음은 safe-mode 기본 활성화 등 **보안 기본값 강화**로, 사고의 비용이 가장 크기 때문입니다.
