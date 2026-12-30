"""Make the GitHub wiki's user guide pages from docs/user-guide.md.

    uv run python scripts/guide_wiki.py WIKI_DIR      # write the pages into a clone of the wiki
    uv run python scripts/guide_wiki.py --check       # only check the guide's links and images

The guide is one Markdown file in four parts: each "# Part N: ..." heading
is a part, and each "## ..." heading in a part is a section. The wiki gets a
User-Guide page (the contents), a page for each part, and a page for each
section, with links between them rewritten to wiki pages, pictures pointing
at the repo's docs/images on main, and other docs (privacy.md and so on)
pointing at the repo. The "For musicians" list in _Sidebar.md is made again;
the rest of the wiki (Home, FAQ, the developer pages) is left as it is.

The pages it made are listed in .guide-pages in the wiki, so a section taken
out of the guide is taken out of the wiki the next time. Nothing is pushed:
look at `git status` in the wiki, then commit and push it yourself.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = "https://github.com/creekynanerlings-ent/daw-commit"
RAW = "https://raw.githubusercontent.com/creekynanerlings-ent/daw-commit/main/docs/"
BLOB = f"{REPO}/blob/main/docs/"
LIST = ".guide-pages"
NOTE = "*This page is part of the [User Guide](User-Guide). It's made from `docs/user-guide.md` in the repo: change it there.*"


def slug(title: str) -> str:
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")


def page_name(title: str) -> str:
    """A wiki page name for a heading, as GitHub's wiki makes them."""
    name = re.sub(r"[^\w\- ]", "", title.strip()).replace(" ", "-")
    return name[:1].upper() + name[1:]


@dataclass
class Section:
    title: str
    lines: list[str] = field(default_factory=list)

    @property
    def page(self) -> str:
        return page_name(self.title)

    @property
    def body(self) -> str:
        return _tidy(self.lines)


@dataclass
class Part:
    title: str
    lines: list[str] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)

    @property
    def page(self) -> str:
        return page_name(self.title)

    @property
    def intro(self) -> str:
        return _tidy(self.lines)


@dataclass
class Guide:
    title: str
    lines: list[str]
    parts: list[Part]

    @property
    def intro(self) -> str:
        return _tidy(self.lines)


def parse(text: str) -> Guide:
    """The guide, split into its parts and sections (its Contents list is left out)."""
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise SystemExit("the guide must start with a '# ' title")
    g = Guide(lines[0][2:].strip(), [], [])
    cur, in_code, skipping = g.lines, False, False
    for line in lines[1:]:
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code and line.startswith("# "):
            g.parts.append(Part(line[2:].strip()))
            cur, skipping = g.parts[-1].lines, False
            continue
        elif not in_code and line.startswith("## "):
            head = line[3:].strip()
            if not g.parts:  # before Part 1: only the Contents list, which the wiki makes itself
                skipping = head == "Contents"
            else:
                g.parts[-1].sections.append(Section(head))
                cur = g.parts[-1].sections[-1].lines
                continue
        if not skipping:
            cur.append(line)
    if not g.parts:
        raise SystemExit("the guide has no '# Part' headings")
    return g


def _tidy(lines: list[str]) -> str:
    """Lines as one block, without the --- rules and blank lines at the ends."""
    while lines and lines[-1].strip() in ("", "---"):
        lines = lines[:-1]
    while lines and lines[0].strip() in ("", "---"):
        lines = lines[1:]
    return "\n".join(lines)


def anchors(g: Guide) -> dict[str, str]:
    """Each heading's anchor in the guide, and the wiki link it becomes."""
    out = {slug(p.title): p.page for p in g.parts}
    for p in g.parts:
        for s in p.sections:
            out[slug(s.title)] = s.page
            for h in re.findall(r"^#{3,6} (.+)$", s.body, re.M):
                out.setdefault(slug(h), f"{s.page}#{slug(h)}")
    return out


def rewrite(text: str, links: dict[str, str], problems: list[str], where: str) -> str:
    """Links and pictures in a page, made to work in the wiki."""
    def one(m: re.Match[str]) -> str:
        bang, label, target = m.group(1), m.group(2), m.group(3)
        if target.startswith("#"):
            to = links.get(target[1:])
            if to is None:
                problems.append(f"{where}: no heading for the link {target}")
                return m.group(0)
            return f"{bang}[{label}]({to})"
        if re.match(r"^[a-z]+:", target):
            return m.group(0)
        if target.startswith("images/"):
            return f"{bang}[{label}]({RAW}{target})"
        return f"{bang}[{label}]({BLOB}{target})"
    return re.sub(r"(!?)\[([^\]]*)\]\(([^)\s]+)\)", one, text)


