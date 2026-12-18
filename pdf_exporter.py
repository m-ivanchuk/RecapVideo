"""
Модуль экспорта Markdown-отчётов в PDF высокого качества.
Ориентирован на удобное чтение игроками, геймдизайнерами и разработчиками.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

try:
    import markdown
except ImportError:
    markdown = None


def find_browser_executable() -> Optional[str]:
    """
    Ищет установленный headless-браузер (Google Chrome, Chromium, Edge, Brave)
    на macOS, Linux или Windows.
    """
    # 1. Проверяем переменную окружения
    env_browser = os.getenv("CHROME_BIN") or os.getenv("BROWSER_PATH")
    if env_browser and Path(env_browser).exists():
        return env_browser

    # 2. Стандартные пути для macOS
    if sys.platform == "darwin":
        mac_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            os.path.expanduser("~/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
        ]
        for p in mac_paths:
            if Path(p).exists():
                return p

    # 3. Стандартные пути для Windows
    elif sys.platform == "win32":
        win_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
        ]
        for p in win_paths:
            if Path(p).exists():
                return p

    # 4. Поиск в PATH (Linux / общие системы)
    common_names = [
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
        "brave-browser",
    ]
    for name in common_names:
        found = shutil.which(name)
        if found:
            return found

    return None


def get_html_styling() -> str:
    """CSS-стили для премиального оформления PDF-документа для игроков и геймдизайнеров."""
    return """
    <style>
        @page {
            size: A4 portrait;
            margin: 18mm 16mm 18mm 16mm;
            @bottom-right {
                content: counter(page);
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                font-size: 8pt;
                color: #94a3b8;
            }
        }

        *, *:before, *:after {
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            color: #1e293b;
            background-color: #ffffff;
            font-size: 10pt;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }

        /* Заголовки */
        h1 {
            color: #0f172a;
            font-size: 18pt;
            font-weight: 800;
            margin-top: 0;
            margin-bottom: 12px;
            padding-bottom: 8px;
            border-bottom: 2px solid #e2e8f0;
            page-break-after: avoid;
        }

        h2 {
            color: #1e293b;
            font-size: 13pt;
            font-weight: 700;
            margin-top: 20px;
            margin-bottom: 10px;
            padding-bottom: 4px;
            border-bottom: 1.5px solid #f1f5f9;
            page-break-after: avoid;
        }

        h3 {
            color: #334155;
            font-size: 11pt;
            font-weight: 600;
            margin-top: 14px;
            margin-bottom: 6px;
            page-break-after: avoid;
        }

        p {
            margin-top: 0;
            margin-bottom: 10px;
        }

        /* Ссылки и таймкоды */
        a {
            color: #2563eb;
            text-decoration: none;
            font-weight: 500;
        }
        a:hover {
            text-decoration: underline;
        }

        /* Бейджи таймкодов */
        a[href*="watch?v="], a[href*="youtu.be"] {
            display: inline-block;
            background-color: #eff6ff;
            color: #1d4ed8;
            border: 1px solid #bfdbfe;
            border-radius: 4px;
            padding: 1px 6px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 8.5pt;
            font-weight: 600;
            margin: 0 2px;
            text-decoration: none !important;
        }

        /* Блоки цитат и выносок */
        blockquote {
            margin: 12px 0;
            padding: 10px 16px;
            background-color: #f8fafc;
            border-left: 4px solid #3b82f6;
            border-radius: 0 6px 6px 0;
            color: #334155;
            font-size: 9.5pt;
            page-break-inside: avoid;
        }

        blockquote p:last-child {
            margin-bottom: 0;
        }

        /* Таблицы */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 14px 0;
            font-size: 9pt;
            page-break-inside: avoid;
        }

        th {
            background-color: #f1f5f9;
            color: #0f172a;
            font-weight: 700;
            text-align: left;
            padding: 8px 12px;
            border: 1px solid #cbd5e1;
            border-bottom: 2px solid #94a3b8;
        }

        td {
            padding: 7px 12px;
            border: 1px solid #e2e8f0;
            vertical-align: top;
        }

        tr:nth-child(even) td {
            background-color: #f8fafc;
        }

        /* Списки */
        ul, ol {
            margin-top: 0;
            margin-bottom: 12px;
            padding-left: 22px;
        }

        li {
            margin-bottom: 4px;
        }

        li > ul, li > ol {
            margin-top: 4px;
            margin-bottom: 4px;
        }

        /* Код */
        code {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 8.5pt;
            background-color: #f1f5f9;
            color: #0f172a;
            padding: 2px 5px;
            border-radius: 4px;
            border: 1px solid #e2e8f0;
        }

        pre {
            background-color: #0f172a;
            color: #f8fafc;
            padding: 12px;
            border-radius: 6px;
            overflow-x: auto;
            font-size: 8.5pt;
            line-height: 1.45;
            page-break-inside: avoid;
        }

        pre code {
            background-color: transparent;
            color: inherit;
            padding: 0;
            border: none;
        }

        /* Разделитель */
        hr {
            border: none;
            border-top: 1.5px solid #e2e8f0;
            margin: 18px 0;
        }

        /* Приоритеты бейджи */
        .badge-p0 {
            display: inline-block;
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #f87171;
            padding: 1px 6px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 8.5pt;
        }

        .badge-p1 {
            display: inline-block;
            background-color: #ffedd5;
            color: #9a3412;
            border: 1px solid #fb923c;
            padding: 1px 6px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 8.5pt;
        }

        .badge-p2 {
            display: inline-block;
            background-color: #e0f2fe;
            color: #0369a1;
            border: 1px solid #7dd3fc;
            padding: 1px 6px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 8.5pt;
        }

        /* Верхняя карточка метаданных */
        .meta-card {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 20px;
        }

        .meta-card ul {
            list-style: none;
            padding-left: 0;
            margin: 0;
            display: flex;
            flex-wrap: wrap;
            gap: 10px 24px;
        }

        .meta-card li {
            margin: 0;
            font-size: 9pt;
        }

        /* Футер страницы */
        .pdf-footer {
            margin-top: 30px;
            padding-top: 10px;
            border-top: 1px solid #e2e8f0;
            color: #94a3b8;
            font-size: 8pt;
            display: flex;
            justify-content: space-between;
        }
    </style>
    """


def enhance_html_content(html: str) -> str:
    """Обогащает HTML стилями бейджей приоритетов и метаданных."""
    # Подсветка [P0], [P1], [P2]
    html = re.sub(
        r'\[P0(?:\s+[^\]]+)?\]',
        lambda m: f'<span class="badge-p0">{m.group(0)}</span>',
        html
    )
    html = re.sub(
        r'\[P1(?:\s+[^\]]+)?\]',
        lambda m: f'<span class="badge-p1">{m.group(0)}</span>',
        html
    )
    html = re.sub(
        r'\[P2(?:\s+[^\]]+)?\]',
        lambda m: f'<span class="badge-p2">{m.group(0)}</span>',
        html
    )

    # Заворачиваем верхний список метаданных в красивую карточку
    # Ищем первый список после заголовка h1 (поддерживаем новый и старый форматы шапки)
    pattern = (
        r'(<h1\b[^>]*>.*?</h1>\s*)'
        r'(<ul>(?:(?!</ul>).)*?<strong>(?:Видео|Источник|Канал(?:\s*/\s*Хранилище)?|Навык(?:\s*\(Skill\))?)</strong>.*?</ul>)'
    )
    replacement = r'\1<div class="meta-card">\2</div>'
    html = re.sub(pattern, replacement, html, count=1, flags=re.DOTALL)

    return html


def markdown_to_html_document(markdown_text: str, title: Optional[str] = None) -> str:
    """Преобразует Markdown в законченный HTML-документ с типографикой."""
    if markdown is None:
        raise ImportError("Пакет 'markdown' не установлен. Установите его: pip install markdown")

    # Конвертируем Markdown в HTML
    md_extensions = [
        "extra",
        "tables",
        "fenced_code",
        "nl2br",
        "sane_lists",
        "toc",
    ]
    raw_html = markdown.markdown(markdown_text, extensions=md_extensions)
    enhanced_html = enhance_html_content(raw_html)

    doc_title = title or "Game Playtest Report"

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <title>{doc_title}</title>
    {get_html_styling()}
</head>
<body>
    {enhanced_html}
    <div class="pdf-footer">
        <span>🎮 Game Playtest Intelligence Hub &bull; Powered by Gemini Agentic Understanding</span>
        <span>Сгенерировано автоматически</span>
    </div>
</body>
</html>
"""


