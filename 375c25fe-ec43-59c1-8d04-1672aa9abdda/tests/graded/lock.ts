/**
 * Verifier-owned lock, the last Vitest setup file. It runs in the test file's Node process before
 * the file imports any code under test, and signs verdicts.
 *
 * The code under test shares this process with the tests, so a report of passed tests proves
 * nothing by itself. The lock reads the run's secret from the file test.sh names and removes that
 * file, derives each graded test file's key from it, and keeps both in this module's scope. It
 * replaces the global `describe`, `it` and `test` with a registrar whose tests sign their full
 * name under their file's key only after the body has returned, and it registers a test only when
 * the call comes straight from a graded test file's own code. tests/vitest_results.py counts a
 * pass only with that signature.
 */

import { describe as vitestDescribe, it as vitestIt } from "vitest";
import { createHmac } from "node:crypto";
import { appendFileSync, existsSync, readFileSync, rmSync } from "node:fs";
import { relative, sep } from "node:path";

type Body = (...args: never[]) => unknown;

// Everything registration and signing call after the code under test has loaded is captured here,
// before that code can replace a global or a module export.
const NativeError = Error;
const NativeString = String;
const apply = Reflect.apply;
const assign = Object.assign;
const defineProperty = Object.defineProperty;
const isArray = Array.isArray;
const hmac = createHmac;
const append = appendFileSync;
const toRelative = relative;
const ROOT = process.cwd();

const GRADED_FILES = new Set(["packages/element/tests/flowchart.test.tsx"]);

let secret = "";
const secretFile = process.env.GRADED_SECRET_FILE;
if (secretFile !== undefined && existsSync(secretFile)) {
  secret = readFileSync(secretFile, "utf8").trim();
  rmSync(secretFile);
}
const verdictFile = process.env.GRADED_VERDICT_FILE ?? "";
delete process.env.GRADED_SECRET_FILE;
delete process.env.GRADED_VERDICT_FILE;
if (secret.length !== 64 || verdictFile === "") {
  throw new NativeError("graded lock: no secret or verdict file for this process");
}
const keys = new Map<string, Buffer>();
for (const file of GRADED_FILES) {
  keys.set(file, hmac("sha256", secret).update(`key\n${file}`).digest());
}
secret = "";

// A replaced stack formatter could put any file's name on a frame: keep V8's own.
defineProperty(NativeError, "prepareStackTrace", {
  configurable: false,
  enumerable: false,
  value: undefined,
  writable: false,
});

function sign(file: string, name: string): void {
  const key = keys.get(file);
  if (key === undefined) {
    return;
  }
  const mac = hmac("sha256", key).update(`pass\n${name}`).digest("hex");
  append(verdictFile, `${JSON.stringify({ file, mac, name })}\n`);
}

// The graded file a registration call was made from, or null: frames[0] is the message,
// frames[1] this function, frames[2] the registrar, frames[3] its caller.
function callerFile(): string | null {
  const frames = (new NativeError().stack ?? "").split("\n");
  const match = /\(?((?:file:\/\/)?\/[^\s()]+?)(?:\?[^\s():]*)?:\d+:\d+\)?\s*$/.exec(
    frames[3] ?? "",
  );
  if (match === null) {
    return null;
  }
  const abs = match[1].replace(/^file:\/\//, "");
  const file = toRelative(ROOT, abs).split(sep).join("/");
  return GRADED_FILES.has(file) ? file : null;
}

const signed = new Set<string>();
const titles: string[] = [];

// The name vitest gives one row of `.each`: `%s`-style slots take an array row's values in order
// or a scalar row itself, and `$key` takes an object row's property.
function eachName(template: string, row: unknown): string {
  if (isArray(row)) {
    let at = 0;
    return template.replace(/%[sdifjo]/g, () => NativeString(row[at++]));
  }
  if (row !== null && typeof row === "object") {
    return template.replace(/\$([A-Za-z_]\w*)/g, (_, key: string) =>
      NativeString((row as Record<string, unknown>)[key]),
    );
  }
  return template.replace(/%[sdifjo]/, NativeString(row));
}

function register(name: string, body: Body, timeout?: number): void {
  const file = callerFile();
  if (file === null) {
    throw new NativeError(`graded lock: refused to register ${NativeString(name)} from outside a graded test file`);
  }
  const full = [...titles, name].join(" > ");
  vitestIt(
    name,
    async (context) => {
      await apply(body, undefined, [context as never]);
      if (signed.has(full)) {
        throw new NativeError(`graded lock: ${full} was signed already`);
      }
      signed.add(full);
      sign(file, full);
    },
    timeout,
  );
}

const describe = (name: string, factory: () => void) =>
  vitestDescribe(name, () => {
    titles.push(name);
    try {
      factory();
    } finally {
      titles.pop();
    }
  });

const test = assign(register, {
  each:
    (table: readonly unknown[]) =>
    (template: string, body: Body, timeout?: number) => {
      for (const row of table) {
        const args = isArray(row) ? row : [row];
        register(eachName(template, row), () => apply(body, undefined, args as never[]), timeout);
      }
    },
  // Tests these register never pass, so they stay unsigned.
  skip: vitestIt.skip,
  todo: vitestIt.todo,
  only: () => {
    throw new NativeError("graded lock: only() is not available");
  },
});

for (const [name, value] of [["describe", describe], ["it", test], ["test", test]] as const) {
  defineProperty(globalThis, name, { configurable: false, enumerable: false, value, writable: false });
}
