// Read TypeScript/JavaScript sources with the repository's own TypeScript parser, so comments,
// strings, template literals and regular expressions are told apart exactly as the compiler does.
//   node scan_tokens.mjs <typescript module path> <file>...
// Prints one JSON object per file: {"file", "identifiers": [...], "literals": [...]}, where
// identifiers also carry "import()" for a dynamic import and "import.meta" for the meta property.
// A name that only labels a member (`a.top`, `{top: 1}`, a method or property declaration) is
// prefixed with a dot, so it is never taken for a reference to a global of the same name. A name that
// TypeScript's binder resolves to a binding this module declares itself (`const top`, a parameter
// `parent`, an import alias) is prefixed with a tilde: it shadows the global, so it is no reference
// to it. Ambient (`declare`) declarations and files that are not ES modules are never treated so.
// A file that cannot be read or parsed yields {"file", "error"}.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';

const [tsPath, ...files] = process.argv.slice(2);
const ts = createRequire(import.meta.url)(tsPath);
const K = ts.SyntaxKind;

for (const file of files) {
  let text;
  try {
    text = readFileSync(file, 'utf8');
  } catch (error) {
    console.log(JSON.stringify({file, error: String(error)}));
    continue;
  }
  const kind = /\.[cm]?tsx$|\.jsx$/.test(file) ? ts.ScriptKind.TSX : ts.ScriptKind.TS;
  const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, kind);
  if (source.parseDiagnostics && source.parseDiagnostics.length > 0) {
    console.log(JSON.stringify({file, error: 'parse error'}));
    continue;
  }
  const isLocal = localResolver(file, text, source);
  const identifiers = [];
  const literals = [];
  const visit = (node) => {
    switch (node.kind) {
      case K.Identifier:
        identifiers.push(isMemberName(node) ? `.${node.text}` : isLocal(node) ? `~${node.text}` : node.text);
        break;
      case K.PrivateIdentifier:
        identifiers.push(node.text.slice(1));
        break;
      case K.StringLiteral:
      case K.NoSubstitutionTemplateLiteral:
      case K.RegularExpressionLiteral:
        literals.push(node.text);
        break;
      case K.TemplateHead:
      case K.TemplateMiddle:
      case K.TemplateTail:
        literals.push(node.text);
        break;
      case K.MetaProperty:
        identifiers.push(`${ts.tokenToString(node.keywordToken)}.${node.name.text}`);
        break;
      case K.CallExpression:
        if (node.expression.kind === K.ImportKeyword) identifiers.push('import()');
        break;
      default:
        break;
    }
    ts.forEachChild(node, visit);
  };
  visit(source);
  console.log(JSON.stringify({file, identifiers, literals}));
}

// Whether an identifier resolves to a runtime binding that this module itself declares. The file is
// bound alone, with no library and no imports resolved, so a global never resolves to a declaration here.
function localResolver(file, text, source) {
  if (!ts.isExternalModule(source)) return () => false;
  const options = {noLib: true, noResolve: true, allowJs: true, types: [], target: ts.ScriptTarget.Latest};
  const host = {
    getSourceFile: (name) => (name === file ? source : undefined),
    getDefaultLibFileName: () => 'lib.d.ts',
    writeFile: () => {},
    getCurrentDirectory: () => '/',
    getCanonicalFileName: (name) => name,
    useCaseSensitiveFileNames: () => true,
    getNewLine: () => '\n',
    fileExists: (name) => name === file,
    readFile: (name) => (name === file ? text : undefined),
  };
  const checker = ts.createProgram({rootNames: [file], options, host}).getTypeChecker();
  return (node) => {
    const symbol = checker.getSymbolAtLocation(node);
    const declarations = (symbol && symbol.declarations) || [];
    return declarations.length > 0 && declarations.every(
      (d) => d.getSourceFile() === source && (d.flags & ts.NodeFlags.Ambient) === 0,
    );
  };
}

function isMemberName(node) {
  const parent = node.parent;
  if (parent === undefined) return false;
  switch (parent.kind) {
    case K.PropertyAccessExpression:
    case K.QualifiedName:
      return parent.name === node || parent.right === node;
    case K.PropertyAssignment:
    case K.MethodDeclaration:
    case K.PropertyDeclaration:
    case K.PropertySignature:
    case K.MethodSignature:
    case K.GetAccessor:
    case K.SetAccessor:
    case K.EnumMember:
    case K.JsxAttribute:
      return parent.name === node;
    case K.BindingElement:
      return parent.propertyName === node;
    default:
      return false;
  }
}
