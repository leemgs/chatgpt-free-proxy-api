<p align="center">
  <img src="assets/repo-logo.svg" alt="chatgpt-free-proxy-api logo" width="100%">
</p>

# ChatGPT Free Reverse Proxy (Ubuntu X86_64 + Cloudflare Bypass)

> 📊 **Docs & visual dashboard:** [docs/README.md](docs/README.md) — request flow, components/ports, Cloudflare VNC workaround and repository dashboard charts generated from this repository's own files.

![Project Overview](./img/overview.png)

무료 ChatGPT 웹을 Playwright로 자동화하여 OpenAI 호환 API로 제공하는 Proxy 서버입니다. (최신 `chatgpt.com` 도메인 및 UI 업데이트 대응 완료)


## 🌟 주요 기능
- **자동 로그인**: Email 및 Password를 통한 자동 로그인 지원 (Auth0 등 다양한 로그인 폼 대응)
- **최신 UI 완벽 호환**: 새로운 ChatGPT DOM 구조(#prompt-textarea 등) 완벽 대응
- **세션 자동 유지 (Keep-Alive)**: 30분 단위 백그라운드 새로고침 기능으로 Cloudflare 세션 만료 및 봇 차단 우회
- **자동 복구 (Auto-Recovery)**: 페이지 DOM을 찾을 수 없거나 세션이 해제된 경우 자동으로 페이지 새로고침 및 재로그인 시도
- **Streaming 응답 지원**: OpenAI API와 동일하게 `stream=true` 지원
- **시스템 호환성**: Ubuntu 24.04, 26.04 (X86_64) 환경 완벽 지원
- **OpenAI 호환 API**: `/v1/chat/completions` 완벽 호환 및 Swagger UI 제공 (`/docs`)

## 🏗️ 시스템 동작 구조 (Architecture)

본 시스템은 외부에서 OpenAI API 표준 규격으로 들어오는 요청을 가로채어, 실제 ChatGPT 웹페이지를 Playwright로 조종하여 응답을 스크래핑해 반환하는 방식으로 동작합니다.

```mermaid
sequenceDiagram
    participant Client as Client (cURL / App)
    participant FastAPI as FastAPI Server
    participant Playwright as Playwright (Browser)
    participant ChatGPT as chatgpt.com

    Client->>FastAPI: POST /v1/chat/completions
    FastAPI->>Playwright: send_message_and_stream(prompt)
    
    rect rgb(30, 30, 30)
    Note over Playwright,ChatGPT: Headless Browser Automation
    Playwright->>ChatGPT: DOM 검색 (#prompt-textarea)
    Playwright->>ChatGPT: 프롬프트 입력 및 전송
    ChatGPT-->>Playwright: 실시간 텍스트 생성 (Streaming)
    end
    
    Playwright-->>FastAPI: AsyncGenerator (Chunk 단위 반환)
    FastAPI-->>Client: Server-Sent Events (SSE) 응답 반환
```

## 🚀 Getting Started (시작하기)

### 1. 설치 및 환경 설정

먼저 프로젝트 저장소로 이동한 후 환경 변수를 설정합니다.

```bash
# 환경 변수 템플릿 복사
cp .env.example .env
```

`.env` 파일을 열고 본인의 ChatGPT 이메일과 비밀번호를 입력하세요. 사용하는 환경 변수는 다음과 같습니다.

| 변수 | 설명 |
|---|---|
| `EMAIL`, `PASSWORD` | 자동 로그인에 사용할 ChatGPT 계정 |
| `HEADLESS` | `true`(기본값)이면 Headless 모드로 Chromium 실행 |
| `PORT` | `python -m src.main`으로 직접 실행할 때의 포트(기본값 8005). Docker/`start.sh`는 항상 8005 포트를 사용합니다. |

> `.env`는 `.gitignore`에 포함되어 있으므로 커밋되지 않습니다. `.env.example`의 `PORT=8000`은 Docker 실행 시에는 사용되지 않습니다.

### 2. 실행

Docker Compose를 사용하여 간편하게 서버를 빌드하고 실행합니다.

```bash
# 백그라운드 모드로 Docker 빌드 및 컨테이너 실행
docker-compose up --build -d
```
> **참고**: Playwright Chromium과 내부 종속성을 함께 설치하므로 최초 빌드 시 약간의 시간이 소요될 수 있습니다.

컨테이너는 `start.sh`에서 Xvfb(`:99`)와 x11vnc(7900 포트)를 띄운 뒤 `uvicorn src.main:app --host 0.0.0.0 --port 8005`를 실행합니다.
브라우저 프로필(세션·쿠키)은 `./data/browser`(컨테이너의 `/app/data`)에 저장됩니다.

**Docker 없이 로컬 실행** (Python 3, Playwright 1.48):
```bash
pip install -r requirements.txt
playwright install chromium
uvicorn src.main:app --host 0.0.0.0 --port 8005   # 또는: python -m src.main  (PORT 환경 변수 사용)
```

### 3. API 추론 테스트 (cURL)

서버가 정상적으로 구동되었다면, `curl`을 사용하여 OpenAI API 표준 규격으로 메시지 전송 테스트를 진행해 볼 수 있습니다. 
*(초기 기동 시 Playwright 브라우저 렌더링 및 자동 로그인 과정으로 인해 첫 요청은 20~30초 가량 소요될 수 있습니다.)*

![API Test Results](./img/api-test.png)

**일반 요청 테스트:**
```bash
curl -X POST http://localhost:8005/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o",
    "messages": [{"role": "user", "content": "안녕하세요, 지금 당신이 동작 중인지 확인하는 테스트 메시지입니다!"}],
    "stream": false
  }'
```

**스트리밍(Streaming) 요청 테스트:**
```bash
curl -X POST http://localhost:8005/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o",
    "messages": [{"role": "user", "content": "1부터 10까지 천천히 세어주세요."}],
    "stream": true
  }'
```

### 4. API 엔드포인트

| 메서드 | 경로 | 설명 |
|---|---|---|
| `POST` | `/v1/chat/completions` | `model`, `messages`, `stream` 필드를 받음 (`src/models.py`) |
| `GET` | `/health` | 상태 확인 (`{"status": "healthy", "version": "3.0"}`) |
| `GET` | `/docs` | FastAPI Swagger UI |

현재 구현의 제약:
- `messages`의 **마지막 메시지 내용만** 프롬프트로 전달되며, 이전 대화 내용과 `role`은 사용되지 않습니다.
- `model` 값은 요청 형식 호환용이며, 실제 응답은 웹 UI에서 선택된 모델로 생성됩니다.
- 비스트리밍 응답은 `choices[0].message`만 포함하며 `id`, `usage` 등의 필드는 없습니다.
- 브라우저 페이지 하나를 공유하므로 요청은 순차적으로 처리하는 것이 안전합니다.

---

## 📁 프로젝트 구조

```
src/main.py             # FastAPI 앱: /v1/chat/completions, /health, 시작 시 브라우저 초기화 + 30분 Keep-Alive
src/browser_manager.py  # Playwright 영속 컨텍스트, 로그인, 메시지 전송 및 SSE 청크 생성
src/models.py           # 요청 모델 (ChatCompletionRequest, ChatMessage)
start.sh                # Xvfb + x11vnc + uvicorn 실행 스크립트 (컨테이너 진입점)
Dockerfile, docker-compose.yml, requirements.txt, .env.example
data/                   # 브라우저 프로필 및 디버그 스크린샷 저장 위치 (볼륨)
img/                    # README 이미지
```

자동화된 테스트는 포함되어 있지 않습니다. 라이선스 파일은 저장소에 없습니다.

> **주의**: 이 프로젝트는 ChatGPT 웹 UI를 자동화합니다. 사용 전 OpenAI 서비스 약관을 확인하세요.
> VNC(7900 포트)는 비밀번호 없이(`-nopw`) 열리므로 외부에 노출되지 않도록 방화벽 등으로 제한하세요.

---

## 🛠️ 트러블슈팅 (Troubleshooting)

### Cloudflare "잠시만 기다리십시오..." (Turnstile) 화면에서 멈출 경우
현재 환경(IP, Headless Browser)이 OpenAI 쪽 봇 방지 시스템에 차단된 경우, 프롬프트 입력창을 찾지 못하고 타임아웃(`Timeout 20000ms exceeded`)이 발생할 수 있습니다.
이 경우, 브라우저에 직접 접속하여 캡차(사람인지 확인)를 수동으로 한 번 풀어주면 문제가 해결됩니다.

**수동 우회 방법 (VNC 사용):**
1. **VNC Viewer**(TigerVNC, RealVNC 등) 프로그램을 설치합니다.
2. VNC 주소에 `127.0.0.1:7900`을 입력하고 연결합니다 (비밀번호 없음).
3. Docker 컨테이너 내부에서 실행 중인 Chromium 화면이 표시됩니다.
4. 화면에 나타난 Cloudflare "사람인지 확인" 체크박스를 마우스로 **직접 한 번 클릭**해 줍니다.
5. ChatGPT 프롬프트 화면으로 넘어가는 것을 확인한 후 VNC를 종료합니다.
6. 완료 후, 발급된 세션과 쿠키가 볼륨에 저장되므로 이후에는 정상적으로 API 호출이 가능합니다.
