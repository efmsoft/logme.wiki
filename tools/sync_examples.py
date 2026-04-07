#!/usr/bin/env python3

import argparse
import re
import subprocess
import tempfile
from pathlib import Path


LOGME_REPO_URL = "https://github.com/efmsoft/logme.git"
WIKI_PREFIX = "Examples-"


def extract_title(readme_path: Path) -> str:
  text = readme_path.read_text(encoding="utf-8")
  matches = re.findall(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE)

  if not matches:
    raise RuntimeError(f"No level-2 heading found in {readme_path}")

  return matches[0].strip()


def collect_examples(logme_repo: Path) -> list[dict]:
  examples_dir = logme_repo / "examples"

  if not examples_dir.is_dir():
    raise RuntimeError(f"Examples directory not found: {examples_dir}")

  items = []

  for example_dir in examples_dir.iterdir():
    if not example_dir.is_dir():
      continue

    readme_path = example_dir / "README.md"

    if not readme_path.is_file():
      continue

    items.append(
      {
        "dir_name": example_dir.name,
        "title": extract_title(readme_path),
        "readme_path": readme_path,
      }
    )

  items.sort(key=lambda item: item["dir_name"].lower())
  return items


def update_sidebar(sidebar_path: Path, items: list[dict]) -> None:
  text = sidebar_path.read_text(encoding="utf-8")

  new_lines = ["## Examples", "- [Overview](Examples)"]

  for item in items:
    page_name = f"{WIKI_PREFIX}{item['dir_name']}"
    new_lines.append(f"- [{item['title']}]({page_name})")

  new_section = "\n".join(new_lines)
  marker = "## Examples\n"

  if marker in text:
    start = text.index(marker)
    next_pos = text.find("\n## ", start + len(marker))

    if next_pos == -1:
      text = text[:start].rstrip() + "\n\n" + new_section + "\n"
    else:
      text = text[:start].rstrip() + "\n\n" + new_section + text[next_pos:]
  else:
    text = text.rstrip() + "\n\n" + new_section + "\n"

  sidebar_path.write_text(text, encoding="utf-8")


def sync_examples(logme_repo: Path, wiki_repo: Path) -> None:
  items = collect_examples(logme_repo)

  for item in items:
    content = item["readme_path"].read_text(encoding="utf-8")
    wiki_path = wiki_repo / f"{WIKI_PREFIX}{item['dir_name']}.md"
    wiki_path.write_text(content, encoding="utf-8")

  update_sidebar(wiki_repo / "_Sidebar.md", items)


def clone_logme_repo() -> tuple[tempfile.TemporaryDirectory, Path]:
  temp_dir = tempfile.TemporaryDirectory(prefix="logme_examples_")
  repo_dir = Path(temp_dir.name) / "logme"

  subprocess.run(
    ["git", "clone", "--depth", "1", LOGME_REPO_URL, str(repo_dir)],
    check=True
  )

  return temp_dir, repo_dir


def main() -> int:
  parser = argparse.ArgumentParser(
    description="Sync logme examples into the current wiki repository."
  )
  parser.add_argument(
    "--logme-repo",
    help="Path to a local logme repository. If omitted, the repo is cloned automatically."
  )
  args = parser.parse_args()

  wiki_repo = Path(__file__).resolve().parents[1]

  if not wiki_repo.is_dir():
    raise RuntimeError(f"Wiki repository not found: {wiki_repo}")

  temp_dir = None

  try:
    if args.logme_repo:
      logme_repo = Path(args.logme_repo).resolve()
    else:
      temp_dir, logme_repo = clone_logme_repo()

    sync_examples(logme_repo, wiki_repo)
  finally:
    if temp_dir is not None:
      temp_dir.cleanup()

  return 0


if __name__ == "__main__":
  raise SystemExit(main())