def render_pdf_with_chrome(html_content: str, browser_path: str) -> bytes:
    """Рендерит HTML в PDF через Headless Chrome / Chromium."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_html = Path(tmp_dir) / "report.html"
        tmp_pdf = Path(tmp_dir) / "report.pdf"

        tmp_html.write_text(html_content, encoding="utf-8")

        cmd = [
            browser_path,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}",
            str(tmp_html)
        ]

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if res.returncode != 0 and not tmp_pdf.exists():
                # Пробуем без =new для более старых версий Chromium
                cmd[1] = "--headless"
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        except Exception as e:
            raise RuntimeError(f"Ошибка вызова браузера для генерации PDF: {e}")

        if not tmp_pdf.exists() or tmp_pdf.stat().st_size == 0:
            err_msg = res.stderr or res.stdout or "Неизвестная ошибка"
            raise RuntimeError(f"Не удалось создать PDF через браузер: {err_msg}")

        return tmp_pdf.read_bytes()


def render_pdf_with_reportlab(markdown_text: str, title: Optional[str] = None) -> bytes:
    """Резервный чисто-питоновский рендеринг через ReportLab при отсутствии Chrome."""
    from io import BytesIO
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # Ищем доступный кириллический TTF-шрифт
    font_candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    font_registered = False
    for fc in font_candidates:
        if Path(fc).exists():
            try:
                pdfmetrics.registerFont(TTFont("ReportFont", fc))
                font_registered = True
                break
            except Exception:
                pass

    font_name = "ReportFont" if font_registered else "Helvetica"

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()

    body_style = ParagraphStyle("ReportBody", fontName=font_name, fontSize=10, leading=14, spaceAfter=8)
    h1_style = ParagraphStyle("ReportH1", fontName=font_name, fontSize=16, leading=20, spaceAfter=12, keepWithNext=True)

    story = [Paragraph(f"<b>{title or 'Game Playtest Report'}</b>", h1_style), Spacer(1, 10)]

    for line in markdown_text.splitlines():
        line = line.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue
        # Экранируем спецсимволы XML для ReportLab
        clean_line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(clean_line, body_style))

    doc.build(story)
    return buffer.getvalue()


def markdown_to_pdf(markdown_text: str, title: Optional[str] = None) -> bytes:
    """
    Главная точка входа: конвертирует Markdown в PDF байты.
    1. Пробует Headless Chrome / Chromium для идеального качества.
    2. Если браузер не найден или вернул ошибку — пробует fallback на ReportLab.
    """
    browser_path = find_browser_executable()
    if browser_path:
        try:
            html = markdown_to_html_document(markdown_text, title=title)
            return render_pdf_with_chrome(html, browser_path)
        except Exception as chrome_err:
            try:
                return render_pdf_with_reportlab(markdown_text, title=title)
            except ImportError:
                raise chrome_err
    return render_pdf_with_reportlab(markdown_text, title=title)
