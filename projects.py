"""
Модуль управления проектами на основе папок внутри reports/.
Каждая папка внутри reports/ (например, reports/my_project) — это отдельный проект/игра.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class Project:
    name: str        # Имя папки, например 'my_project'
    path: Path       # Путь к папке reports/my_project

    @property
    def display_name(self) -> str:
        return self.name

    @property
    def context_file(self) -> Path:
        """Путь к файлу постоянного контекста проекта."""
        return self.path / "project_context.md"

    def get_context(self) -> str:
        """Считывает сохраненный общий контекст игры (о чем игра, механики, кор-фичи)."""
        if self.context_file.exists():
            try:
                return self.context_file.read_text(encoding="utf-8").strip()
            except Exception:
                pass
        return ""

    def save_context(self, text: str) -> None:
        """Сохраняет общий контекст игры в файл проекта."""
        self.path.mkdir(parents=True, exist_ok=True)
        self.context_file.write_text(text.strip(), encoding="utf-8")


class ProjectManager:
    """Управляет проектами игр на основе структуры папок в reports/."""

    BASE_DIR = Path("reports")
    DEFAULT_PROJECT_NAME = "my_project"

    @classmethod
    def init(cls):
        """Гарантирует существование папки reports/."""
        cls.BASE_DIR.mkdir(exist_ok=True)

    @classmethod
    def list_projects(cls) -> List[Project]:
        """
        Возвращает список всех проектов (папок внутри reports/).
        Если папок нет, но в корне reports/ есть файлы, добавляет 'Общие'.
        """
        cls.init()
        projects = []
        for item in sorted(cls.BASE_DIR.iterdir()):
            if item.is_dir() and not item.name.startswith("."):
                projects.append(Project(name=item.name, path=item))

        # Если папок пока нет, создаем чистый стартовый проект 'my_project'
        if not projects:
            default_path = cls.BASE_DIR / cls.DEFAULT_PROJECT_NAME
            default_path.mkdir(exist_ok=True)
            projects.append(Project(name=cls.DEFAULT_PROJECT_NAME, path=default_path))

        return projects

    @classmethod
    def get_project(cls, name: str) -> Optional[Project]:
        """Получает проект по имени папки."""
        path = cls.BASE_DIR / name
        if path.is_dir():
            return Project(name=name, path=path)
        return None

    @classmethod
    def create_project(cls, name: str, context: str = "") -> Project:
        """Создает новую папку проекта внутри reports/ с опциональным контекстом."""
        clean_name = re.sub(r"[\\/]+", "_", name.strip()).strip(".")
        if not clean_name:
            clean_name = cls.DEFAULT_PROJECT_NAME
        path = cls.BASE_DIR / clean_name
        path.mkdir(parents=True, exist_ok=True)
        proj = Project(name=clean_name, path=path)
        if context.strip():
            proj.save_context(context)
        return proj

    @classmethod
    def get_project_context(cls, project_name: str) -> str:
        """Считывает постоянный контекст проекта."""
        proj = cls.get_project(project_name)
        return proj.get_context() if proj else ""

    @classmethod
    def save_project_context(cls, project_name: str, context: str) -> None:
        """Сохраняет постоянный контекст проекта."""
        proj = cls.get_project(project_name)
        if proj:
            proj.save_context(context)

    @staticmethod
    def _parse_markdown_link(val: str) -> Tuple[str, str]:
        """
        Разбирает markdown-ссылку '[текст](url)'.
        Корректно обрабатывает квадратные и круглые скобки внутри заголовка.
        Возвращает (text, url) или ("", ""), если строка не является ссылкой.
        """
        clean = val.strip()
        m = re.match(r"^\[(.+)\]\((https?://\S+)\)$", clean)
        if m:
            return m.group(1).strip(), m.group(2).strip()
        m = re.match(r"^\[(.+)\]\(([^)]+)\)$", clean)
        if m:
            return m.group(1).strip(), m.group(2).strip()
        return "", ""

    @classmethod
    def parse_report_metadata(cls, text: str) -> Dict[str, str]:
        """
        Извлекает метаданные видео и канала из шапки Markdown-отчета.
        Поддерживает как текущий формат ('Источник', 'Канал / Хранилище', 'Параметры', 'Навык (Skill)'),
        так и старый формат ('Видео', 'Канал', 'Просмотры').
        """
        h1_title = ""
        video_url = ""
        video_title = ""
        raw_source_title = ""
        channel_name = ""
        channel_url = ""
        views_str = ""
        skill_name = ""
        model_name = ""
        analyzed_at = ""

        seen_header_content = False

        for line in text.splitlines()[:25]:
            stripped = line.strip()
            if not stripped:
                continue
            # Останавливаемся на разделителе шапки, чтобы не зацепить тело отчета
            if seen_header_content and re.fullmatch(r"[-*_]{3,}", stripped):
                break
            seen_header_content = True

            # Заголовок вида "# 📊 Анализ видео: <Название>"
            if not h1_title:
                h1_match = re.match(
                    r"^#\s+(?:[^\wА-Яа-яЁё]*\s*)?Анализ видео\s*:\s*(.+)$",
                    stripped,
                )
                if h1_match:
                    h1_title = h1_match.group(1).strip()
                    continue

            # Пункты списка метаданных вида "- **Ключ**: Значение"
            field_match = re.match(r"^[-*]\s*\*\*(.+?)\*\*\s*:?\s*(.+)$", stripped)
            if not field_match:
                continue

            key = field_match.group(1).strip().rstrip(":").strip().lower()
            val = field_match.group(2).strip()
            if not val:
                continue

            if key in ("источник", "видео"):
                link_text, link_url = cls._parse_markdown_link(val)
                if link_text or link_url:
                    video_title = link_text
                    video_url = link_url
                elif val.startswith(("http://", "https://")):
                    video_url = val
                else:
                    raw_source_title = val

            elif key in ("канал / хранилище", "канал/хранилище", "канал", "хранилище"):
                link_text, link_url = cls._parse_markdown_link(val)
                if link_text or link_url:
                    channel_name = link_text
                    channel_url = link_url
                else:
                    channel_name = val

            elif key in ("параметры", "просмотры"):
                if val not in ("—", "-", "–", "Не определено"):
                    views_str = val

            elif key in ("навык (skill)", "навык", "skill"):
                skill_name = val

            elif key == "модель":
                model_name = val

            elif key == "дата анализа":
                analyzed_at = val

        # Разрешаем итоговое название видео:
        # 1) из ссылки в поле Источник/Видео
        # 2) из заголовка H1 "# 📊 Анализ видео: ..." (без суффикса "(Локальное видео)")
        # 3) из сырого текста поля Источник (с очисткой дублирующего "(<канал>)")
        # 4) из URL (для старых отчетов без заголовка)
        if not video_title:
            if h1_title:
                video_title = h1_title
            elif raw_source_title:
                cleaned = raw_source_title
                if channel_name and cleaned.endswith(f" ({channel_name})"):
                    cleaned = cleaned[: -len(f" ({channel_name})")].strip()
                video_title = cleaned
            elif video_url:
                video_title = video_url

        return {
            "video_url": video_url,
            "video_title": video_title,
            "channel_name": channel_name,
            "channel_url": channel_url,
            "views": views_str,
            "skill": skill_name,
            "model": model_name,
            "analyzed_at": analyzed_at,
        }

    @classmethod
    def list_reports(cls, project_name: str) -> List[Dict[str, Any]]:
        """
        Возвращает список отчетов по видео (файлы recap_*.md) из папки reports/<project_name>.
        """
        proj = cls.get_project(project_name)
        if not proj:
            return []

        reports = []
        for file in sorted(proj.path.glob("*.md"), reverse=True):
            if (
                file.name.startswith("meta_recap_")
                or file.name.startswith(".")
                or file.name == proj.context_file.name
            ):
                continue  # Пропускаем сводные мета-отчеты, скрытые файлы и контекст проекта

            meta = {
                "video_url": "",
                "video_title": "",
                "channel_name": "",
                "channel_url": "",
                "views": "",
                "skill": "",
                "model": "",
                "analyzed_at": "",
            }

            try:
                with open(file, "r", encoding="utf-8") as f:
                    header_chunk = "".join(f.readline() for _ in range(25))
                meta = cls.parse_report_metadata(header_chunk)
            except Exception:
                pass

            stat = file.stat()
            reports.append({
                "filename": file.name,
                "path": str(file),
                "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size_kb": round(stat.st_size / 1024, 1),
                "video_url": meta["video_url"],
                "video_title": meta["video_title"] or file.name,
                "channel_name": meta["channel_name"] or "Неизвестный канал",
                "channel_url": meta["channel_url"],
                "views": meta["views"],
                "skill": meta["skill"],
                "model": meta["model"],
                "analyzed_at": meta["analyzed_at"],
            })

        return reports

    @classmethod
    def list_meta_recaps(cls, project_name: str) -> List[Dict[str, Any]]:
        """
        Возвращает список сохранённых сводных мета-отчётов (meta_recap_*.md).
        """
        proj = cls.get_project(project_name)
        if not proj:
            return []

        recaps = []
        for file in sorted(proj.path.glob("meta_recap_*.md"), reverse=True):
            recaps.append({
                "filename": file.name,
                "path": str(file),
                "created_at": datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size_kb": round(file.stat().st_size / 1024, 1),
            })

        return recaps

    @classmethod
    def save_report(cls, project_name: str, filename: str, content: str) -> Path:
        """Сохраняет отчет по отдельному видео в папку reports/<project_name>/."""
        proj = cls.get_project(project_name)
        if not proj:
            proj = cls.create_project(project_name)

        path = proj.path / filename
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path

    @classmethod
    def save_meta_recap(cls, project_name: str, content: str) -> Path:
        """Сохраняет сводный мета-рекап в папку reports/<project_name>/."""
        proj = cls.get_project(project_name)
        if not proj:
            proj = cls.create_project(project_name)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"meta_recap_{ts}.md"
        path = proj.path / filename

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path
