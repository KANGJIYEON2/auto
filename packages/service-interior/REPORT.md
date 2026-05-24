# 인테리어 마케팅 자동화 서비스 - 프로젝트 보고서

> 작성일: 2026-05-16

---

## 1. 프로젝트 개요

### 1-1. 한 줄 요약
**인테리어 업체가 시공 사진만 올리면, AI가 블로그 글을 자동 생성하고 포트폴리오까지 만들어주는 마케팅 자동화 도구**

### 1-2. 만들게 된 배경

12개 업종의 반복 업무를 조사한 결과, **건설/인테리어** 업종이 가장 높은 자동화 기회를 보였다.

| 평가 기준 | 건설/인테리어 | 법무사 | 프리랜서 |
|-----------|:---:|:---:|:---:|
| AI 대체 위험 | **낮음** | 낮음 | 중간 |
| 기존 솔루션 공백 | **거대** | 거대 | 큼 |
| 1인 개발 가능 | **O** | O | O |
| 시장 규모 | **8만+** | 5,000 | 200만 |
| 지불 의향 (B2B) | **높음** | 높음 | 낮음 |

그 중에서도 **"마케팅"**이 가장 큰 고통 포인트로 확인되었다.

---

## 2. 시장 조사 요약

### 2-1. 인테리어 업체의 핵심 고통

```
시공 완료 → 사진 촬영 → 보정 → 블로그 글쓰기 → 여러 채널에 올리기
                              ↑
                        여기서 99%가 포기
```

- 시공은 잘하는데 **글을 못 씀/안 씀**
- 블로그 1건 제대로 쓰려면 **2시간+** 소요
- 낮에 현장, 저녁에 마케팅 → **지속 불가능**
- 결국 **블로그 대행에 월 30~80만원** 지출하거나 **아예 안 함**

### 2-2. 고객 유입 경로 (왜 블로그가 중요한가)

| 채널 | 비중 | 비고 |
|------|:---:|------|
| **네이버 블로그/플레이스** | 30~40% | 핵심. 상위 노출 시 월 견적 15건+ |
| 지인 소개 | 20~30% | 강하지만 감소 추세 |
| 오늘의집/집닥 | 15~25% | 빠르게 성장 중 |
| 인스타그램 | 5~10% | 브랜드 인지 기여 |
| 유료 광고 | 5~10% | CPC 높음 |

**블로그 안 하면 고객이 안 온다.**

### 2-3. 경쟁 현황 - 명확한 시장 공백

| 구분 | 있는 것 | 없는 것 |
|------|---------|---------|
| 해외 | CompanyCam (시공사진→포트폴리오) | 한국 플랫폼(네이버/카카오) 연동 |
| 한국 블로그 자동화 | 블로그웍스, 오토판다 (범용) | **인테리어 특화** 도구 |
| AI 이미지 | RoomGPT, Interior AI (디자인 생성) | 시공사진 자동 보정/포트폴리오화 |
| 마케팅 대행 | 크몽 7,210개+ 서비스 | 도구가 아닌 사람 의존 |

> **"시공 사진만 찍으면 → AI가 보정 + 글 작성 + 네이버 블로그/인스타에 배포"**
> 이걸 해주는 인테리어 특화 도구가 **한국에 0개**

### 2-4. 왜 AI에 대체되지 않는가

| AI 에이전트 | 현재 상태 | 이 도구와의 차이 |
|------------|----------|----------------|
| OpenAI Operator | $200/월, 브라우저 한정 | 네이버 블로그 SEO 모름 |
| Claude Computer Use | 베타, 불안정 | 인테리어 도메인 지식 없음 |
| 범용 AI 글쓰기 | ChatGPT 등 | 네이버 에디터 호환 HTML 못 만듦 |

**한국 네이버 생태계 + 인테리어 도메인 지식**이 자연 해자(moat)

---

## 3. 수익화 모델

### 3-1. 가격 전략

| 비교 대상 | 월 비용 |
|-----------|---------|
| 블로그 대행사 (기본) | **30~80만원** |
| 블로그 대행사 (프리미엄) | **80~200만원** |
| **이 도구** | **4.9~9.9만원** |

핵심 메시지: **"대행사 월 80만원 → 직접 월 9.9만원으로"**

### 3-2. 플랜 구성

| 플랜 | 월 가격 | 내용 |
|------|---------|------|
| 무료 | 0원 | 월 3편 생성, 갤러리 1개 |
| 베이직 | 4.9만원 | 월 15편, 갤러리 5개 |
| 프로 | 9.9만원 | 월 30편, 무제한 갤러리, 이미지 보정 |

