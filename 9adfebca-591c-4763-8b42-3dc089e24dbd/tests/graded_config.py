"""Turn the repository's vitest.config.mts into the verifier's graded config, in place.

The browser project also runs the dedupeSelectionRects unit file (it needs no jsdom), loads the
verifier lock as its last setup file, and the dev server sends a Content-Security-Policy that
refuses string-to-code evaluation in the page. Two browser commands carry the signed verdicts: the
Node process serves each test file's key once (graded/lock.ts takes it before the code under test
loads) and appends each signed verdict to the file test.sh names. The per-run secret the keys
derive from is read from a file test.sh writes, which is removed as soon as it is read.
"""

import sys
from pathlib import Path

path = Path(sys.argv[1])
s = path.read_text(encoding="utf-8")
COMMANDS = """
// Signed verdicts (graded/lock.ts). The secret stays in this Node process: read once from the file
// test.sh writes, which is then removed, and kept on Node's global should this file run again.
const gradedState = globalThis as unknown as {gradedSecret?: string};
if (gradedState.gradedSecret === undefined) {
  const file = process.env.GRADED_SECRET_FILE;
  gradedState.gradedSecret = '';
  if (file !== undefined && fs.existsSync(file)) {
    gradedState.gradedSecret = fs.readFileSync(file, 'utf8').trim();
    fs.rmSync(file);
  }
}
delete process.env.GRADED_SECRET_FILE;
const gradedVerdictFile = process.env.GRADED_VERDICT_FILE;
const gradedServed = new Set<string>();
const gradedFile = (testPath: string) =>
  path.relative(ROOT_DIR, testPath).split(path.sep).join('/');
const gradedCommands = {
  gradedKey(context: {testPath?: string}) {
    const secret = gradedState.gradedSecret ?? '';
    if (secret === '' || context.testPath === undefined) {
      return null;
    }
    const file = gradedFile(context.testPath);
    if (gradedServed.has(file)) {
      return null;
    }
    gradedServed.add(file);
    const key = createHmac('sha256', secret).update(`key\\n${file}`).digest('hex');
    return {abs: context.testPath, file, key};
  },
  gradedVerdict(context: {testPath?: string}, name: unknown, mac: unknown) {
    if (
      gradedVerdictFile !== undefined &&
      context.testPath !== undefined &&
      typeof name === 'string' &&
      typeof mac === 'string'
    ) {
      const row = {file: gradedFile(context.testPath), mac, name};
      fs.appendFileSync(gradedVerdictFile, `${JSON.stringify(row)}\\n`);
    }
  },
};
"""

EDITS = [
    ("import {defineConfig} from 'vitest/config';\n",
     "import {defineConfig} from 'vitest/config';\nimport {createHmac} from 'node:crypto';\n"),
    ("export default defineConfig({\n", COMMANDS.lstrip("\n") + "\nexport default defineConfig({\n"),
    ("            provider: playwright(),\n", "            provider: playwright(),\n            commands: gradedCommands,\n"),
    ("            'dev-examples/**/__tests__/browser/**/*.test{.ts,.tsx}',\n",
     "            'dev-examples/**/__tests__/browser/**/*.test{.ts,.tsx}',\n"
     "            'packages/lexical-utils/src/__tests__/unit/dedupeSelectionRects.test.ts',\n"),
    ("          name: 'browser',\n          setupFiles: ['./vitest.setup.mts'],\n",
     "          name: 'browser',\n          setupFiles: ['./vitest.setup.mts', './graded/lock.ts'],\n"),
    ("export default defineConfig({\n",
     "export default defineConfig({\n"
     "  server: {\n"
     "    headers: {\n"
     "      'Content-Security-Policy':\n"
     "        \"script-src 'self' 'unsafe-inline' blob:; worker-src 'self' blob:\",\n"
     "    },\n"
     "  },\n"),
]
for old, new in EDITS:
    if s.count(old) != 1:
        sys.exit(f"graded config: anchor not found once: {old[:60]!r}")
    s = s.replace(old, new)
path.write_text(s, encoding="utf-8")
