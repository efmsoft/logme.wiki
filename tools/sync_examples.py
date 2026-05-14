#!/usr/bin/env python3

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LOGME_REPO_URL = "https://github.com/efmsoft/logme.git"
LOGME_REPO_WEB_URL = "https://github.com/efmsoft/logme"
LOGME_REPO_BRANCH = "master"
WIKI_PREFIX = "Examples-"
SOURCE_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
IMPLEMENTATION_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx"}
DEFAULT_RUN_TIMEOUT = 5
DEFAULT_VCPKG_ROOT = r"C:\dev\vcpkg"
MAX_OUTPUT_CHARS = 12000
MAX_OUTPUT_LINES = 30
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def PrintStatus(message: str) -> None:
  print(message, flush=True)


def MakeRepoUrl(*parts: str) -> str:
  path = "/".join(part.strip("/") for part in parts if part)
  return f"{LOGME_REPO_WEB_URL}/blob/{LOGME_REPO_BRANCH}/{path}"


def MakeRepoTreeUrl(*parts: str) -> str:
  path = "/".join(part.strip("/") for part in parts if part)
  return f"{LOGME_REPO_WEB_URL}/tree/{LOGME_REPO_BRANCH}/{path}"


def RunCommand(args: list[str], cwd: Path | None = None, timeout: int | None = None, input_text: str | None = None) -> subprocess.CompletedProcess:
  return subprocess.run(
    args,
    cwd=str(cwd) if cwd else None,
    input=input_text,
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    timeout=timeout,
    check=False
  )


def ExtractTitle(readme_path: Path) -> str:
  text = readme_path.read_text(encoding="utf-8")
  h1_matches = re.findall(r"^#\s+(.+?)\s*$", text, flags=re.MULTILINE)
  h2_matches = re.findall(r"^##\s+(.+?)\s*$", text, flags=re.MULTILINE)

  if not h2_matches:
    raise RuntimeError(f"No level-2 heading found in {readme_path}")

  title = h2_matches[0].strip()

  if h1_matches and re.match(r"^\d+\.\s+", title):
    return h1_matches[0].strip()

  return title


def CollectSourceFiles(example_dir: Path) -> list[Path]:
  files = [
    path for path in example_dir.iterdir()
    if path.is_file() and path.suffix.lower() in SOURCE_EXTENSIONS
  ]
  files.sort(
    key=lambda path: (
      path.suffix.lower() not in IMPLEMENTATION_EXTENSIONS,
      path.name.lower()
    )
  )
  return files


def ParseExampleExecutableNames(example_dir: Path) -> list[str]:
  cmake_path = example_dir / "CMakeLists.txt"

  if not cmake_path.is_file():
    return [example_dir.name]

  text = cmake_path.read_text(encoding="utf-8-sig")
  project_match = re.search(r"\bproject\s*\(\s*([A-Za-z0-9_+-]+)", text, flags=re.IGNORECASE)
  project_name = project_match.group(1) if project_match else example_dir.name
  matches = re.findall(r"\badd_executable\s*\(\s*([^\s\)]+)", text, flags=re.IGNORECASE)

  if not matches:
    return [project_name]

  names = []

  for executable_name in matches:
    if executable_name == "${PROJECT_NAME}":
      executable_name = project_name

    names.append(executable_name)

  return names


def CollectExamples(logme_repo: Path) -> list[dict]:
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
        "title": ExtractTitle(readme_path),
        "readme_path": readme_path,
        "source_files": CollectSourceFiles(example_dir),
        "executable_names": ParseExampleExecutableNames(example_dir),
        "output": None,
      }
    )

  items.sort(key=lambda item: item["dir_name"].lower())
  return items


def ValidateLogmeRepo(logme_repo: Path) -> None:
  if not logme_repo.is_dir():
    raise RuntimeError(f"logme repository not found: {logme_repo}")

  if not (logme_repo / "CMakeLists.txt").is_file():
    raise RuntimeError(f"CMakeLists.txt not found in logme repository: {logme_repo}")

  examples_dir = logme_repo / "examples"

  if not examples_dir.is_dir():
    raise RuntimeError(f"examples directory not found: {examples_dir}")

  if not list(examples_dir.glob("*/README.md")):
    raise RuntimeError(f"No example README.md files found under: {examples_dir}")


