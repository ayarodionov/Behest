#!/usr/bin/env python3
"""Print the contract surface of Rattle source files, or check it against an approved copy.

In Rattle a function's contract (`requires`, `ensures`, `#[total]`, ...) sits in the
same .rt file as its body, so the file cannot be frozen by hash without freezing the
implementation too. This script extracts only the parts a human approves:

  - crate attributes (`#![total]`, `#![dialect(Rust)]`, ...)
  - every `pub fn` header, and `fn main`'s: attributes, signature and clauses, no body
  - every `pub struct`, `pub enum` and `pub trait`, whole (fields, ghost invariants)
  - every other line that mentions `ghost` outside a function body (models, imports),
    after the header of the `impl` it is in

Usage:
  contract_surface.py FILE.rt...                     print the surface
  contract_surface.py --check SURFACE FILE.rt...     exit 1 if it differs from SURFACE

Write the surface to a file (for example CONTRACT.surface), and freeze that file with
approved.sh. Run --check in the check chain: a changed clause then fails the check even
though the .rt file itself is not frozen.

A text extraction, not a parser: it strips comments, counts braces and parentheses, and
does not understand macros. Braces inside string literals in a header would confuse it.
"""
import re
import sys

CLAUSE = re.compile(r"(requires|ensures|always|panics_only_if|total_if|ghost|spec)(\s+\w+)?\s*$")
ITEM = re.compile(
    r"^[ \t]*(?:"
    r"(?P<crate>#!\[[^\n]*)"
    r"|(?P<attrs>(?:#\[[^\n]*\][ \t]*\n[ \t]*)*)(?:pub(?:\([^)\n]*\))?[ \t]+|(?=fn[ \t]+main\b))"
    r"(?:(?:const|async|unsafe|extern)[ \t]+)*(?P<kind>fn|struct|enum|trait)\b"
    r"|(?P<ghost>[^\n]*\bghost\b[^\n]*)"
    r")",
    re.M,
)


IMPL = re.compile(r"^[ \t]*(?:unsafe[ \t]+)?impl\b[^\n{]*", re.M)


def strip_comments(src):
    """Blank out // and /* */ comments, keeping string literals and line breaks."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * src.count("\n", i, j))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def matching(text, i):
    """Index just past the brace that closes the one at text[i]."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return j + 1
    return len(text)


def fn_header(text, start):
    """(header text, index after the body) for a function starting at `start`."""
    parens, i = 0, start
    while i < len(text):
        c = text[i]
        if c == "(":
            parens += 1
        elif c == ")":
            parens -= 1
        elif parens == 0 and c == ";":            # a declaration without a body
            return text[start:i + 1], i + 1
        elif parens == 0 and c == "{":
            if CLAUSE.search(text[start:i]):        # a clause's braces: part of the header
                i = matching(text, i)
                continue
            return text[start:i], matching(text, i)  # the body: skip it
        i += 1
    return text[start:], len(text)


def tidy(chunk):
    lines = (" ".join(line.split()) for line in chunk.splitlines())
    return [line for line in lines if line]


def surface(path):
    with open(path, encoding="utf-8") as fh:
        text = strip_comments(fh.read())
    out, pos, impl_shown = [f"== {path}"], 0, None
    while True:
        m = ITEM.search(text, pos)
        if not m:
            break
        if m.group("ghost"):
            impls = [i for i in IMPL.finditer(text, 0, m.start())]
            if impls and impls[-1].start() != impl_shown:
                impl_shown = impls[-1].start()
                out += ["in " + " ".join(impls[-1].group(0).split())]
            out += tidy(m.group(0))
            pos = m.end()
        elif m.group("crate"):
            out += tidy(m.group(0))
            pos = m.end()
        elif m.group("kind") == "fn":
            header, pos = fn_header(text, m.start())
            out += tidy(header)
        else:                                         # struct, enum or trait: the whole item
            brace, semi = text.find("{", m.end()), text.find(";", m.end())
            if brace < 0 or (0 <= semi < brace):
                end = semi + 1 if semi >= 0 else len(text)
            else:
                end = matching(text, brace)
            out += tidy(text[m.start():end])
            pos = end
    return out


def main(argv):
    check = None
    if argv[:1] == ["--check"]:
        if len(argv) < 3:
            print(__doc__, file=sys.stderr)
            return 2
        check, argv = argv[1], argv[2:]
    if not argv or argv[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    lines = [line for path in argv for line in surface(path)]
    if check is None:
        print("\n".join(lines))
        return 0
    with open(check, encoding="utf-8") as fh:
        approved = fh.read().splitlines()
    if approved == lines:
        print("contract surface matches " + check)
        return 0
    import difflib
    print(f"contract surface differs from {check} (- approved, + now):", file=sys.stderr)
    for line in difflib.unified_diff(approved, lines, check, "now", lineterm="", n=1):
        print("  " + line, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
