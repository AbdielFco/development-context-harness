import pytest

from harness import frontmatter, globs
from harness.config import ConfigError, load_config


def test_loads_real_config(repo):
    assert repo.budget.always_on_max_ratio == 0.15
    assert repo.truncation.head_lines + repo.truncation.tail_lines < repo.truncation.max_lines


def test_unknown_key_fails(repo):
    (repo.root / "harness.toml").write_text("[budget]\nventana = 1\n")
    with pytest.raises(ConfigError, match="desconocidas"):
        load_config(repo.root)


def test_bad_ratio_fails(repo):
    (repo.root / "harness.toml").write_text("[budget]\neffective_ratio = 3\n")
    with pytest.raises(ConfigError):
        load_config(repo.root)


def test_wrong_type_fails(repo):
    (repo.root / "harness.toml").write_text('[budget]\nwindow_tokens = "mucho"\n')
    with pytest.raises(ConfigError):
        load_config(repo.root)


@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        ("backend/**/*.py", "backend/src/harness/config.py", True),
        ("backend/**/*.py", "frontend/a.py", False),
        ("**/*.md", "README.md", True),
        ("**/*{auth,secret}*", "src/my_auth.py", True),
        (".harness/hooks/**", ".harness/hooks/pre_tool.py", True),
        ("*.py", "a/b.py", False),
    ],
)
def test_globs(pattern, path, expected):
    assert globs.match(pattern, path) is expected


def test_frontmatter_inline_list_with_braces():
    meta, body = frontmatter.split('---\nscope: ["**/*{a,b}*", "x/**"]\nname: n\n---\ncuerpo')
    assert meta["scope"] == ["**/*{a,b}*", "x/**"]
    assert meta["name"] == "n" and body == "cuerpo"


def test_frontmatter_absent():
    assert frontmatter.split("solo texto") == ({}, "solo texto")
