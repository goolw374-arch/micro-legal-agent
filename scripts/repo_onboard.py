"""扫描一个仓库，生成 SETUP_PLAN.md（只读，不执行任何安装脚本）。

用法：
    python scripts/repo_onboard.py --repo .
    python scripts/repo_onboard.py --repo path/to/repo --out SETUP_PLAN.md
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

SECRET_PATTERNS = {
    "OpenAI/DeepSeek key": re.compile(r"sk-[A-Za-z0-9]{16,}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "AWS key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private key": re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _package_json(root: Path) -> dict[str, Any]:
    path = root / "package.json"
    if not path.exists():
        return {}
    try:
        return json.loads(_read(path))
    except json.JSONDecodeError:
        return {}


def _node_projects(root: Path) -> list[tuple[Path, dict[str, Any]]]:
    projects: list[tuple[Path, dict[str, Any]]] = []
    candidates = [root] + [
        path
        for path in root.iterdir()
        if path.is_dir() and path.name not in {".git", "node_modules", "dist", ".venv", ".venv-ocr"}
    ]
    for directory in candidates:
        package = _package_json(directory)
        if package:
            projects.append((directory, package))
    return projects


def _pyproject(root: Path) -> dict[str, Any]:
    path = root / "pyproject.toml"
    if not path.exists() or tomllib is None:
        return {}
    try:
        return tomllib.loads(_read(path))
    except tomllib.TOMLDecodeError:
        return {}


def _detect_node(root: Path, pkg: dict[str, Any]) -> list[str]:
    if not pkg:
        return []
    scripts = pkg.get("scripts") or {}
    if (root / "pnpm-lock.yaml").exists():
        install = "pnpm install"
    elif (root / "yarn.lock").exists():
        install = "yarn install"
    else:
        install = "npm install"
    commands = [install]
    for name in ("test", "build", "lint", "dev"):
        if name in scripts:
            prefix = "pnpm" if "pnpm" in install else "yarn" if "yarn" in install else "npm"
            commands.append(f"{prefix} run {name}" if prefix != "npm" else f"npm run {name}")
    return commands


def _detect_python(root: Path, pyproject: dict[str, Any]) -> list[str]:
    commands = ["python -m venv .venv", ".venv/bin/pip install -e ."]
    if (root / "requirements.txt").exists():
        commands.append(".venv/bin/pip install -r requirements.txt")
    if (root / "tests").exists():
        commands.append(".venv/bin/python -m unittest discover -s tests -v")
    elif (root / "pytest.ini").exists() or "pytest" in _read(root / "pyproject.toml"):
        commands.append(".venv/bin/pytest -q")
    return commands


def _env_keys(root: Path) -> list[str]:
    keys: list[str] = []
    for name in (".env.example", ".env.sample", ".env.template"):
        path = root / name
        if not path.exists():
            continue
        for line in _read(path).splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                keys.append(line.split("=", 1)[0].strip())
    return list(dict.fromkeys(keys))


def _secret_warnings(root: Path) -> list[str]:
    warnings: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "node_modules" in path.parts:
            continue
        if path.stat().st_size > 512_000:
            continue
        text = _read(path)
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                warnings.append(f"{path.relative_to(root)}：疑似 {label}")
    return warnings


def _ci_commands(root: Path) -> list[str]:
    commands: list[str] = []
    workflows = root / ".github/workflows"
    if not workflows.exists():
        return commands
    for path in workflows.glob("*.y*ml"):
        for line in _read(path).splitlines():
            match = re.match(r"\s*run:\s*(.+)", line)
            if match and not match.group(1).startswith("|"):
                commands.append(match.group(1).strip())
    return list(dict.fromkeys(commands))


def _docker(root: Path) -> list[str]:
    if (root / "docker-compose.yml").exists() or (root / "docker-compose.yaml").exists():
        return ["docker compose up --build"]
    if (root / "Dockerfile").exists():
        return ["docker build -t app .", "docker run --rm app"]
    return []


def build_plan(root: Path) -> str:
    node_projects = _node_projects(root)
    pyproject = _pyproject(root)
    python_commands = _detect_python(root, pyproject)
    env_keys = _env_keys(root)
    secrets = _secret_warnings(root)
    ci_commands = _ci_commands(root)
    docker_commands = _docker(root)
    has_node = bool(node_projects)
    has_python = bool(pyproject) or (root / "requirements.txt").exists()

    lines = [
        "# SETUP_PLAN",
        "",
        f"- 仓库：`{root.name}`",
        f"- 扫描时间：{__import__('datetime').date.today().isoformat()}",
        "- 说明：本文件由只读扫描生成；**没有执行任何安装脚本**。",
        "",
        "## 检测结果",
        "",
        f"- Node 项目：{'是' if has_node else '否'}",
        f"- Python 项目：{'是' if has_python else '否'}",
        f"- Docker：{'是' if docker_commands else '否'}",
        f"- 测试目录：{'是' if (root / 'tests').exists() else '否'}",
        f"- `.env` 示例键：{len(env_keys)} 个",
        f"- CI 命令：{len(ci_commands)} 条",
        "",
    ]

    if node_projects:
        lines += ["## Node", ""]
        for directory, package in node_projects:
            relative = directory.relative_to(root)
            commands = _detect_node(directory, package)
            if directory != root:
                commands = [f"cd {relative}", *commands]
            lines += [f"### {relative}", "```bash", *commands, "```", ""]
    if python_commands:
        lines += ["## Python", "", "```bash", *python_commands, "```", ""]
    if docker_commands:
        lines += ["## Docker", "", "```bash", *docker_commands, "```", ""]
    if ci_commands:
        lines += ["## CI 中出现的命令", "", "```bash", *ci_commands, "```", ""]

    lines += ["## 环境变量", ""]
    if env_keys:
        lines += [f"- `{key}`" for key in env_keys]
    else:
        lines.append("- 未发现 `.env.example`；需要人工确认。")

    lines += ["", "## 需要人工确认", ""]
    if env_keys:
        lines.append("- 哪些 Key 必填、哪些可选？")
    lines.append("- 是否需要数据库/缓存/对象存储？")
    lines.append("- 测试是否需要网络/外部服务？")
    lines.append("- 是否有平台相关脚本（Windows/Linux/macOS）？")
    lines.append("- 依赖是否有私有包/内部 registry？")

    lines += ["", "## 安全扫描", ""]
    if secrets:
        lines += [f"- ⚠️ {item}" for item in secrets]
    else:
        lines.append("- 未发现明显的硬编码密钥（不等于绝对安全）。")

    lines += [
        "",
        "## 建议执行顺序",
        "",
        "1. 人工确认上面的“需要人工确认”；",
        "2. 在隔离环境/容器里安装依赖；",
        "3. 先跑测试，再跑构建；",
        "4. 记录失败项，不要直接修改业务代码；",
        "5. 生成 `AGENTS.md` / `.env.example` / `bootstrap` 脚本；",
        "6. 用 PR 交付，不直接 push 主分支。",
        "",
        "> 不要自动执行未审计的 `postinstall` / `setup.py` / `make`。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("SETUP_PLAN.md"))
    args = parser.parse_args()
    root = args.repo.resolve()
    if not root.is_dir():
        print(f"not a directory: {root}")
        return 2
    plan = build_plan(root)
    args.out.write_text(plan, encoding="utf-8")
    print(f"wrote {args.out} ({len(plan)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