### 3-3. ROI

- 인테리어 계약 건당 평균 **2,000만원**
- 월 1건만 수주해도 도구 비용의 **200배** ROI
- 타겟 시장: 건설/인테리어 등록 업체 **8만+**

### 3-4. 수익 시뮬레이션 (1년 목표)

| 지표 | 수치 |
|------|------|
| 유료 전환 목표 | 100명 |
| 평균 구독료 | 월 7만원 |
| **월 매출** | **700만원** |
| AI API 비용 | 월 5만원 미만 |
| 인프라 비용 | 월 20만원 이하 |

---

## 4. 제품 기능 (MVP)

### 4-1. 핵심 흐름

```
① 시공 사진 업로드 (드래그앤드롭)
    ↓
② AI 자동 보정 (밝기/수평/색감)
    ↓
③ AI 블로그 글 자동 생성 (Claude API, 네이버 SEO 최적화)
    ↓
④ HTML 복사 → 네이버 블로그에 붙여넣기
    ↓
⑤ 공개 포트폴리오 링크 → 고객에게 공유
```

### 4-2. 기능 목록

| 기능 | 상태 | 설명 |
|------|:---:|------|
| 시공 프로젝트 관리 | ✅ 구현 | 제목, 면적, 스타일, 지역, 건물유형, 기간, 예산, 설명 |
| 사진 업로드 | ✅ 구현 | 드래그앤드롭, before/after/progress 태그, 공간 유형 선택 |
| AI 이미지 보정 | ✅ 구현 | CLAHE 밝기/대비 + Hough Line 수평 + Gray World 색감 |
| AI 블로그 생성 | ✅ 구현 | Claude 멀티모달, 네이버 SEO 맞춤, 톤 선택 (전문/친근/고급) |
| HTML 복사 | ✅ 구현 | 네이버 에디터 호환 HTML, 클립보드 API |
| Before/After 갤러리 | ✅ 구현 | room_type 기반 자동 매칭 |
| 공개 포트폴리오 | ✅ 구현 | slug 기반 공유 링크, 조회수 추적 |
| 인증 (로그인/가입) | ✅ 구현 | JWT 토큰, 이메일/비밀번호 |

### 4-3. Phase 2 (향후)

- 인스타그램 자동 포스팅 (Instagram Graph API)
- 키워드 분석 대시보드
- 견적 문의 폼
- 결제/구독 연동 (토스페이먼츠)

---

## 5. 기술 아키텍처

### 5-1. 전체 구조

```
┌─────────────┐     ┌─────────────────────┐     ┌──────────────┐
│  Frontend   │────▶│  Backend (FastAPI)   │────▶│  Claude API  │
│  Vite+React │     │  + service-interior  │     │  (멀티모달)  │
│  :5173      │     │  :8000               │     └──────────────┘
└─────────────┘     │                      │
                    │  SQLite / PostgreSQL  │
                    │  S3 / 로컬 스토리지   │
                    └─────────────────────-─┘
```

### 5-2. 기술 스택

| 레이어 | 기술 | 비고 |
|--------|------|------|
| 프론트엔드 | Vite + React + TypeScript + Tailwind | SPA |
| 백엔드 | FastAPI + SQLAlchemy + Pydantic | 3계층 아키텍처 |
| DB | SQLite (개발) / PostgreSQL (프로덕션) | Alembic 마이그레이션 |
| 파일 저장 | 로컬 스토리지 (개발) / AWS S3 (프로덕션) | presigned URL |
| AI 글 생성 | Claude API (claude-sonnet-4) | 멀티모달 (이미지 입력) |
| 이미지 보정 | OpenCV + Pillow | CLAHE, Hough Transform |
| 인증 | JWT (access + refresh token) | bcrypt 해싱 |

### 5-3. AI API 비용

| 모델 | 블로그 1편 비용 | 월 30편 비용 |
|------|:---------:|:---------:|
| Claude Haiku 4.5 | ~$0.013 | ~$0.39 |
| Claude Sonnet 4 | ~$0.038 | ~$1.13 |
| GPT-4o mini | ~$0.002 | ~$0.06 |

**글 생성 비용은 사실상 무시할 수 있는 수준** (유저 100명 기준 월 $5 미만)

### 5-4. 프로젝트 구조

