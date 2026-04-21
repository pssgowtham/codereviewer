import pytest

pytest.importorskip("tree_sitter_languages")

from codereviewer.parsing.ast_parser import ASTParser


def test_python_symbols():
    src = b"import os\n\ndef foo(x):\n    return x\n\nclass Bar:\n    def baz(self):\n        pass\n"
    r = ASTParser().parse("a.py", src)
    assert r is not None
    names = {s.name for s in r.symbols}
    assert {"foo", "Bar"} <= names
    assert any("os" in i for i in r.imports)


def test_unknown_language_returns_none():
    assert ASTParser().parse("a.txt", b"hello") is None
