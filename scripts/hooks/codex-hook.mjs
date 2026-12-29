// Codex 훅 (.codex/hooks.json) — .claude/settings.json 훅과 같은 규칙을 Codex 입력 형식에 맞춰 적용한다.
// exit 2 + stderr: PreToolUse는 도구 호출을 막고, Stop은 stderr 내용으로 작업을 이어가게 한다.
import { execFileSync, execSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

const DANGEROUS = [
  /rm\s+-rf|git\s+push\s+--force|git\s+reset\s+--hard|DROP\s+TABLE/,
  // Windows의 Codex는 PowerShell을 쓴다
  /\b(Remove-Item|rm)\b(?=[^;|\n]*\s-Recurse\b)(?=[^;|\n]*\s-Force\b)/i,
];

const input = JSON.parse(readFileSync(0, "utf8"));

function block(message) {
  process.stderr.write(message + "\n");
  process.exit(2);
}

function findBash() {
  if (process.platform !== "win32") return "bash";
  // PATH의 bash는 WSL일 수 있어 Git Bash를 직접 찾는다 (<Git>/mingw64/libexec/git-core 기준)
  const execPath = execFileSync("git", ["--exec-path"], { encoding: "utf8" }).trim();
  return path.resolve(execPath, "../../../bin/bash.exe");
}

function checkPatch(patch) {
  const guard = path.join(import.meta.dirname, "tdd-guard.sh");
  const bash = findBash();
  for (const [, file] of patch.matchAll(/^\*\*\* (?:Add File|Update File|Move to): (.+?)\r?$/gm)) {
    const out = execFileSync(bash, [guard], {
      cwd: input.cwd,
      input: JSON.stringify({ tool_input: { file_path: path.resolve(input.cwd, file) } }),
      encoding: "utf8",
    });
    if (out.trim()) block(JSON.parse(out).hookSpecificOutput.permissionDecisionReason);
  }
}

function checkStop() {
  // 이미 한 번 이어간 턴이면 통과시켜 무한 반복을 막는다
  if (!input.stop_hook_active && existsSync(path.join(input.cwd, "package.json"))) {
    for (const command of ["npm run lint", "npm run build", "npm run test"]) {
      try {
        execSync(command, { cwd: input.cwd, encoding: "utf8", stdio: "pipe", maxBuffer: 64 * 1024 * 1024 });
      } catch (e) {
        block(`${command} 실패. 고친 뒤 마무리하세요.\n${`${e.stdout}${e.stderr}`.slice(-3000)}`);
      }
    }
  }
  process.stdout.write("{}"); // Stop은 exit 0일 때 stdout이 JSON이어야 한다
}

if (input.hook_event_name === "Stop") {
  checkStop();
} else if (input.tool_name === "apply_patch") {
  checkPatch(input.tool_input.command);
} else if (DANGEROUS.some((re) => re.test(input.tool_input.command))) {
  block("BLOCKED: 위험한 명령어가 감지되었습니다.");
}
