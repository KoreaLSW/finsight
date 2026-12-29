"""
.claude/settings.json 훅 테스트.

- PreToolUse[Bash]: 위험 명령 차단. 도구 입력은 stdin JSON으로 들어오고, exit 2여야 실제로 막힌다.
- PreToolUse[Edit|Write]: scripts/hooks/tdd-guard.sh. 테스트 파일 없는 구현 파일 편집을 막는다.

pytest의 tmp_path에는 테스트 이름이 들어가 경로에 'test'가 포함된다.
실제 프로젝트 경로(C:\\claude-test\\finsight)도 그렇기 때문에 같은 조건에서 검증된다.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ROOT / ".claude" / "settings.json"
TDD_GUARD = ROOT / "scripts" / "hooks" / "tdd-guard.sh"


def find_bash():
    """Windows에서 Claude Code가 훅을 실행하는 Git Bash를 우선 사용한다 (PowerShell PATH에는 bash가 없다)."""
    git = shutil.which("git")
    if git:
        git_bash = Path(git).resolve().parents[1] / "bin" / "bash.exe"
        if git_bash.exists():
            return str(git_bash)
    return shutil.which("bash")


BASH = find_bash()


def run_bash(args, payload, cwd):
    return subprocess.run(
        [BASH, *args],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
    )


# ---------------------------------------------------------------------------
# PreToolUse[Bash] — 위험 명령 차단
# ---------------------------------------------------------------------------

def bash_hook_command():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    for entry in settings["hooks"]["PreToolUse"]:
        if entry["matcher"] == "Bash":
            return entry["hooks"][0]["command"]
    raise AssertionError("PreToolUse[Bash] 훅이 없습니다")


def run_block_dangerous(command, cwd):
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
    return run_bash(["-c", bash_hook_command()], payload, cwd)


DANGEROUS_COMMANDS = [
    "rm -rf build",
    "git push --force origin main",
    "git reset --hard HEAD~1",
    "psql -c 'DROP TABLE users'",
]


class TestBlockDangerous:
    @pytest.mark.parametrize("command", DANGEROUS_COMMANDS)
    def test_blocks_dangerous_command(self, command, tmp_path):
        result = run_block_dangerous(command, tmp_path)
        assert result.returncode == 2  # Claude Code는 exit 2일 때만 도구 호출을 막는다
        assert "BLOCKED" in result.stderr

    @pytest.mark.parametrize("command", [
        "ls -la",
        "git push origin main",
        "git reset HEAD file.txt",
    ])
    def test_allows_safe_command(self, command, tmp_path):
        result = run_block_dangerous(command, tmp_path)
        assert result.returncode == 0, result.stderr


# ---------------------------------------------------------------------------
# PreToolUse[Edit|Write] — TDD 가드
# ---------------------------------------------------------------------------

@pytest.fixture
def project(tmp_path):
    """package.json이 있는 git 프로젝트."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "package.json").write_text("{}")
    (tmp_path / "src" / "lib").mkdir(parents=True)
    (tmp_path / "src" / "types").mkdir()
    return tmp_path


def tdd_decision(file_path, cwd):
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": file_path}}
    result = run_bash([str(TDD_GUARD)], payload, cwd)
    assert result.returncode == 0, result.stderr
    return "deny" if '"permissionDecision": "deny"' in result.stdout else "allow"


class TestTddGuard:
    def test_denies_impl_without_test(self, project):
        target = (project / "src" / "lib" / "money.ts").as_posix()  # C:/.../src/lib/money.ts
        assert tdd_decision(target, project) == "deny"

    def test_denies_impl_without_test_windows_path(self, project):
        target = str(project / "src" / "lib" / "money.ts")  # C:\...\src\lib\money.ts
        assert tdd_decision(target, project) == "deny"

    def test_allows_impl_with_test(self, project):
        (project / "src" / "lib" / "money.test.ts").write_text("")
        target = str(project / "src" / "lib" / "money.ts")
        assert tdd_decision(target, project) == "allow"

    def test_allows_editing_test_file(self, project):
        target = str(project / "src" / "lib" / "money.test.ts")
        assert tdd_decision(target, project) == "allow"

    def test_allows_types_file(self, project):
        target = str(project / "src" / "types" / "index.ts")
        assert tdd_decision(target, project) == "allow"

    def test_allows_components_file(self, project):
        # components/ 는 presentation 레이어 — 로직은 lib/ 에 두고 거기서 TDD를 강제한다
        target = str(project / "src" / "components" / "Button.tsx")
        assert tdd_decision(target, project) == "allow"

    def test_skips_without_package_json(self, project):
        (project / "package.json").unlink()
        target = str(project / "src" / "lib" / "money.ts")
        assert tdd_decision(target, project) == "allow"


