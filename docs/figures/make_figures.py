#!/usr/bin/env python3
"""Regenerate the SVG figures in docs/figures/ (run: python3 docs/figures/make_figures.py).

Values come from README.md, src/*.py, requirements.txt, docker-compose.yml, start.sh,
Dockerfile and .env.example. Uses the vendored svgchart.py (standard library only).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import svgchart as S
from svgchart import E

BLUE, GREEN, AMBER, RED, GREY, PURPLE, CYAN, PINK = '#2563eb', '#16a34a', '#d97706', '#dc2626', '#64748b', '#7c3aed', '#0891b2', '#db2777'
EXTRA = ('<style>.pt{font-size:13px;font-weight:700}.tag{font-size:10px;fill:#6b7280}'
         '.big{font-size:26px;font-weight:800}.kl{font-size:12px}'
         '.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:10px}'
         '@media (prefers-color-scheme: dark){.tag{fill:#9ca3af}}</style>')
ARROW = ('<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
         '<path d="M0,0 L6,3 L0,6 z" fill="#64748b"/></marker></defs>')


def _read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


LINES = {f: _read(f).count('\n') for f in ('src/main.py', 'src/browser_manager.py', 'src/models.py')}
REQS = [l.strip() for l in _read('requirements.txt').splitlines() if l.strip()]


def architecture():
    W, H = 760, 646
    o = [EXTRA, ARROW,
         f'<text class="s" x="14" y="46">README.md §시스템 동작 구조와 src/ 3개 모듈({sum(LINES.values())}줄) 기준. 마지막 메시지 내용만 프롬프트로 전달합니다.</text>']
    steps = [
        ('Client (cURL / App)', 'POST /v1/chat/completions — {model, messages, stream}', BLUE),
        ('FastAPI Server — src/main.py', 'request.messages[-1].content를 프롬프트로 사용 · stream=true면 StreamingResponse (text/event-stream)', PURPLE),
        ('BrowserManager.send_message_and_stream(prompt)', 'Playwright 영속 컨텍스트(page)에 프롬프트 전달 → 입력·전송', CYAN),
        ('Playwright Chromium → chatgpt.com', 'DOM 검색(#prompt-textarea) → 프롬프트 입력·전송 → 실시간 텍스트 생성(Streaming)', AMBER),
        ('BrowserManager → FastAPI', 'AsyncGenerator가 chunk 단위로 반환 (SSE data: …)', CYAN),
        ('FastAPI → Client', 'stream=true: SSE 스트림 · stream=false: choices[0].message (id·usage 없음)', GREEN),
    ]
    y = 62
    for i, (title, desc, col) in enumerate(steps):
        o.append(f'<rect class="card" x="24" y="{y}" width="712" height="52" rx="9"/>'
                 f'<rect x="24" y="{y}" width="5" height="52" rx="2" fill="{col}"/>'
                 f'<text class="pt" x="40" y="{y+21}">{E(title)}</text>'
                 f'<text class="s" x="40" y="{y+40}">{E(desc)}</text>')
        if i < len(steps) - 1:
            o.append(f'<line x1="380" y1="{y+52}" x2="380" y2="{y+63}" stroke="#64748b" stroke-width="1.8" marker-end="url(#ar)"/>')
        y += 64
    o.append(f'<rect class="card" x="24" y="{y}" width="712" height="134" rx="10"/>'
             '<text class="pt" x="40" y="' + str(y + 23) + '">프로세스·브라우저 수명주기 (startup · start.sh · docker-compose.yml)</text>'
             '<text class="l" x="40" y="' + str(y + 45) + '">• startup: browser_manager.init_browser() 후 asyncio.create_task(browser_manager.keep_alive())</text>'
             '<text class="l" x="40" y="' + str(y + 65) + '">  → 30분 단위 백그라운드 새로고침 · 영속 프로필 ./data/browser (볼륨 /app/data)</text>'
             '<text class="s" x="40" y="' + str(y + 85) + '">• stealth 스크립트 · 자동 로그인 · 자동 복구 · Cloudflare 우회 (src/browser_manager.py)</text>'
             '<text class="s" x="40" y="' + str(y + 103) + '">• start.sh: Xvfb :99 (1280×720×24) + x11vnc :7900 (-nopw) → uvicorn src.main:app --port 8005</text>'
             '<text class="s" x="40" y="' + str(y + 121) + '">출처: src/main.py · src/browser_manager.py · start.sh · README.md §시스템 동작 구조</text>')
    body = ''.join(o)
    return S._wrap(W, H, 'ChatGPT Free Proxy 요청 흐름 — OpenAI 호환 API → Playwright → chatgpt.com', body,
                   'README.md §🏗️ 시스템 동작 구조 · src/main.py · src/browser_manager.py · start.sh',
                   '클라이언트 요청이 FastAPI, BrowserManager, Playwright를 거쳐 chatgpt.com에서 스트리밍 응답을 받아 돌아오는 흐름')


def components():
    W, H = 760, 524
    o = [EXTRA,
         f'<text class="s" x="14" y="46">src/ 3개 모듈의 줄 수·역할, FastAPI 엔드포인트 3개, 포트 2개와 환경 변수 (README.md · src/*.py · docker-compose.yml).</text>']
    mods = [
        ('src/main.py', LINES['src/main.py'], 'FastAPI 앱 · version "3.0"', ['@app.post /v1/chat/completions', '@app.get /health', 'startup: init_browser + keep_alive', 'stream → StreamingResponse(SSE)'], BLUE),
        ('src/browser_manager.py', LINES['src/browser_manager.py'], 'BrowserManager 클래스', ['__init__ + async 메서드 8개', 'init_browser · stealth_page', 'bypass_cloudflare · auto_login', 'keep_alive · send_message_and_stream'], CYAN),
        ('src/models.py', LINES['src/models.py'], 'Pydantic 요청 모델', ['ChatMessage(role, content)', 'ChatCompletionRequest', 'model 기본값 "gpt-4o"', 'stream 기본값 False'], GREEN),
    ]
    cw = (W - 28 - 2 * 10) / 3
    for i, (name, lines, sub, items, col) in enumerate(mods):
        x = 14 + i * (cw + 10)
        o.append(f'<rect class="card" x="{x:.1f}" y="62" width="{cw:.1f}" height="164" rx="10"/>'
                 f'<rect x="{x:.1f}" y="62" width="{cw:.1f}" height="5" rx="2" fill="{col}"/>'
                 f'<text class="mono" x="{x+12:.1f}" y="86" style="font-weight:700;fill:{col}">{E(name)}</text>'
                 f'<text class="big" x="{x+12:.1f}" y="120" style="font-size:22px;fill:{col}">{lines}줄</text>'
                 f'<text class="v" x="{x+12:.1f}" y="140">{E(sub)}</text>')
        for j, it in enumerate(items):
            o.append(f'<text class="s" x="{x+12:.1f}" y="{160+j*17}">{E(it)}</text>')
    # endpoints table
    y = 242
    o.append(f'<rect class="card" x="14" y="{y}" width="732" height="112" rx="10"/>'
             f'<text class="pt" x="28" y="{y+23}">HTTP 엔드포인트 (README §API 엔드포인트)</text>')
    eps = [('POST', '/v1/chat/completions', 'model · messages · stream 필드를 받음 (src/models.py)'),
           ('GET', '/health', '{"status": "healthy", "version": "3.0"}'),
           ('GET', '/docs', 'FastAPI Swagger UI')]
    for i, (m, path, desc) in enumerate(eps):
        ry = y + 32 + i * 24
        col = GREEN if m == 'GET' else BLUE
        o.append(f'<rect x="28" y="{ry}" width="46" height="19" rx="4" fill="{col}"/>'
                 f'<text class="tag" x="51" y="{ry+14}" text-anchor="middle" style="fill:#fff;font-weight:700">{m}</text>'
                 f'<text class="mono" x="84" y="{ry+14}" style="font-weight:700">{E(path)}</text>'
                 f'<text class="s" x="226" y="{ry+14}">{E(desc)}</text>')
    # ports & env
    y += 112 + 12
    o.append(f'<rect class="card" x="14" y="{y}" width="354" height="122" rx="10"/>'
             f'<text class="pt" x="28" y="{y+23}">포트와 실행 환경</text>'
             f'<text class="l" x="28" y="{y+45}">• 8005 — API (uvicorn, compose "8005:8005")</text>'
             f'<text class="l" x="28" y="{y+65}">• 7900 — x11vnc VNC (-nopw, 외부 노출 금지)</text>'
             f'<text class="s" x="28" y="{y+85}">• Docker: playwright/python:v1.48.0-jammy · shm_size 1gb</text>'
             f'<text class="s" x="28" y="{y+103}">• 볼륨: ./data → /app/data (프로필·스크린샷)</text>')
    o.append(f'<rect class="card" x="382" y="{y}" width="364" height="122" rx="10"/>'
             f'<text class="pt" x="396" y="{y+23}">환경 변수 (.env, git-ignored)</text>'
             f'<text class="l" x="396" y="{y+45}">• EMAIL, PASSWORD — 자동 로그인 계정</text>'
             f'<text class="l" x="396" y="{y+65}">• HEADLESS — true(기본)면 Headless Chromium</text>'
             f'<text class="s" x="396" y="{y+85}">• PORT — python -m src.main 직접 실행 포트 (기본 8005)</text>'
             f'<text class="s" x="396" y="{y+103}">• .env.example의 PORT=8000은 Docker 실행에는 미사용</text>')
    body = ''.join(o)
    return S._wrap(W, H, '구성 요소 · 엔드포인트 · 포트 — src 3개 모듈과 Docker 실행 환경', body,
                   'README.md §API 엔드포인트 · §프로젝트 구조 · src/*.py · requirements.txt · docker-compose.yml · .env.example',
                   'chatgpt-free-proxy-api의 모듈 줄 수, HTTP 엔드포인트, 포트와 환경 변수')


def cloudflare_flow():
    W, H = 760, 535
    o = [EXTRA, ARROW,
         '<text class="s" x="14" y="46">README.md §트러블슈팅 기준. Cloudflare Turnstile에서 자동화만으로 막히면 사람이 VNC로 한 번 클릭합니다.</text>']
    steps = [
        ('증상', '프롬프트 입력창을 찾지 못하고 타임아웃 — Timeout 20000ms exceeded (Cloudflare "잠시만 기다리십시오..." 화면)', RED),
        ('1', 'VNC Viewer (TigerVNC, RealVNC 등) 프로그램 설치', BLUE),
        ('2', 'VNC 주소 127.0.0.1:7900 입력 후 연결 (비밀번호 없음)', BLUE),
        ('3', 'Docker 컨테이너 내부에서 실행 중인 Chromium 화면 표시', CYAN),
        ('4', '화면의 Cloudflare "사람인지 확인" 체크박스를 마우스로 직접 한 번 클릭', AMBER),
        ('5', 'ChatGPT 프롬프트 화면으로 넘어가는 것을 확인한 뒤 VNC 종료', GREEN),
        ('결과', '발급된 세션·쿠키가 볼륨에 저장되어 이후에는 정상적으로 API 호출 가능', GREEN),
    ]
    y = 62
    for i, (tag, text, col) in enumerate(steps):
        o.append(f'<rect class="card" x="24" y="{y}" width="712" height="44" rx="9"/>'
                 f'<rect x="24" y="{y}" width="62" height="44" rx="9" fill="{col}"/>'
                 f'<text class="v" x="55" y="{y+27}" text-anchor="middle" style="fill:#fff">{E(tag)}</text>'
                 f'<text class="l" x="100" y="{y+27}">{E(text)}</text>')
        if i < len(steps) - 1:
            o.append(f'<line x1="380" y1="{y+44}" x2="380" y2="{y+51}" stroke="#64748b" stroke-width="1.6" marker-end="url(#ar)"/>')
        y += 52
    o.append(f'<rect class="card" x="24" y="{y}" width="712" height="66" rx="10"/>'
             f'<text class="pt" x="40" y="{y+22}" style="fill:{RED}">주의</text>'
             f'<text class="l" x="40" y="{y+42}">VNC 7900은 비밀번호 없이(-nopw) 열리므로 외부에 노출되지 않도록 방화벽 등으로 제한하세요.</text>'
             f'<text class="s" x="40" y="{y+58}">초기 기동 첫 요청은 20~30초 소요 · ChatGPT 웹 UI 자동화이므로 OpenAI 서비스 약관 확인</text>')
    body = ''.join(o)
    return S._wrap(W, H, 'Cloudflare Turnstile 차단 시 수동 우회 — VNC 7900에서 사람이 한 번 클릭', body,
                   'README.md §트러블슈팅 · start.sh (x11vnc -nopw -rfbport 7900)',
                   'Cloudflare 사람인지 확인 화면에서 막혔을 때 VNC로 수동 우회하는 7단계')


def dashboard():
    W = 760
    kpis = [
        ('3.0', 'API 버전', '/health가 반환'),
        ('3', '모듈', f"Python {sum(LINES.values())}줄"),
        ('3', 'HTTP 엔드포인트', 'chat/completions · health · docs'),
        (str(len(REQS)), '고정 pip 의존성', 'requirements.txt'),
        ('2', '노출 포트', '8005 API · 7900 VNC'),
        ('30분', 'Keep-Alive 주기', '백그라운드 새로고침'),
        ('0', '자동화 테스트', 'README 명시'),
        ('16', '추적 파일', 'git ls-files'),
    ]
    colors = [PURPLE, CYAN, BLUE, GREEN, AMBER, PINK, RED, GREY]
    o = [EXTRA]
    y = 48
    per, gap = 4, 10
    cw = (W - 28 - (per - 1) * gap) / per
    for i, (val, lab, tag) in enumerate(kpis):
        r, c = divmod(i, per)
        x = 14 + c * (cw + gap)
        yy = y + r * 84
        col = colors[i % len(colors)]
        o.append(f'<rect class="card" x="{x:.1f}" y="{yy}" width="{cw:.1f}" height="74" rx="10"/>'
                 f'<rect x="{x:.1f}" y="{yy}" width="4" height="74" rx="2" fill="{col}"/>'
                 f'<text class="big" x="{x+12:.1f}" y="{yy+34}" style="fill:{col}">{E(val)}</text>'
                 f'<text class="kl" x="{x+12:.1f}" y="{yy+53}">{E(lab)}</text>'
                 f'<text class="tag" x="{x+12:.1f}" y="{yy+67}">{E(tag)}</text>')
    y += 2 * 84 + 10
    # module lines
    o.append(f'<rect class="card" x="14" y="{y}" width="360" height="150" rx="10"/>'
             f'<text class="pt" x="26" y="{y+23}">모듈별 줄 수</text>')
    mx = max(LINES.values()) or 1
    for i, (name, n) in enumerate(LINES.items()):
        ry = y + 40 + i * 28
        bw = 180 * n / mx
        o.append(f'<text class="mono" x="130" y="{ry+14}" text-anchor="end">{E(os.path.basename(name))}</text>'
                 f'<rect x="136" y="{ry+1}" width="{max(bw,2):.1f}" height="18" rx="4" fill="{[CYAN, BLUE, GREEN][i % 3]}"/>'
                 f'<text class="v" x="{142+bw:.1f}" y="{ry+15}">{n}</text>')
    # requirements
    x2 = 384
    o.append(f'<rect class="card" x="{x2}" y="{y}" width="{W-14-x2}" height="150" rx="10"/>'
             f'<text class="pt" x="{x2+12}" y="{y+23}">requirements.txt</text>')
    for i, r_ in enumerate(REQS):
        o.append(f'<text class="mono" x="{x2+12}" y="{y+42+i*18}">{E(r_)}</text>')
    y += 150 + 12
    # limitations
    o.append(f'<rect class="card" x="14" y="{y}" width="{W-28}" height="116" rx="10"/>'
             f'<text class="pt" x="26" y="{y+23}" style="fill:{RED}">README가 밝힌 현재 구현의 제약</text>'
             f'<text class="l" x="26" y="{y+45}">• messages의 마지막 메시지 내용만 프롬프트로 전달 — 이전 대화 내용과 role은 사용되지 않음</text>'
             f'<text class="l" x="26" y="{y+65}">• model 값은 요청 형식 호환용 — 실제 응답은 웹 UI에서 선택된 모델로 생성됨</text>'
             f'<text class="l" x="26" y="{y+85}">• 비스트리밍 응답은 choices[0].message만 포함 (id·usage 없음)</text>'
             f'<text class="l" x="26" y="{y+105}">• 브라우저 페이지 하나를 공유하므로 요청은 순차 처리하는 것이 안전</text>')
    y += 116
    return S._wrap(W, y + 30, 'chatgpt-free-proxy-api 저장소 현황 — 모듈·의존성·제약', ''.join(o),
                   'README.md · src/*.py · requirements.txt · docker-compose.yml · git ls-files',
                   'chatgpt-free-proxy-api의 버전, 모듈 줄 수, 의존성, 포트와 제약 사항')


if __name__ == '__main__':
    S.save(os.path.join(HERE, 'proxy-architecture.svg'), architecture())
    S.save(os.path.join(HERE, 'proxy-components.svg'), components())
    S.save(os.path.join(HERE, 'proxy-cloudflare-flow.svg'), cloudflare_flow())
    S.save(os.path.join(HERE, 'proxy-dashboard.svg'), dashboard())
    print('wrote 4 SVGs to', HERE)
