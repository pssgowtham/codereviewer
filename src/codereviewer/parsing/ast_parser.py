"""Tree-sitter AST parsing for Python, JavaScript, Go, Java.

Extracts structural facts (functions, classes, imports, call sites) that we feed
to the review agent alongside the raw diff. Grounding reviews in AST structure
avoids hallucinated line numbers and missed edits.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from tree_sitter_languages import get_parser

LANGUAGES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".go": "go",
    ".java": "java",
}

# Tree-sitter node kinds we care about per language.
_DEF_NODES = {
    "python": {"function_definition", "class_definition"},
    "javascript": {"function_declaration", "class_declaration", "method_definition"},
    "typescript": {"function_declaration", "class_declaration", "method_definition"},
    "tsx": {"function_declaration", "class_declaration", "method_definition"},
    "go": {"function_declaration", "method_declaration", "type_declaration"},
    "java": {"method_declaration", "class_declaration", "interface_declaration"},
}


@dataclass
class Symbol:
    kind: str
    name: str
    start_line: int
    end_line: int


@dataclass
class ParseResult:
    path: str
    language: str
    symbols: list[Symbol] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)


class ASTParser:
    def __init__(self) -> None:
        self._parsers: dict[str, object] = {}

    def _parser_for(self, language: str):
        if language not in self._parsers:
            self._parsers[language] = get_parser(language)
        return self._parsers[language]

    @staticmethod
    def detect_language(path: str) -> str | None:
        return LANGUAGES.get(Path(path).suffix)

    def parse(self, path: str, source: bytes) -> ParseResult | None:
        lang = self.detect_language(path)
        if lang is None:
            return None
        tree = self._parser_for(lang).parse(source)
        result = ParseResult(path=path, language=lang)
        def_kinds = _DEF_NODES.get(lang, set())

        def walk(node) -> None:
            if node.type in def_kinds:
                name = _name_of(node, source)
                if name:
                    result.symbols.append(
                        Symbol(
                            kind=node.type,
                            name=name,
                            start_line=node.start_point[0] + 1,
                            end_line=node.end_point[0] + 1,
                        )
                    )
            if node.type in ("import_statement", "import_from_statement", "import_declaration"):
                result.imports.append(source[node.start_byte : node.end_byte].decode("utf-8", "ignore"))
            for child in node.children:
                walk(child)

        walk(tree.root_node)
        return result


def _name_of(node, source: bytes) -> str | None:
    for child in node.children:
        if child.type in ("identifier", "type_identifier", "property_identifier"):
            return source[child.start_byte : child.end_byte].decode("utf-8", "ignore")
    return None