```
packages/
├── backend/                    # FastAPI 공용 백엔드
│   └── app/
│       ├── main.py             # 앱 진입점 + 라우터 등록
│       ├── config.py           # 환경변수 설정
│       ├── database.py         # SQLAlchemy 엔진
│       ├── models/             # DB 모델 10개
│       │   ├── interior_project.py   ← NEW
│       │   ├── project_photo.py      ← NEW
│       │   ├── generated_content.py  ← NEW
│       │   ├── portfolio.py          ← NEW
│       │   └── (user, tool 등 기존)
│       ├── routers/            # API 라우터
│       │   ├── storage.py      ← NEW (로컬 파일 서빙)
│       │   └── (auth, tools, admin)
│       └── services/
│           └── s3_service.py   # S3 + 로컬 스토리지 폴백
│
├── service-interior/           # 인테리어 마케팅 서비스 ← NEW
│   ├── interior/
│   │   ├── router.py           # API 엔드포인트 20개
│   │   ├── schemas.py          # Pydantic 스키마 20개+
│   │   ├── service.py          # 비즈니스 로직
│   │   ├── tool_image.py       # 이미지 보정 (OpenCV)
│   │   └── tool_content.py     # AI 글 생성 (Claude)
│   └── requirements.txt
│
└── frontend/                   # Vite + React SPA ← NEW
    ├── src/
    │   ├── api/                # API 클라이언트
    │   ├── components/interior/  # 컴포넌트
    │   ├── layouts/            # 레이아웃
    │   ├── pages/interior/     # 페이지
    │   └── stores/             # Zustand 상태
    └── package.json
```

### 5-5. API 엔드포인트 (20개)

| 구분 | Method | Path | 설명 |
|------|--------|------|------|
| 프로젝트 | POST | /projects | 생성 |
| | GET | /projects | 목록 |
| | GET | /projects/{id} | 상세 |
| | PUT | /projects/{id} | 수정 |
| | DELETE | /projects/{id} | 삭제 |
| 사진 | POST | /projects/{id}/photos/upload-url | 업로드 URL 발급 |
| | POST | /projects/{id}/photos | 등록 |
| | GET | /projects/{id}/photos | 목록 |
| | PUT | /projects/{id}/photos/{pid} | 수정 |
| | DELETE | /projects/{id}/photos/{pid} | 삭제 |
| | POST | /projects/{id}/photos/{pid}/enhance | 단일 보정 |
| | POST | /projects/{id}/photos/enhance-all | 일괄 보정 |
| | GET | /projects/{id}/photos/before-after | B/A 매칭 |
| 콘텐츠 | POST | /projects/{id}/generate-blog | AI 생성 |
| | GET | /projects/{id}/contents | 목록 |
| | GET | /projects/{id}/contents/{cid} | 상세 |
| | PUT | /projects/{id}/contents/{cid} | 편집 |
| | DELETE | /projects/{id}/contents/{cid} | 삭제 |
| | GET | /projects/{id}/contents/{cid}/copy-html | HTML 복사 |
| 포트폴리오 | POST | /projects/{id}/portfolio | 생성 |
| | PUT | /projects/{id}/portfolio | 수정 |
| | GET | /portfolio/{slug} | 공개 조회 |

---

## 6. 시장 조사 근거

### 6-1. 조사 범위

| 조사 항목 | 내용 |
|-----------|------|
| RPA/자동화 시장 규모 | 글로벌 $35B(2026) → $247B(2035), CAGR 24% |
| 12개 업종별 반복 업무 | 부동산, 세무, 병원, 셀러, 법률, 건설, 학원, 프리랜서, 외식, 보험, 공무원, HR |
| 인테리어 마케팅 실태 | 네이버 블로그 중심, 대행 시장 크몽 7,210개+ |
| 경쟁 솔루션 분석 | CompanyCam, 블로그웍스, 오토판다 등 |
| Indie Hacker 성공/실패 패턴 | n8n ($2.5B), Formula Bot ($220K MRR) 등 |
| AI Computer Use 위협 분석 | 2-3년 내 경량 RPA 시장 잠식 가능성 |

### 6-2. 핵심 설문/통계 데이터

| 출처 | 핵심 수치 |
|------|-----------|
| 오픈서베이 2025 (직장인 2,400명) | 엑셀 복붙, 데이터 입력이 시간 낭비 1위 |
| 사람인 설문 | 직장인 70%가 보고서 스트레스, 업무시간 1/3 소비 |
| Automation Anywhere 글로벌 | 데이터 입력이 가장 싫은 사무 업무 1위 |
| ProcessMaker (4백만 데이터) | 사무직 연 52,000회 복사-붙여넣기 수행 |
| Micro SaaS 통계 | 92%가 18개월 내 실패, 1위 원인: 시장 수요 부재(42%) |

### 6-3. 건설/인테리어 선정 근거

