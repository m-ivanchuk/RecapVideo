"""
Модуль для извлечения метаданных видео YouTube:
- Название видео
- Название канала и ссылка на канал
- Количество просмотров
- Превью (thumbnail)
Без необходимости в сторонних API-ключах.
"""

import html as html_lib
import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional


def format_views(views: Optional[int]) -> str:
    """Форматирует число просмотров в читаемый вид (например: '21 100')."""
    if views is None:
        return "Не определено"
    return f"{views:,}".replace(",", " ")


def _clean_single_line(value: str) -> str:
    """Убирает переносы строк и лишние пробелы из текстового атрибута."""
    return re.sub(r"\s+", " ", value).strip()


def _decode_json_string(raw: str) -> str:
    """Безопасно декодирует содержимое JSON-строки (включая \\uXXXX и экранированные кавычки)."""
    try:
        return json.loads(f'"{raw}"')
    except Exception:
        return raw


def _parse_youtube_html_metadata(page_html: str) -> Dict[str, Any]:
    """
    Извлекает метаданные YouTube из HTML-страницы (ytInitialPlayerResponse / meta-теги)
    как основной источник просмотров и резервный источник названия и канала.
    """
    parsed: Dict[str, Any] = {}

    # 1. Ищем блок videoDetails (самый надежный источник именно для открытого видео)
    vd_match = re.search(r'"videoDetails"\s*:\s*\{', page_html)
    search_scope = page_html[vd_match.start() : vd_match.start() + 6000] if vd_match else page_html

    vm = re.search(r'"viewCount"\s*:\s*"(\d+)"', search_scope)
    if not vm and vd_match:
        vm = re.search(r'"viewCount"\s*:\s*"(\d+)"', page_html)
    if vm:
        parsed["views"] = int(vm.group(1))

    tm = re.search(r'"title"\s*:\s*"((?:\\.|[^"\\])+)"', search_scope)
    if tm:
        parsed["title"] = _clean_single_line(_decode_json_string(tm.group(1)))

    am = re.search(r'"author"\s*:\s*"((?:\\.|[^"\\])+)"', search_scope)
    if am:
        parsed["channel_name"] = _clean_single_line(_decode_json_string(am.group(1)))

    if not parsed.get("channel_name"):
        owner_match = re.search(r'"ownerChannelName"\s*:\s*"((?:\\.|[^"\\])+)"', page_html)
        if owner_match:
            parsed["channel_name"] = _clean_single_line(_decode_json_string(owner_match.group(1)))

    profile_match = re.search(r'"ownerProfileUrl"\s*:\s*"((?:\\.|[^"\\])+)"', page_html)
    if profile_match:
        parsed["channel_url"] = _decode_json_string(profile_match.group(1)).strip()
    else:
        ch_id_match = re.search(r'"channelId"\s*:\s*"(UC[a-zA-Z0-9_-]+)"', search_scope)
        if ch_id_match:
            parsed["channel_url"] = f"https://www.youtube.com/channel/{ch_id_match.group(1)}"

    # 2. Резервные meta/link теги, если JSON-поля не нашлись
    if not parsed.get("title"):
        og_title = re.search(
            r'<meta\s+property="og:title"\s+content="([^"]+)"', page_html, flags=re.IGNORECASE
        )
        if og_title:
            parsed["title"] = _clean_single_line(html_lib.unescape(og_title.group(1)))

    if not parsed.get("channel_name"):
        author_tag = re.search(
            r'<link\s+itemprop="name"\s+content="([^"]+)"', page_html, flags=re.IGNORECASE
        )
        if author_tag:
            parsed["channel_name"] = _clean_single_line(html_lib.unescape(author_tag.group(1)))

    return parsed


def fetch_youtube_metadata(url: str) -> Dict[str, Any]:
    """
    Извлекает название, автора/канал, ссылку на канал и количество просмотров.
    """
    meta: Dict[str, Any] = {
        "title": "YouTube Video",
        "channel_name": "Неизвестный канал",
        "channel_url": "",
        "views": None,
        "views_formatted": "—",
        "thumbnail_url": ""
    }

    clean_url = url.strip()
    if not clean_url:
        return meta

    # 1. Запрос oEmbed для получения названия, канала и ссылки на автора
    encoded_url = urllib.parse.quote(clean_url, safe="")
    oe_url = f"https://www.youtube.com/oembed?url={encoded_url}&format=json"
    try:
        req = urllib.request.Request(
            oe_url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("title"):
                meta["title"] = _clean_single_line(str(data["title"]))
            if data.get("author_name"):
                meta["channel_name"] = _clean_single_line(str(data["author_name"]))
            if data.get("author_url"):
                meta["channel_url"] = str(data["author_url"]).strip()
            if data.get("thumbnail_url"):
                meta["thumbnail_url"] = str(data["thumbnail_url"]).strip()
    except Exception:
        pass

    # 2. Запрос HTML страницы для извлечения счетчика просмотров и резервных метаданных
    try:
        req_page = urllib.request.Request(
            clean_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9"
            }
        )
        with urllib.request.urlopen(req_page, timeout=8) as resp:
            page_html = resp.read().decode("utf-8", errors="ignore")
            html_meta = _parse_youtube_html_metadata(page_html)

            if html_meta.get("views") is not None:
                v_num = html_meta["views"]
                meta["views"] = v_num
                meta["views_formatted"] = format_views(v_num)

            if meta["title"] == "YouTube Video" and html_meta.get("title"):
                meta["title"] = html_meta["title"]
            if meta["channel_name"] == "Неизвестный канал" and html_meta.get("channel_name"):
                meta["channel_name"] = html_meta["channel_name"]
            if not meta["channel_url"] and html_meta.get("channel_url"):
                meta["channel_url"] = html_meta["channel_url"]
    except Exception:
        pass

    return meta
