"""
AI 블로그 콘텐츠 생성 (Claude API 멀티모달)

시공 정보 + 사진을 기반으로 네이버 블로그 SEO에 최적화된 글을 생성합니다.
"""

import sys
import base64
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.config import settings

import anthropic


MODEL_ID = "claude-sonnet-4-20250514"

BLOG_SYSTEM_PROMPT = """당신은 인테리어 전문 블로그 글을 작성하는 마케팅 전문가입니다.
네이버 블로그 SEO에 최적화된 시공 사례 포스팅을 작성합니다.

## 글 구조 (반드시 따를 것)
1. **제목**: [지역] [평수] [건물유형] [스타일] 인테리어 시공사례 (키워드 포함)
2. **도입부**: 시공 개요 (지역, 평수, 건물유형, 가족 구성 등)
3. **시공 전 상태/고객 요청**: 고객이 원했던 것
4. **디자인 컨셉**: 스타일 설명
5. **공간별 시공 상세**: 거실, 주방, 침실, 화장실 등 (사진 설명 포함)
6. **사용 자재/마감재**: 구체적인 자재 언급
7. **시공 기간 및 비용**: (제공된 경우)
8. **마무리**: 업체 소개 + 상담 유도

## SEO 규칙
- 제목에 핵심 키워드 포함 (지역+평수+인테리어)
- 소제목은 <h2>, <h3> 태그 사용
- 본문 1,500자 이상
- 자연스러운 키워드 삽입 (키워드 스터핑 금지)
- 이미지 위치를 [IMAGE_1], [IMAGE_2] 등으로 표시

## 톤
- professional: 전문적이고 신뢰감 있는 톤
- friendly: 친근하고 따뜻한 톤
- luxurious: 고급스럽고 세련된 톤

## 출력 형식
HTML로 출력합니다. 네이버 에디터 호환 태그만 사용:
div, p, h2, h3, strong, em, br, img, span, ul, li
"""


def generate_blog_post(
    project_info: dict,
    photo_descriptions: list[dict],
    tone: str = "professional",
) -> dict:
    """Claude API로 블로그 글 생성

    Args:
        project_info: 시공 정보 (title, area_pyeong, style, region 등)
        photo_descriptions: 사진 정보 리스트 [{room_type, photo_type, image_base64}]
        tone: 글 톤 (professional, friendly, luxurious)

    Returns:
        {title, body_html, body_text, seo_keywords, model_used}
    """
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    # 사용자 메시지 구성
    user_content = []

    # 시공 정보 텍스트
    info_text = _format_project_info(project_info)
    user_content.append({
        "type": "text",
        "text": f"다음 인테리어 시공 사례에 대한 네이버 블로그 글을 작성해주세요.\n\n"
                f"## 시공 정보\n{info_text}\n\n"
                f"## 글 톤: {tone}\n\n"
                f"## 사진 {len(photo_descriptions)}장이 첨부되어 있습니다.\n"
                f"각 사진을 분석하여 공간별 설명에 활용해주세요.\n\n"
                f"## 출력 형식\n"
                f"1. 먼저 '제목:' 줄에 블로그 제목을 적어주세요.\n"
                f"2. '키워드:' 줄에 SEO 키워드 5개를 쉼표로 구분해주세요.\n"
                f"3. '본문:' 이후에 HTML 본문을 작성해주세요.",
    })

    # 사진 첨부 (최대 6장)
    for i, photo in enumerate(photo_descriptions[:6]):
        if photo.get("image_base64"):
            user_content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": photo["image_base64"],
                },
            })
            user_content.append({
                "type": "text",
                "text": f"[사진 {i+1}] 공간: {photo.get('room_type', '기타')}, 유형: {photo.get('photo_type', '시공 후')}",
            })

    # API 호출
    response = client.messages.create(
        model=MODEL_ID,
        max_tokens=4096,
        system=BLOG_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw_text = response.content[0].text

    # 파싱
    result = _parse_blog_response(raw_text)
    result["model_used"] = MODEL_ID
    return result


def _format_project_info(info: dict) -> str:
    lines = []
    if info.get("title"):
        lines.append(f"- 프로젝트명: {info['title']}")
    if info.get("region"):
        lines.append(f"- 지역: {info['region']}")
    if info.get("area_pyeong"):
        lines.append(f"- 면적: {info['area_pyeong']}평")
    if info.get("building_type"):
        lines.append(f"- 건물유형: {info['building_type']}")
    if info.get("style"):
        lines.append(f"- 스타일: {info['style']}")
    if info.get("duration_days"):
        lines.append(f"- 시공기간: {info['duration_days']}일")
    if info.get("budget_range"):
        lines.append(f"- 예산: {info['budget_range']}")
    if info.get("description"):
        lines.append(f"- 설명: {info['description']}")
    return "\n".join(lines) if lines else "정보 없음"


def _parse_blog_response(raw_text: str) -> dict:
    """AI 응답에서 제목, 키워드, 본문을 파싱"""
    title = ""
    keywords = []
    body_html = ""

    lines = raw_text.split("\n")
    mode = None

    body_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("제목:") or stripped.startswith("**제목:**"):
            title = stripped.replace("제목:", "").replace("**제목:**", "").replace("**", "").strip()
            mode = "title"
        elif stripped.startswith("키워드:") or stripped.startswith("**키워드:**"):
            kw_text = stripped.replace("키워드:", "").replace("**키워드:**", "").replace("**", "").strip()
            keywords = [k.strip() for k in kw_text.split(",") if k.strip()]
            mode = "keywords"
        elif stripped.startswith("본문:") or stripped.startswith("**본문:**"):
            mode = "body"
        elif mode == "body":
            body_lines.append(line)

    body_html = "\n".join(body_lines).strip()

    # HTML 태그가 없으면 단락으로 감싸기
    if not re.search(r"<(h[23]|div|p)\b", body_html):
        paragraphs = body_html.split("\n\n")
        body_html = "\n".join(f"<p>{p.strip()}</p>" for p in paragraphs if p.strip())

    # 순수 텍스트 추출
    body_text = re.sub(r"<[^>]+>", "", body_html)
    body_text = re.sub(r"\n{3,}", "\n\n", body_text).strip()

    if not title:
        title = "인테리어 시공 사례"

    return {
        "title": title,
        "body_html": body_html,
        "body_text": body_text,
        "seo_keywords": keywords,
    }


def generate_naver_html(title: str, body_html: str, photo_urls: list[str]) -> str:
    """네이버 에디터에 붙여넣기 가능한 HTML 생성

    이미지 placeholder를 실제 URL로 교체합니다.
    """
    html = body_html

    # [IMAGE_N] 플레이스홀더를 실제 이미지로 교체
    for i, url in enumerate(photo_urls):
        placeholder = f"[IMAGE_{i+1}]"
        img_tag = f'<div style="text-align:center;margin:20px 0;"><img src="{url}" style="max-width:100%;border-radius:8px;" alt="{title} 시공사진 {i+1}"></div>'
        html = html.replace(placeholder, img_tag)

    # 남은 플레이스홀더 제거
    html = re.sub(r"\[IMAGE_\d+\]", "", html)

    # 전체 래핑
    full_html = f"""<div style="max-width:800px;margin:0 auto;font-family:'Noto Sans KR',sans-serif;line-height:1.8;color:#333;">
<h2 style="font-size:24px;font-weight:bold;margin-bottom:20px;color:#222;">{title}</h2>
{html}
</div>"""

    return full_html