def check_images(text: str, docs: Path, problems: list[str]) -> None:
    for img in re.findall(r"!\[[^\]]*\]\((images/[^)]+)\)", text):
        if not (docs / img).exists():
            problems.append(f"the picture {img} isn't in docs/")
    if re.search(r"!\[\]\(", text):
        problems.append("a picture has no alt text")


def pages(g: Guide, problems: list[str]) -> dict[str, str]:
    """Every wiki page the guide makes: name -> Markdown."""
    links = anchors(g)
    out: dict[str, str] = {}
    order = [(p, s) for p in g.parts for s in p.sections]

    contents = [rewrite(g.intro, links, problems, "the guide's start"), ""]
    for p in g.parts:
        contents.append(f"## [{p.title}]({p.page})")
        contents += [f"- [{s.title}]({s.page})" for s in p.sections]
        contents.append("")
    out["User-Guide"] = "\n".join(contents).rstrip() + "\n"

    for p in g.parts:
        body = [rewrite(p.intro, links, problems, p.title), ""] if p.intro else []
        body += [f"- [{s.title}]({s.page})" for s in p.sections]
        body += ["", "---", NOTE]
        out[p.page] = "\n".join(body).lstrip() + "\n"

    for i, (p, s) in enumerate(order):
        nav = [f"[{p.title}]({p.page})"]
        if i > 0:
            nav.insert(0, f"← [{order[i - 1][1].title}]({order[i - 1][1].page})")
        if i + 1 < len(order):
            nav.append(f"[{order[i + 1][1].title}]({order[i + 1][1].page}) →")
        text = rewrite(s.body, links, problems, s.title)
        out[s.page] = f"{text}\n\n---\n{' · '.join(nav)}\n\n{NOTE}\n"
    return out


def sidebar(old: str, g: Guide) -> str:
    """_Sidebar.md with its "For musicians" list made again from the guide."""
    block = ["**For musicians**", "- [User Guide](User-Guide)"]
    for p in g.parts:
        block.append(f"  - [{p.title}]({p.page})")
        block += [f"    - [{s.title}]({s.page})" for s in p.sections]
    block.append("- [FAQ](FAQ)")
    new = "\n".join(block) + "\n"
    m = re.search(r"\*\*For musicians\*\*\n.*?(?=\n\*\*For developers\*\*|\Z)", old, re.S)
    if not m:
        return (old.rstrip() + "\n\n" if old.strip() else "**[Home](Home)**\n\n") + new
    return old[: m.start()] + new + old[m.end():]


def earlier_pages(wiki: Path) -> set[str]:
    """The pages made last time: from .guide-pages, or (the first time) the guide's pages in the sidebar."""
    lst = wiki / LIST
    if lst.exists():
        return {n for n in lst.read_text().split() if n}
    side = wiki / "_Sidebar.md"
    if not side.exists():
        return set()
    m = re.search(r"\*\*For musicians\*\*\n(.*?)(?=\n\*\*For developers\*\*|\Z)", side.read_text(), re.S)
    names = set(re.findall(r"\]\(([^)#]+)\)", m.group(1))) if m else set()
    return names - {"FAQ", "Home"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("wiki", nargs="?", help="a clone of the wiki (<repo>.wiki.git)")
    ap.add_argument("--guide", default=str(Path(__file__).resolve().parent.parent / "docs" / "user-guide.md"))
    ap.add_argument("--check", action="store_true", help="only check the guide; write nothing")
    a = ap.parse_args()
    guide = Path(a.guide)
    text = guide.read_text(encoding="utf-8")
    g = parse(text)
    problems: list[str] = []
    check_images(text, guide.parent, problems)
    made = pages(g, problems)
    names = [p.page for p in g.parts] + [s.page for p in g.parts for s in p.sections]
    for n in set(names):
        if names.count(n) > 1:
            problems.append(f"two headings make the same wiki page {n}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if a.check or not a.wiki:
        if not a.check:
            ap.error("give the wiki folder, or --check")
        print(f"ok: {len(g.parts)} parts, {len(names)} pages, every link and picture found")
        return 0

    wiki = Path(a.wiki)
    if not (wiki / ".git").exists():
        print(f"{wiki} isn't a clone of the wiki", file=sys.stderr)
        return 1
    gone = earlier_pages(wiki) - set(made)
    for n in sorted(gone):
        f = wiki / f"{n}.md"
        if f.exists():
            f.unlink()
            print(f"removed {n}")
    for n, body in made.items():
        f = wiki / f"{n}.md"
        before = f.read_text(encoding="utf-8") if f.exists() else None
        if before != body:
            f.write_text(body, encoding="utf-8")
            print(("changed " if before is not None else "added ") + n)
    side = wiki / "_Sidebar.md"
    old = side.read_text(encoding="utf-8") if side.exists() else ""
    new = sidebar(old, g)
    if new != old:
        side.write_text(new, encoding="utf-8")
        print("changed _Sidebar")
    (wiki / LIST).write_text("\n".join(sorted(made)) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
