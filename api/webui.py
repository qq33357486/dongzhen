# -*- coding: utf-8 -*-
"""极简首页（照上游 GitHub Pages 样板 static/index.html 复刻，品牌换成洞真）：
- GET /                      渲染 templates/index.html：指纹库加载提示 + 三次挑战/重新生成/
  计算归因概率 三件套 + 结果区；归因计算全部在浏览器本地完成
  （/static/pages-app.js + fingerprint-core.js + challenge-browser.js）；
- GET /data/unified_bank.json 页面异步加载的统一指纹库（与服务器判定同一份 config.BANK_PATH）；
- GET /static/*              静态资源（main.py 挂载）。

AI 提示词内藏：模板里 <script type="text/markdown" id="ai-instructions">（内容=AI_INSTRUCTIONS，
与 /llms.txt 同源），对 AI 抓取可读、对人不可见。

旧版全功能 web 工具页（在线建库/自动采集/API 测试/bank 管理）已整体下线：
对应 /api/challenges、/api/analyze、/api/test/probe、/api/bank(s)、/api/enroll/auto
全部删除，不再返回 400 占位（线上暴露面最小，见 tests/test_webui.py）。
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from api.ai_instructions import AI_INSTRUCTIONS, PUBLIC_BASE_URL
from api.config import BANK_PATH, TEMPLATES_DIR

router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

DISCOVERY_LINK_HEADER = (
    '</llms.txt>; rel="alternate"; type="text/plain", '
    '</openapi.json>; rel="service-desc"; type="application/json"'
)
HOME_HEADERS = {
    "Link": DISCOVERY_LINK_HEADER,
    "Vary": "Accept",
}
ROBOTS_TXT = (
    "User-agent: *\n"
    "Allow: /\n"
    "\n"
    f"# AI API instructions: {PUBLIC_BASE_URL}/llms.txt\n"
    f"# OpenAPI schema: {PUBLIC_BASE_URL}/openapi.json\n"
)


def _prefers_plain_text(accept: str) -> bool:
    """Accept 显式偏好纯文本/Markdown（且未包含 text/html）时直接返回说明文本。"""
    accept_lower = accept.lower()
    if "text/html" in accept_lower:
        return False
    return "text/plain" in accept_lower or "text/markdown" in accept_lower


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    """主页 = 极简本地归因页；支持 Accept 内容协商与发现响应头。"""
    if _prefers_plain_text(request.headers.get("accept", "")):
        return PlainTextResponse(
            AI_INSTRUCTIONS,
            media_type="text/plain; charset=utf-8",
            headers=HOME_HEADERS,
        )
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"ai_instructions": AI_INSTRUCTIONS},
        headers=HOME_HEADERS,
    )


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots_txt():
    """爬虫与 AI 抓取入口：允许访问并指向 /llms.txt 与 /openapi.json。"""
    return PlainTextResponse(ROBOTS_TXT, media_type="text/plain; charset=utf-8")


@router.get("/data/unified_bank.json")
def unified_bank_json():
    """页面本地归因要拉的统一指纹库（与服务器判定用同一份文件，无单独副本）。"""
    return FileResponse(BANK_PATH, media_type="application/json")