def ValidateWikiRepo(wiki_repo: Path) -> None:
  if not wiki_repo.is_dir():
    raise RuntimeError(f"Wiki repository not found: {wiki_repo}")

  sidebar_path = wiki_repo / "_Sidebar.md"

  if not sidebar_path.is_file():
    raise RuntimeError(f"Wiki sidebar not found: {sidebar_path}")


def CleanOutput(text: str) -> str:
  text = ANSI_ESCAPE_RE.sub("", text)
  text = text.replace("\r\n", "\n").replace("\r", "\n")
  return text.rstrip()


def TrimOutput(text: str) -> str:
  lines = text.splitlines()

  if len(lines) > MAX_OUTPUT_LINES:
    omitted_lines = len(lines) - MAX_OUTPUT_LINES
    text = "\n".join(lines[:MAX_OUTPUT_LINES]).rstrip() + f"\n... output truncated, {omitted_lines} lines omitted ..."

  if len(text) > MAX_OUTPUT_CHARS:
    omitted_chars = len(text) - MAX_OUTPUT_CHARS
    text = text[:MAX_OUTPUT_CHARS].rstrip() + f"\n... output truncated, {omitted_chars} characters omitted ..."

  return text


def FormatCommand(args: list[str]) -> str:
  return " ".join(args)


def PrintCapturedFailure(output: str) -> None:
  PrintStatus("----- captured command failure -----")
  print(output, flush=True)
  PrintStatus("----- end captured command failure -----")


def MakeFailureOutput(title: str, command: list[str], returncode: int, stdout: str, stderr: str) -> str:
  lines = [title, "", f"Command: {FormatCommand(command)}", f"Exit code: {returncode}"]
  output = CleanOutput(stdout + stderr)

  if output:
    lines.extend(["", output])

  return TrimOutput("\n".join(lines))


def MakeVcpkgToolchainPath(vcpkg_root: str) -> Path:
  return Path(vcpkg_root) / "scripts" / "buildsystems" / "vcpkg.cmake"


def ResolveVcpkgToolchain(vcpkg_root_arg: str | None) -> Path:
  checked = []

  if vcpkg_root_arg:
    toolchain = MakeVcpkgToolchainPath(vcpkg_root_arg)
    checked.append(f"--vcpkg-root: {toolchain}")

    if toolchain.is_file():
      return toolchain

  vcpkg_root = os.environ.get("VCPKG_ROOT")

  if vcpkg_root:
    toolchain = MakeVcpkgToolchainPath(vcpkg_root)
    checked.append(f"VCPKG_ROOT: {toolchain}")

    if toolchain.is_file():
      return toolchain

  toolchain = MakeVcpkgToolchainPath(DEFAULT_VCPKG_ROOT)
  checked.append(f"default: {toolchain}")

  if toolchain.is_file():
    return toolchain

  checked_text = "\n".join(f"  - {item}" for item in checked)
  raise RuntimeError(
    "vcpkg toolchain was not found.\n"
    "Checked:\n"
    f"{checked_text}\n"
    "Specify vcpkg explicitly with --vcpkg-root, for example:\n"
    r"  python tools\sync_examples.py --vcpkg-root C:\path\to\vcpkg"
  )


def FindExecutable(build_dir: Path, executable_name: str) -> Path | None:
  names = [executable_name, f"{executable_name}.exe"]
  search_roots = [build_dir / "Examples", build_dir]

  for root in search_roots:
    for name in names:
      path = root / name

      if path.is_file():
        return path

  for root in search_roots:
    if not root.is_dir():
      continue

    for path in root.rglob("*"):
      if path.is_file() and path.stem == executable_name:
        return path

  return None


