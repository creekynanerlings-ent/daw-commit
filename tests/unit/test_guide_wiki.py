# scripts/guide_wiki.py: the wiki's user guide pages, made from docs/user-guide.md.
import importlib.util
import pathlib
import subprocess
import sys

_path = pathlib.Path(__file__).parents[2] / "scripts" / "guide_wiki.py"
_spec = importlib.util.spec_from_file_location("guide_wiki", _path)
assert _spec and _spec.loader
gw = importlib.util.module_from_spec(_spec)
sys.modules["guide_wiki"] = gw  # (dataclasses look their module up by name)
_spec.loader.exec_module(gw)

GUIDE = """# The Guide

What it is.

## Contents

1. [Save it](#save-it)

---

# Part 1: Start here

Read this first.

## Save it

Press Save. See [the words](#words) and [a step](#the-second-step).

### The second step

![A picture](images/pic.png)

```
# not a heading
```

# Part 2: Look up

## Words

[Privacy](privacy.md) and [the site](https://example.com).
"""


def _guide(tmp_path: pathlib.Path, text: str = GUIDE) -> pathlib.Path:
    docs = tmp_path / "docs"
    (docs / "images").mkdir(parents=True)
    (docs / "images" / "pic.png").write_bytes(b"png")
    (docs / "user-guide.md").write_text(text)
    return docs / "user-guide.md"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(_path), *args], capture_output=True, text=True)


def test_the_real_guide_checks_out() -> None:
    r = _run("--check")
    assert r.returncode == 0, r.stderr
    assert "every link and picture found" in r.stdout


def test_parts_sections_and_links(tmp_path: pathlib.Path) -> None:
    g = gw.parse(_guide(tmp_path).read_text())
    assert [p.title for p in g.parts] == ["Part 1: Start here", "Part 2: Look up"]
    assert [s.title for s in g.parts[0].sections] == ["Save it"]
    assert "Contents" not in g.intro and "What it is." in g.intro
    assert "# not a heading" in g.parts[0].sections[0].body  # (inside code, not a part)
    problems: list[str] = []
    made = gw.pages(g, problems)
    assert problems == []
    assert set(made) == {"User-Guide", "Part-1-Start-here", "Part-2-Look-up", "Save-it", "Words"}
    page = made["Save-it"]
    assert "[the words](Words)" in page and "[a step](Save-it#the-second-step)" in page
    assert f"]({gw.RAW}images/pic.png)" in page
    assert "[Words](Words) →" in page  # (the next page)
    words = made["Words"]
    assert f"[Privacy]({gw.BLOB}privacy.md)" in words and "(https://example.com)" in words


def test_a_broken_link_or_picture_stops_it(tmp_path: pathlib.Path) -> None:
    bad = GUIDE.replace("(#words)", "(#nowhere)").replace("images/pic.png", "images/gone.png")
    r = _run("--check", "--guide", str(_guide(tmp_path, bad)))
    assert r.returncode == 1
    assert "#nowhere" in r.stderr and "images/gone.png" in r.stderr


def test_writes_the_wiki_and_removes_what_left_the_guide(tmp_path: pathlib.Path) -> None:
    guide = _guide(tmp_path)
    wiki = tmp_path / "wiki"
    (wiki / ".git").mkdir(parents=True)
    (wiki / "_Sidebar.md").write_text(
        "**[Home](Home)**\n\n**For musicians**\n- [User Guide](User-Guide)\n  - [Old page](Old-page)\n- [FAQ](FAQ)\n\n"
        "**For developers**\n- [Testing](Testing)\n")
    (wiki / "Old-page.md").write_text("old")
    (wiki / "Testing.md").write_text("mine")
    r = _run(str(wiki), "--guide", str(guide))
    assert r.returncode == 0, r.stderr
    assert "removed Old-page" in r.stdout
    assert not (wiki / "Old-page.md").exists() and (wiki / "Testing.md").read_text() == "mine"
    side = (wiki / "_Sidebar.md").read_text()
    assert "[Save it](Save-it)" in side and "Old-page" not in side and "[Testing](Testing)" in side
    # A second run changes nothing; taking a section out of the guide takes its page away.
    assert _run(str(wiki), "--guide", str(guide)).stdout == ""
    guide.write_text(GUIDE.replace("See [the words](#words) and", "See").split("## Words")[0])
    r = _run(str(wiki), "--guide", str(guide))
    assert "removed Words" in r.stdout and not (wiki / "Words.md").exists()
