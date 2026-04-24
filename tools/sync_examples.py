#!/usr/bin/env python3

import argparse
import re
import subprocess
import tempfile
from pathlib import Path


LOGME_REPO_URL = "https://github.com/efmsoft/logme.git"
LOGME_REPO_WEB_URL = "https://github.com/efmsoft/logme"
WIKI_PREFIX = "Examples-"
SOURCE_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
LANGUAGES = {
  ".c": "c",
  ".cc": "cpp",
  ".cpp": "cpp",
  ".cxx": "cpp",
  ".h": "cpp",
  ".hh": "cpp",
  ".hpp": "cpp",
  ".hxx": "cpp",
}


def extract_title(readme_path: Path) -> str:
  text = readme_path.read_text(encoding="utf-8")
  matches = re.findall(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE)

  if not matches:
    raise RuntimeError(f"No level-2 heading found in {readme_path}")

  return matches[0].strip()


def collect_source_files(example_dir: Path) -> list[Path]:
  files = [
    path
    for path in example_dir.iterdir()
    if path.is_file() and path.suffix.lower() in SOURCE_EXTENSIONS
  ]

  return sorted(files, key=lambda path: path.name.lower())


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
        "source_files": collect_source_files(example_dir),
      }
    )

  items.sort(key=lambda item: item["dir_name"].lower())
  return items


def make_repo_url(*parts: str) -> str:
  path = "/".join(str(part).strip("/") for part in parts if str(part).strip("/"))
  return f"{LOGME_REPO_WEB_URL}/{path}"


def make_source_section(item: dict) -> str:
  lines = [
    "",
    "## Source code",
    "",
    f"Repository: [examples/{item['dir_name']}]({make_repo_url('tree/master/examples', item['dir_name'])})",
  ]

  source_files = item["source_files"]

  if not source_files:
    lines.extend(["", "No source files were found for this example."])
    return "\n".join(lines) + "\n"

  if len(source_files) > 1:
    lines.append("")
    lines.append("Files:")

    for source_file in source_files:
      rel_name = source_file.name
      file_url = make_repo_url("blob/master/examples", item["dir_name"], rel_name)
      lines.append(f"- [{rel_name}]({file_url})")

  for source_file in source_files:
    rel_name = source_file.name
    file_url = make_repo_url("blob/master/examples", item["dir_name"], rel_name)
    language = LANGUAGES.get(source_file.suffix.lower(), "")
    source_text = source_file.read_text(encoding="utf-8").rstrip()

    lines.extend(
      [
        "",
        f"### {rel_name}",
        "",
        f"[Open in repository]({file_url})",
        "",
        f"```{language}",
        source_text,
        "```",
      ]
    )

  return "\n".join(lines) + "\n"


def make_navigation(items: list[dict], index: int) -> str:
  links = []

  if index > 0:
    prev_item = items[index - 1]
    links.append(f"Previous: [{prev_item['title']}]({WIKI_PREFIX}{prev_item['dir_name']})")

  if index + 1 < len(items):
    next_item = items[index + 1]
    links.append(f"Next: [{next_item['title']}]({WIKI_PREFIX}{next_item['dir_name']})")

  if not links:
    return ""

  return "\n---\n\n" + " | ".join(links) + "\n"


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


def validate_environment(logme_repo: Path, wiki_repo: Path) -> None:
  if not logme_repo.is_dir():
    raise RuntimeError(f"Logme repository not found: {logme_repo}")

  examples_dir = logme_repo / "examples"

  if not examples_dir.is_dir():
    raise RuntimeError(
      f"Examples directory not found: {examples_dir}. "
      "Pass --logme-repo pointing to the logme repository root."
    )

  if not any((path / "README.md").is_file() for path in examples_dir.iterdir() if path.is_dir()):
    raise RuntimeError(f"No example README.md files found in: {examples_dir}")

  if not wiki_repo.is_dir():
    raise RuntimeError(f"Wiki repository not found: {wiki_repo}")

  sidebar_path = wiki_repo / "_Sidebar.md"

  if not sidebar_path.is_file():
    raise RuntimeError(f"Wiki sidebar not found: {sidebar_path}")


def sync_examples(logme_repo: Path, wiki_repo: Path) -> None:
  validate_environment(logme_repo, wiki_repo)
  items = collect_examples(logme_repo)

  for index, item in enumerate(items):
    content = item["readme_path"].read_text(encoding="utf-8").rstrip() + "\n"
    content += make_source_section(item)
    content += make_navigation(items, index)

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
