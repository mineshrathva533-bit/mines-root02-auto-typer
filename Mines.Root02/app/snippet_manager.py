"""
Snippet Manager for mines.root02.
Handles snippet storage, categorization, search, duplication, hotkey binding, and JSON import/export.
"""

from dataclasses import dataclass, asdict, field
from datetime import datetime
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import uuid

from app.settings_manager import get_default_data_dir

logger = logging.getLogger("mines.root02.Snippets")


@dataclass
class Snippet:
    id: str
    name: str
    content: str
    category: str = "General"
    hotkey: str = ""
    typing_mode: str = "human"  # "human", "fast", "paste", "macro"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Snippet":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data.get("name", "Untitled Snippet"),
            content=data.get("content", ""),
            category=data.get("category", "General"),
            hotkey=data.get("hotkey", ""),
            typing_mode=data.get("typing_mode", "human"),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
        )


DEFAULT_SEED_SNIPPETS = [
    Snippet(
        id="snip-welcome",
        name="Professional Email Sign-off",
        content="Best regards,\nAlex Johnson\nSenior Technical Consultant\nPhone: (555) 019-2834",
        category="Email",
        hotkey="Ctrl+Alt+S",
        typing_mode="human",
    ),
    Snippet(
        id="snip-code-header",
        name="Python Module Docstring Header",
        content="\"\"\"\nModule Name: core_engine.py\nAuthor: Engineering Team\nDescription: High-performance text processing pipeline.\n\"\"\"\n",
        category="Code",
        hotkey="",
        typing_mode="fast",
    ),
    Snippet(
        id="snip-macro-demo",
        name="Tabbed Form Fill Macro",
        content="John Doe{TAB}john.doe@example.com{TAB}555-0144{DELAY 300}{TAB}{SPACE}{DELAY 200}{TAB}{ENTER}",
        category="Automation",
        hotkey="Ctrl+Alt+F",
        typing_mode="macro",
    ),
    Snippet(
        id="snip-markdown-table",
        name="Markdown Summary Table",
        content="| Metric | Target | Actual | Status |\n| :--- | :--- | :--- | :--- |\n| Latency | < 50ms | 22ms | PASS |\n| Memory | < 100MB | 48MB | PASS |\n| Uptime | 99.9% | 100% | PASS |",
        category="Documentation",
        hotkey="",
        typing_mode="paste",
    ),
]


class SnippetManager:
    """
    Manages snippet collection, persistence, searching, and JSON import/export.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or get_default_data_dir()
        self.file_path = self.data_dir / "snippets.json"
        self._snippets: List[Snippet] = []
        self.load()

    def load(self) -> List[Snippet]:
        if not self.file_path.exists():
            self._snippets = list(DEFAULT_SEED_SNIPPETS)
            self.save()
            return self._snippets

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self._snippets = [Snippet.from_dict(item) for item in data]
            else:
                self._snippets = list(DEFAULT_SEED_SNIPPETS)
                self.save()
        except Exception as err:
            logger.error("Failed to load snippets from %s, using defaults: %s", self.file_path, err)
            self._snippets = list(DEFAULT_SEED_SNIPPETS)

        return self._snippets

    def save(self) -> bool:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump([s.to_dict() for s in self._snippets], f, indent=2)
            return True
        except Exception as err:
            logger.error("Failed to save snippets to %s: %s", self.file_path, err)
            return False

    def get_all(self) -> List[Snippet]:
        return list(self._snippets)

    @property
    def snippets(self) -> List[Snippet]:
        return list(self._snippets)

    def get_by_id(self, snippet_id: str) -> Optional[Snippet]:
        for s in self._snippets:
            if s.id == snippet_id:
                return s
        return None

    def add(self, name: str, content: str, category: str = "General", hotkey: str = "", typing_mode: str = "human") -> Snippet:
        new_snippet = Snippet(
            id=f"snip-{uuid.uuid4().hex[:8]}",
            name=name.strip() or "Untitled Snippet",
            content=content,
            category=category.strip() or "General",
            hotkey=hotkey.strip(),
            typing_mode=typing_mode,
        )
        self._snippets.insert(0, new_snippet)
        self.save()
        return new_snippet

    def update(self, snippet_id: str, **kwargs) -> Optional[Snippet]:
        for s in self._snippets:
            if s.id == snippet_id:
                for k, v in kwargs.items():
                    if hasattr(s, k) and k not in ("id", "created_at"):
                        setattr(s, k, v)
                s.updated_at = datetime.now().isoformat()
                self.save()
                return s
        return None

    def delete(self, snippet_id: str) -> bool:
        before_len = len(self._snippets)
        self._snippets = [s for s in self._snippets if s.id != snippet_id]
        if len(self._snippets) < before_len:
            self.save()
            return True
        return False

    def duplicate(self, snippet_id: str) -> Optional[Snippet]:
        target = self.get_by_id(snippet_id)
        if not target:
            return None
        dup = Snippet(
            id=f"snip-{uuid.uuid4().hex[:8]}",
            name=f"{target.name} (Copy)",
            content=target.content,
            category=target.category,
            hotkey="",  # Clear hotkey to avoid collisions
            typing_mode=target.typing_mode,
        )
        self._snippets.insert(0, dup)
        self.save()
        return dup

    def search(self, query: str = "", category: str = "All") -> List[Snippet]:
        results = self._snippets
        if category and category != "All":
            results = [s for s in results if s.category.lower() == category.lower()]
        if query:
            q = query.lower()
            results = [s for s in results if q in s.name.lower() or q in s.content.lower() or q in s.category.lower()]
        return results

    def get_categories(self) -> List[str]:
        cats = sorted(list(set(s.category for s in self._snippets if s.category)))
        return ["All"] + cats

    def export_json(self, target_path: Path) -> bool:
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                json.dump([s.to_dict() for s in self._snippets], f, indent=2)
            return True
        except Exception as err:
            logger.error("Failed to export snippets to %s: %s", target_path, err)
            return False

    def import_json(self, source_path: Path, merge: bool = True) -> int:
        """
        Imports snippets from a JSON file.
        Returns the count of successfully imported snippets.
        """
        with open(source_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if not isinstance(data, list):
            raise ValueError("Import file does not contain a JSON array of snippets.")

        imported: List[Snippet] = []
        for item in data:
            if isinstance(item, dict) and "name" in item and "content" in item:
                # Ensure unique id
                item["id"] = f"snip-{uuid.uuid4().hex[:8]}"
                imported.append(Snippet.from_dict(item))

        if not merge:
            self._snippets = imported
        else:
            self._snippets.extend(imported)

        self.save()
        return len(imported)
