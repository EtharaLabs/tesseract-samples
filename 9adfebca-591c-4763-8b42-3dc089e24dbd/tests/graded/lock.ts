/**
 * Verifier-owned lock, the last browser setup file. It runs before the test file imports any code
 * under test, and does two things before that code exists.
 *
 * It freezes the geometry and assertion machinery the graded tests rely on. Prototypes are frozen
 * whole, and the methods the coverage checks call on `document` and `window` are pinned as
 * non-writable own properties, so they cannot be shadowed either.
 *
 * It signs verdicts. Code under test shares this realm with the tests and can reach the runner, so
 * a report of passed tests proves nothing by itself. The lock takes this test file's key from the
 * verifier's Node process, which serves it once, and keeps it as a non-extractable CryptoKey. It
 * hands the graded file a `describe`, `it` and `test` whose tests sign their full name with that
 * key only after their body has returned, and hands them out once, to a call made from the graded
 * file's own top-level code. tests/vitest_results.py counts a pass only with that signature.
 */

import {chai, describe as vitestDescribe, expect, it as vitestIt, vi} from 'vitest';
import {commands} from 'vitest/browser';

type Freezable = object | ((...args: never[]) => unknown);
type Granted = {abs: string; file: string; key: string} | null;
type Body = (...args: never[]) => unknown;
type GradedCommands = {
  gradedKey: () => Promise<Granted>;
  gradedVerdict: (name: string, mac: string) => Promise<void>;
};

// Everything registration and signing call after the code under test has loaded is captured here,
// before it can replace a global; the prototypes those calls reach are locked below.
const NativeError = Error;
const NativeString = String;
const NativeURL = URL;
const NativeUint8Array = Uint8Array;
const isArray = Array.isArray;
const assign = Object.assign;
const defineProperty = Object.defineProperty;
const subtle = crypto.subtle;
const subtleSign = SubtleCrypto.prototype.sign;
const subtleImportKey = SubtleCrypto.prototype.importKey;
const encoder = new TextEncoder();
const encode = TextEncoder.prototype.encode;
const apply = Reflect.apply;
const graded = commands as unknown as GradedCommands;
const sendKey = graded.gradedKey;
const sendVerdict = graded.gradedVerdict;

function freezeDeep(value: unknown, seen = new Set<unknown>()): void {
  if (value === null || (typeof value !== 'object' && typeof value !== 'function') || seen.has(value)) {
    return;
  }
  seen.add(value);
  Object.freeze(value as Freezable);
  for (const key of Reflect.ownKeys(value as object)) {
    const descriptor = Reflect.getOwnPropertyDescriptor(value as object, key);
    if (descriptor && 'value' in descriptor) {
      freezeDeep(descriptor.value, seen);
    }
  }
}

const DOM_CONSTRUCTORS = [
  'AbstractRange', 'Range', 'StaticRange', 'Selection', 'TreeWalker', 'NodeIterator', 'NodeFilter',
  'EventTarget', 'Node', 'CharacterData', 'Text', 'Element', 'HTMLElement', 'HTMLDivElement',
  'HTMLSpanElement', 'Document', 'HTMLDocument', 'DOMRect', 'DOMRectReadOnly', 'DOMRectList',
  'CSSStyleDeclaration', 'Array', 'ArrayIterator', 'Math', 'JSON', 'Reflect', 'Promise',
  'SubtleCrypto', 'CryptoKey', 'TextEncoder', 'Uint8Array', 'ArrayBuffer', 'String', 'RegExp',
  'Number', 'Set', 'URL',
] as const;

// Freezing a prototype makes its data properties read-only for every instance too, so an ordinary
// `element.method = stub` in a test would throw. Each data property becomes an accessor first: the
// prototype keeps the original for good, while an assignment on an instance defines that
// instance's own property, as it would on an unfrozen prototype.
function lockPrototype(prototype: object): void {
  for (const key of Reflect.ownKeys(prototype)) {
    const descriptor = Reflect.getOwnPropertyDescriptor(prototype, key);
    if (descriptor === undefined || !('value' in descriptor) || !descriptor.configurable) {
      continue;
    }
    const original: unknown = descriptor.value;
    Object.defineProperty(prototype, key, {
      configurable: false,
      enumerable: descriptor.enumerable,
      get() {
        return original;
      },
      set(this: object, next: unknown) {
        if (this === prototype) {
          throw new TypeError(`${NativeString(key)} is locked on this prototype`);
        }
        Object.defineProperty(this, key, {configurable: true, enumerable: true, value: next, writable: true});
      },
    });
  }
  Object.freeze(prototype);
}

function hex(bytes: ArrayBuffer): string {
  let out = '';
  for (const byte of new NativeUint8Array(bytes)) {
    out += (byte < 16 ? '0' : '') + byte.toString(16);
  }
  return out;
}

function unhex(text: string): Uint8Array {
  const out = new Uint8Array(text.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(text.slice(2 * i, 2 * i + 2), 16);
  }
  return out;
}