1. **경쟁 공백이 거대** - 기존이 엑셀 템플릿/비즈폼 수준, 클라우드/모바일 솔루션 사실상 전무
2. **AI 대체 어려움** - 네이버 블로그 SEO + 한국 플랫폼 연동은 도메인 해자
3. **B2B라 돈을 냄** - 계약 건당 2,000만원 시장, 마케팅에 월 100~400만원 지출 중
4. **1인 개발 가능** - 기술적 난이도 낮고 기존 솔루션이 엑셀 수준
5. **3개월 현장 경험** - 도메인 이해도 보유 (Indie Hacker 성공 패턴 1위: "본인이 겪은 문제를 푸는 것")

---

## 7. 리스크 및 대응

| 리스크 | 심각도 | 대응 |
|--------|:---:|------|
| 네이버 블로그 API 제한 | 중 | 임시저장/클립보드 복사 방식으로 우회 |
| AI 글 저품질 판정 | 중 | 실제 시공 데이터 혼합 + 사용자 편집 단계로 고유성 확보 |
| 사장님 IT 리터러시 | 중 | 사진만 올리면 끝나는 UX, 최소한의 입력 |
| "대행에 맡기면 되지" | 중 | 대행비 1/3~1/5 가격 + 즉시성으로 차별화 |
| AI Computer Use 위협 | 낮음 | 네이버/오늘의집 연동은 한국 특화, 2-3년 내 대체 어려움 |

---

## 8. 실행 방법

### 8-1. 로컬 실행

```bash
# 백엔드
cd packages/backend
pip install -r requirements.txt
pip install anthropic opencv-python-headless
DATABASE_URL="sqlite:///./auto_tools.db" uvicorn app.main:app --port 8000

# 프론트엔드
cd packages/frontend
npm install
npm run dev
```

### 8-2. 접속 정보

| 서비스 | URL |
|--------|-----|
| 프론트엔드 | http://localhost:5173 |
| 백엔드 API | http://localhost:8000 |
| API 문서 (Swagger) | http://localhost:8000/docs |
| 테스트 계정 | admin@interior.com / 1234 |

### 8-3. AI 블로그 생성 사용 시

```bash
# .env 파일에 추가
ANTHROPIC_API_KEY=sk-ant-api03-...
```

---

## 9. 참고 자료 (조사 출처)

### 시장 조사
- [Fortune Business Insights - RPA Market Report 2034](https://www.fortunebusinessinsights.com/robotic-process-automation-rpa-market-102042)
- [Precedence Research - RPA Market Size](https://www.precedenceresearch.com/robotic-process-automation-market)
- [오픈서베이 - 업무 툴 트렌드 2025](https://blog.opensurvey.co.kr/featured/ds-working-tool-2025-2/)
- [삼성SDS - 반복 업무 자동화](https://www.samsungsds.com/kr/insights/hongly-220623.html)
- [Automation Anywhere - Most Hated Office Tasks](https://www.automationanywhere.com/company/press-room/global-research-reveals-worlds-most-hated-office-tasks)

### 인테리어 마케팅
- [Bizer - 인테리어 블로그 마케팅 시작법](https://www.bizer.co.kr/community/detail?index=163)
- [Keyzard - 인테리어 마케팅, 왜 우리 업체만 조용할까](https://www.keyzard.cc/harangmarketing/nb/224031310332)
- [오늘의집 파트너 하우스](https://pro.ohou.se/)
- [CompanyCam - Before/After Photo Tool](https://companycam.com/resources/blog/best-before-after-photo-tool-for-contractors)
- [로카포스팅 - 블로그 마케팅 대행 비용 2026](https://locaposting.com/blog/blog-marketing-cost)

### 기술
- [네이버 오픈 API](https://naver.github.io/naver-openapi-guide/apilist.html)
- [Instagram Graph API](https://developers.facebook.com/docs/instagram-api)
- [Claude API Pricing](https://docs.anthropic.com/en/docs/about-claude/pricing)
- [Autoenhance.ai - 부동산/인테리어 사진 보정](https://autoenhance.ai/)

### Indie Hacker 사례
- [n8n - Solo Founder $2.5B](https://solofounders.com/blog/how-a-solo-founder-turned-a-side-project-into-a-2-5b-workflow-automation-giant)
- [Formula Bot - $220K MRR](https://medium.com/@theabhishek.040/solo-developers-building-100k-1m-revenue-micro-saas-2024-110838470a2a)
- [92% of Micro SaaS Fail](https://www.rockingweb.com.au/18-month-rule-micro-saas-startup-failure-analysis/)