def CaptureExampleOutputs(logme_repo: Path, items: list[dict], timeout: int, vcpkg_root: str | None) -> None:
  PrintStatus("Capturing console output: configure, build, run examples")
  cmake = shutil.which("cmake")

  if cmake is None:
    PrintStatus("CMake was not found; console output capture will be skipped.")
    for item in items:
      item["output"] = "Console output was not captured: cmake was not found."
    return

  with tempfile.TemporaryDirectory(prefix="logme_examples_build_") as temp_name:
    build_dir = Path(temp_name) / "build"
    configure_command = [
      cmake,
      "-S", str(logme_repo),
      "-B", str(build_dir),
      "-DLOGME_BUILD_EXAMPLES=ON",
      "-DLOGME_BUILD_TESTS=OFF",
      "-DLOGME_BUILD_TOOLS=OFF",
      "-DLOGME_BUILD_DYNAMIC=OFF",
      "-DLOGME_BUILD_STATIC=ON",
      "-DLOGME_ENABLE_INSTALL=OFF",
      "-DUSE_JSONCPP=ON",
    ]

    toolchain = ResolveVcpkgToolchain(vcpkg_root)
    configure_command.append(f"-DCMAKE_TOOLCHAIN_FILE={toolchain}")
    PrintStatus(f"Using vcpkg toolchain: {toolchain}")

    triplet = os.environ.get("VCPKG_DEFAULT_TRIPLET")

    if triplet:
      configure_command.append(f"-DVCPKG_TARGET_TRIPLET={triplet}")
      PrintStatus(f"Using vcpkg triplet: {triplet}")

    PrintStatus(f"Configuring examples with CMake: {build_dir}")
    configure_result = RunCommand(configure_command, timeout=120)

    if configure_result.returncode != 0:
      PrintStatus("CMake configure failed; writing failure text into Console output sections.")
      output = MakeFailureOutput(
        "Console output was not captured: CMake configure failed.",
        configure_command,
        configure_result.returncode,
        configure_result.stdout,
        configure_result.stderr
      )

      PrintCapturedFailure(output)

      page_output = "Console output was not captured: CMake configure failed. See script output for details."

      for item in items:
        item["output"] = page_output
      return

    build_command = [cmake, "--build", str(build_dir), "--config", "Release"]
    PrintStatus("Building examples")
    build_result = RunCommand(build_command, timeout=300)

    if build_result.returncode != 0:
      PrintStatus("Examples build failed; writing failure text into Console output sections.")
      output = MakeFailureOutput(
        "Console output was not captured: examples build failed.",
        build_command,
        build_result.returncode,
        build_result.stdout,
        build_result.stderr
      )

      PrintCapturedFailure(output)

      page_output = "Console output was not captured: examples build failed. See script output for details."

      for item in items:
        item["output"] = page_output
      return

    for item in items:
      outputs = []

      for executable_name in item["executable_names"]:
        PrintStatus(f"Running example: {item['dir_name']} ({executable_name})")
        exe_path = FindExecutable(build_dir, executable_name)

        if exe_path is None:
          PrintStatus(f"Executable not found for example: {item['dir_name']}")
          output = f"Console output was not captured: executable was not found for target {executable_name}."
          outputs.append((executable_name, output))
          continue

        command = [str(exe_path)]

        try:
          result = RunCommand(command, cwd=exe_path.parent, timeout=timeout, input_text="\n")
          output = CleanOutput(result.stdout + result.stderr)

          if not output:
            output = "No console output was captured."

          if result.returncode != 0:
            output = MakeFailureOutput(
              "Example exited with a non-zero code.",
              command,
              result.returncode,
              result.stdout,
              result.stderr
            )

          outputs.append((executable_name, TrimOutput(output)))
        except subprocess.TimeoutExpired as error:
          stdout = error.stdout or ""
          stderr = error.stderr or ""

          if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")

          if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")

          output = CleanOutput(stdout + stderr)

          if output:
            output += f"\n\nTimed out after {timeout} seconds."
          else:
            output = f"Timed out after {timeout} seconds."

          outputs.append((executable_name, TrimOutput(output)))

      if len(outputs) == 1:
        item["output"] = outputs[0][1]
      else:
        lines = []

        for executable_name, output in outputs:
          if lines:
            lines.append("")

          lines.append(f"$ {executable_name}")
          lines.append(output.rstrip())

        item["output"] = "\n".join(lines).rstrip()


def MakeSourceSection(item: dict) -> str:
  source_files = item["source_files"]
  example_path = f"examples/{item['dir_name']}"
  lines = [
    "",
    "### Sources",
    "",
    f"Repository folder: [{example_path}]({MakeRepoTreeUrl(example_path)})",
  ]

  if not source_files:
    lines.extend(["", "No C/C++ source files were found for this example."])
    return "\n".join(lines)

  if len(source_files) > 1:
    lines.append("")
    lines.append("Files:")

    for source_file in source_files:
      source_path = f"{example_path}/{source_file.name}"
      lines.append(f"- [{source_file.name}]({MakeRepoUrl(source_path)})")

  for source_file in source_files:
    source_path = f"{example_path}/{source_file.name}"
    lines.extend(
      [
        "",
        f"#### {source_file.name}",
        "",
        f"[Open in repository]({MakeRepoUrl(source_path)})",
        "",
        "```cpp",
        source_file.read_text(encoding="utf-8-sig").rstrip(),
        "```",
      ]
    )

  return "\n".join(lines)