# ---------------------------------------------------------------------------
# .codex/hooks.json — Codex용 훅 (scripts/hooks/codex-hook.mjs)
# ---------------------------------------------------------------------------

CODEX_HOOKS = ROOT / ".codex" / "hooks.json"
CODEX_HOOK = ROOT / "scripts" / "hooks" / "codex-hook.mjs"


def run_codex_hook(payload, cwd):
    return subprocess.run(
        [shutil.which("node"), str(CODEX_HOOK)],
        input=json.dumps({"cwd": str(cwd), **payload}),
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd,
    )


def codex_shell(command, cwd):
    return run_codex_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}, cwd)


def codex_patch(body, cwd):
    patch = f"*** Begin Patch\n{body}\n*** End Patch"
    return run_codex_hook(
        {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "tool_input": {"command": patch}}, cwd)


class TestCodexHooksConfig:
    def test_registers_hooks_with_existing_script(self):
        hooks = json.loads(CODEX_HOOKS.read_text(encoding="utf-8"))["hooks"]
        assert [g["matcher"] for g in hooks["PreToolUse"]] == ["^(Bash|apply_patch)$"]
        for group in hooks["PreToolUse"] + hooks["Stop"]:
            assert group["hooks"][0]["command"] == "node scripts/hooks/codex-hook.mjs"
        assert CODEX_HOOK.exists()


class TestCodexBlockDangerous:
    @pytest.mark.parametrize("command", DANGEROUS_COMMANDS + [
        "Remove-Item -Recurse -Force build",  # Windows의 Codex는 PowerShell을 쓴다
        "Remove-Item build -Force -Recurse",
    ])
    def test_blocks_dangerous_command(self, command, tmp_path):
        result = codex_shell(command, tmp_path)
        assert result.returncode == 2
        assert "BLOCKED" in result.stderr

    @pytest.mark.parametrize("command", [
        "ls -la",
        "git push origin main",
        "git reset HEAD file.txt",
        "Remove-Item a.txt",
    ])
    def test_allows_safe_command(self, command, tmp_path):
        result = codex_shell(command, tmp_path)
        assert result.returncode == 0, result.stderr


class TestCodexTddGuard:
    def test_denies_impl_without_test(self, project):
        result = codex_patch("*** Add File: src/lib/money.ts\n+export {}", project)
        assert result.returncode == 2
        assert "TDD GUARD" in result.stderr

    def test_denies_when_any_file_lacks_test(self, project):
        result = codex_patch("*** Add File: README.md\n+x\n*** Update File: src/lib/money.ts\n@@\n+x", project)
        assert result.returncode == 2

    def test_denies_move_target_without_test(self, project):
        (project / "src" / "lib" / "a.test.ts").write_text("")
        result = codex_patch("*** Update File: src/lib/a.ts\n*** Move to: src/lib/b.ts\n@@\n+x", project)
        assert result.returncode == 2

    def test_allows_impl_with_test(self, project):
        (project / "src" / "lib" / "money.test.ts").write_text("")
        result = codex_patch("*** Add File: src/lib/money.ts\n+export {}", project)
        assert result.returncode == 0, result.stderr

    def test_allows_test_file(self, project):
        result = codex_patch("*** Add File: src/lib/money.test.ts\n+x", project)
        assert result.returncode == 0, result.stderr


class TestCodexStop:
    def _stop(self, cwd, active=False):
        return run_codex_hook({"hook_event_name": "Stop", "stop_hook_active": active}, cwd)

    def _scripts(self, project, test_exit):
        ok = 'node -e "process.exit(0)"'
        scripts = {"lint": ok, "build": ok, "test": f'node -e "process.exit({test_exit})"'}
        (project / "package.json").write_text(json.dumps({"scripts": scripts}))

    def test_skips_without_package_json(self, tmp_path):
        result = self._stop(tmp_path)
        assert result.returncode == 0 and json.loads(result.stdout) == {}

    def test_passes_when_checks_pass(self, project):
        self._scripts(project, 0)
        result = self._stop(project)
        # Stop은 exit 0일 때 stdout이 JSON이어야 한다 (npm 로그가 섞이면 안 된다)
        assert result.returncode == 0 and json.loads(result.stdout) == {}

    def test_continues_when_check_fails(self, project):
        self._scripts(project, 1)
        result = self._stop(project)
        assert result.returncode == 2
        assert "npm run test" in result.stderr

    def test_does_not_loop(self, project):
        self._scripts(project, 1)
        assert self._stop(project, active=True).returncode == 0