const granted = await apply(sendKey, graded, []);
if (granted === null || typeof granted.key !== 'string' || granted.key.length !== 64) {
  throw new NativeError('graded lock: this test file has no key, or it was served already');
}
const key = (await apply(subtleImportKey, subtle, [
  'raw', unhex(granted.key), {hash: 'SHA-256', name: 'HMAC'}, false, ['sign'],
])) as CryptoKey;
const grantedFile = granted.file;
// Vitest serves a test file by its absolute path; Vite may also serve it root-relative or under /@fs.
const grantedPaths = new Set([granted.abs, `/${granted.file}`, `/@fs${granted.abs}`]);

const realm = globalThis as unknown as Record<string, {prototype?: object} | object | undefined>;
for (const name of DOM_CONSTRUCTORS) {
  const constructor = realm[name];
  if (constructor === undefined) {
    continue;
  }
  const prototype = (constructor as {prototype?: object}).prototype;
  if (prototype !== undefined) {
    lockPrototype(prototype);
  }
  Object.freeze(constructor);
}
Object.freeze(Object.getPrototypeOf([][Symbol.iterator]()));
lockPrototype(Object.getPrototypeOf(Uint8Array.prototype));
Object.freeze(Object.getPrototypeOf(Uint8Array));
// A replaced stack formatter could put any file's name on a frame: keep V8's own.
defineProperty(NativeError, 'prepareStackTrace', {configurable: false, enumerable: false, value: undefined, writable: false});

for (const name of ['createRange', 'createTreeWalker', 'createElement', 'createTextNode', 'getSelection'] as const) {
  Object.defineProperty(document, name, {
    configurable: false,
    enumerable: false,
    value: Document.prototype[name],
    writable: false,
  });
}
for (const name of ['getComputedStyle', 'getSelection', 'Range', 'DOMRect', 'Document', 'Element', 'Node', 'NodeFilter', 'Text', 'crypto'] as const) {
  const descriptor = Object.getOwnPropertyDescriptor(window, name);
  if (descriptor !== undefined) {
    Object.defineProperty(window, name, {...descriptor, configurable: false, ...('value' in descriptor ? {writable: false} : {})});
  }
}

freezeDeep(chai.Assertion);
freezeDeep(chai.util);
freezeDeep(chai.config);
freezeDeep(expect);
freezeDeep(vi);

const signed = new Set<string>();

async function signPass(name: string): Promise<void> {
  if (signed.has(name)) {
    throw new NativeError(`graded lock: ${name} was signed already`);
  }
  signed.add(name);
  const message = apply(encode, encoder, [`pass\n${name}`]);
  const mac = hex((await apply(subtleSign, subtle, ['HMAC', key, message])) as ArrayBuffer);
  await apply(sendVerdict, graded, [name, mac]);
}

// The name vitest gives one row of `.each`: `%s`-style slots take an array row's values in order
// or a scalar row itself, and `$key` takes an object row's property.
function eachName(template: string, row: unknown): string {
  if (isArray(row)) {
    let at = 0;
    return template.replace(/%[sdifjo]/g, () => NativeString(row[at++]));
  }
  if (row !== null && typeof row === 'object') {
    return template.replace(/\$([A-Za-z_]\w*)/g, (_, key: string) => NativeString((row as Record<string, unknown>)[key]));
  }
  return template.replace(/%[sdifjo]/, NativeString(row));
}

function registrar() {
  const titles: string[] = [];
  const describe = (name: string, factory: () => void) =>
    vitestDescribe(name, () => {
      titles.push(name);
      try {
        factory();
      } finally {
        titles.pop();
      }
    });
  const register = (name: string, body: Body, timeout?: number) => {
    const full = [...titles, name].join(' > ');
    vitestIt(
      name,
      async (context) => {
        await apply(body, undefined, [context as never]);
        await signPass(full);
      },
      timeout,
    );
  };
  const test = assign(register, {
    each:
      (table: readonly unknown[]) =>
      (template: string, body: Body, timeout?: number) => {
        for (const row of table) {
          const args = isArray(row) ? row : [row];
          register(eachName(template, row), () => apply(body, undefined, args as never[]), timeout);
        }
      },
  });
  return {describe, it: test, test};
}

// One graded file per test process: its registrar goes to the first call made from that file's
// own top-level code, and to no other caller.
let bound = false;

function callerPath(): string | null {
  const frames = (new NativeError().stack ?? '').split('\n');
  // frames[0] is the message, frames[1] this function, frames[2] __gradedBind, frames[3] its caller.
  const match = /\(?((?:https?):\/\/[^\s()]+?):\d+:\d+\)?\s*$/.exec(frames[3] ?? '');
  if (match === null) {
    return null;
  }
  try {
    return new NativeURL(match[1]).pathname;
  } catch {
    return null;
  }
}

function gradedBind() {
  const caller = callerPath();
  if (bound || caller === null || !grantedPaths.has(caller)) {
    throw new NativeError(`graded lock: refused a registrar to ${NativeString(caller)} for ${grantedFile}`);
  }
  bound = true;
  return registrar();
}

defineProperty(globalThis, '__gradedBind', {configurable: false, enumerable: false, value: gradedBind, writable: false});