def MakeOutputSection(item: dict) -> str:
  output = item.get("output")

  if output is None:
    return ""

  return "\n".join(
    [
      "",
      "",
      "## Console output",
      "",
      "```text",
      output.rstrip(),
      "```",
    ]
  )


def MakeNavigation(items: list[dict], index: int) -> str:
  links = []

  if index > 0:
    previous_item = items[index - 1]
    links.append(f"Previous: [{previous_item['title']}]({WIKI_PREFIX}{previous_item['dir_name']})")

  if index + 1 < len(items):
    next_item = items[index + 1]
    links.append(f"Next: [{next_item['title']}]({WIKI_PREFIX}{next_item['dir_name']})")

  if not links:
    return ""

  return "\n\n---\n\n" + " | ".join(links) + "\n"


def BuildExamplePage(item: dict, items: list[dict], index: int) -> str:
  content = item["readme_path"].read_text(encoding="utf-8").rstrip()
  content += MakeOutputSection(item)
  content = content.rstrip()
  content += "\n\n## Source code"
  content += MakeSourceSection(item)
  content += MakeNavigation(items, index)
  return content + "\n"


def UpdateSidebar(sidebar_path: Path, items: list[dict]) -> None:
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


def SyncExamples(logme_repo: Path, wiki_repo: Path, capture_output: bool, timeout: int, vcpkg_root: str | None) -> None:
  PrintStatus(f"Using logme repository: {logme_repo}")
  PrintStatus(f"Using wiki repository: {wiki_repo}")
  ValidateLogmeRepo(logme_repo)
  ValidateWikiRepo(wiki_repo)
  items = CollectExamples(logme_repo)

  if capture_output:
    CaptureExampleOutputs(logme_repo, items, timeout, vcpkg_root)

  for index, item in enumerate(items):
    PrintStatus(f"Writing wiki page: {WIKI_PREFIX}{item['dir_name']}.md")
    content = BuildExamplePage(item, items, index)
    wiki_path = wiki_repo / f"{WIKI_PREFIX}{item['dir_name']}.md"
    wiki_path.write_text(content, encoding="utf-8")

  PrintStatus("Updating sidebar")
  UpdateSidebar(wiki_repo / "_Sidebar.md", items)
  PrintStatus("Done")


def CloneLogmeRepo() -> tuple[tempfile.TemporaryDirectory, Path]:
  temp_dir = tempfile.TemporaryDirectory(prefix="logme_examples_")
  repo_dir = Path(temp_dir.name) / "logme"

  PrintStatus(f"Cloning logme repository into: {repo_dir}")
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
  parser.add_argument(
    "--skip-output",
    action="store_true",
    help="Do not build and run examples to capture console output."
  )
  parser.add_argument(
    "--run-timeout",
    type=int,
    default=DEFAULT_RUN_TIMEOUT,
    help=f"Timeout in seconds for each example run. Default: {DEFAULT_RUN_TIMEOUT}."
  )
  parser.add_argument(
    "--vcpkg-root",
    help=f"Path to vcpkg root. Used for captured example output. If omitted, VCPKG_ROOT is used, then {DEFAULT_VCPKG_ROOT}."
  )
  args = parser.parse_args()

  wiki_repo = Path(__file__).resolve().parents[1]
  ValidateWikiRepo(wiki_repo)
  temp_dir = None

  try:
    if args.logme_repo:
      logme_repo = Path(args.logme_repo).resolve()
      PrintStatus(f"Using local logme repository from --logme-repo: {logme_repo}")
    else:
      temp_dir, logme_repo = CloneLogmeRepo()

    SyncExamples(logme_repo, wiki_repo, not args.skip_output, args.run_timeout, args.vcpkg_root)
  finally:
    if temp_dir is not None:
      temp_dir.cleanup()

  return 0


if __name__ == "__main__":
  try:
    raise SystemExit(main())
  except RuntimeError as error:
    print(f"ERROR: {error}", file=sys.stderr)
    raise SystemExit(1)
