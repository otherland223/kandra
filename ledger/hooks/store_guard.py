#!/usr/bin/env python3
"""PreToolUse on Write, Edit, NotebookEdit and Bash: registered data files are not changed, moved or deleted.

Bash commands are checked as text. This stops accidents, not somebody who wants to get around it: a script or a program
that writes into the store from inside is not seen here, but data_store.py check finds the change afterwards.


@relation(R-DATA-7, scope=file)
"""
import fnmatch, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe
import labcommon as C
import data_store as D

WHY = ("{p} is registered data and is not changed by hand. A correction goes into data/metadata/ of the project. New data is "
       "registered with: python3 ~/ledger/data_store.py add. A file is replaced only by the scientist's decision (--decision D-...). "
       "(Bash commands are checked as text; this is best effort.)")
PACKERS = {"gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz"}
CHANGES = {"rm", "mv", "chmod", "chown", "truncate", "tee", "shred", "unlink", "touch"} | PACKERS
INTO = {"cp", "rsync", "ln", "install"}
BEFORE = {"sudo", "env", "nice", "ionice", "command", "time", "nohup", "timeout", "exec", "xargs", "stdbuf"}
SHELLS = {"bash", "sh", "zsh", "dash"}
WORDS = {"then", "do", "else", "elif", "if", "while", "until", "!", "{"}
LISTS = {"ls", "find", "echo", "printf", "realpath", "readlink"}      # what they print are names of files
KNOWN = CHANGES | INTO | SHELLS | {"sed", "perl", "find", "dd", "curl", "wget", "tar", "eval", "unzip", "sort", "read", "git"}


def heredocs(text):
    """Leaves out the text that is given to a program with <<EOF, but not when the program is a shell."""
    if "<<" not in text:
        return text

    def body(m):
        return m[1] + "\n" + m[3] if re.search(r"(^|[\s;&|(/])(ba|z|da)?sh(?![\w.])[^|;&]*$", m[1].split("<<")[0]) else m[1]
    return re.sub(r"([^\n]*<<-?[ \t]*['\"]?(\w+)['\"]?[^\n]*)\n(.*?\n|)\s*\2(?=\s|$)", body, text, flags=re.S)


OPERATOR = re.compile(r"&>>?|[<>]\(|<<<|<<-?|>>|>\||>&|<&|<>|[<>]|&&|\|\||\|&|;;|[;&|()\n`]")


def split(text):
    """Words and operators of a shell command, with the rules for quotation marks, backslashes and comments."""
    out, word, i = [], None, 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            if text[i + 1:i + 2] != "\n":
                word = (word or "") + text[i + 1:i + 2]
            i += 2
        elif c == "'":
            end = text.find("'", i + 1)
            end = len(text) if end < 0 else end
            word = (word or "") + text[i + 1:end]; i = end + 1
        elif c == '"':
            m = re.compile(r'"((?:[^"\\]|\\.)*)("|$)', re.S).match(text, i)
            inside = m[1] if m else text[i + 1:]
            out += [("inner", x or y) for x, y in re.findall(r"\$\((.*)\)|`([^`]*)`", inside, re.S)]
            word = (word or "") + re.sub(r'\\(["\\$`])', r"\1", inside); i = m.end() if m else len(text)
        elif c == "#" and word is None:
            i = text.find("\n", i) if "\n" in text[i:] else len(text)
        elif c in " \t\r" or OPERATOR.match(text, i):
            m = OPERATOR.match(text, i)
            if word is not None and not (m and re.search("[<>]", m[0]) and word.isdigit()) and not (m and m[0] == "(" and word == "$"):
                out.append(("word", word[:-1] if m and m[0] == "(" and word.endswith("$") else word))
            inner, word = m and m[0] == "(" and (word or "").endswith("$"), None
            if m:
                out.append(("op", "$(" if inner else {"<(": "(", ">(": "(", "`": ";"}.get(m[0], m[0])))
            i = m.end() if m else i + 1
        else:
            word = (word or "") + c; i += 1
    return out + ([("word", word)] if word is not None else [])


def names(words):
    """The files that a command prints, as far as its own words name them: ls and find, but not cat."""
    if not words or os.path.basename(words[0]) not in LISTS:
        return []
    return [x for x in words[1:] if not x.startswith("-")] or (["."] if os.path.basename(words[0]) in ("ls", "find") else [])


def only_reads(opts):
    return any(re.fullmatch(r"-\w*[ctlk]\w*|--(stdout|to-stdout|test|list|keep)", o) for o in opts)


class Guard:
    def __init__(self, cwd):
        self.cwd, self.old, self.vars = cwd, cwd, {}
        self.tiers = [os.path.join("shared_data", t) for t in (*D.TIERS.values(), "replaced")]
        self.listed = {r["path"] for r in C.read_csv("CATALOGUE.csv", check=False) if r.get("path")}      # damaged: the store itself stays protected
        self.folders = {d for x in self.listed for d in self.above(x)}

    @staticmethod
    def above(path):
        while path := os.path.dirname(path.rstrip("/")):
            yield path

    def data(self, word, folder=False):
        """True when the word names registered data. folder: also when it names a folder that contains some."""
        p = os.path.expanduser(re.sub(r"^\$(HOME|\{HOME\})(?=/|$)", "~", word))
        p = p if os.path.isabs(p) else os.path.join(self.cwd, p)
        for q in (glob.glob(p) if re.search(r"[*?\[]", p) else []) + [p]:
            key = D.rel(os.path.realpath(q))
            if key in self.listed or any((key + os.sep).startswith(t + os.sep) for t in self.tiers):
                return True
            if folder and os.path.isdir(q) and (any((x + os.sep).startswith(os.path.realpath(q).rstrip("/") + os.sep) for x in (D.root(), D.store()))
                                                or key in self.folders
                                                or any(t.startswith(key + os.sep) and os.path.isdir(os.path.join(D.root(), t)) for t in self.tiers)):
                return True
        return False

    def fill(self, word):
        """Variables that were set before in the same command. Their values are filled in already."""
        words = [word]
        for _ in range(3):                         # {raw,provider}
            words = [m[1] + x + m[3] if m else w for w in words for m in [re.match(r"(.*?)(?<!\$)\{([^{}\s]*,[^{}\s]*)\}(.*)", w, re.S)] for x in (m[2].split(",") if m else [""])][:200]
        for name in dict.fromkeys(re.findall(r"\$\{?(\w+)\}?", word)):
            if name in self.vars:
                words = [re.sub(r"\$(\{" + name + r"\}|" + name + r"\b)", lambda _: v, x) for x in words for v in self.vars[name]][:200]
        return words

    def command(self, text, depth=0):
        """The first word that must not be touched, or ''."""
        part, pipe, outer, tokens, i = [], [], [], split(heredocs(text)), 0
        while i <= len(tokens):
            kind, t = tokens[i] if i < len(tokens) else ("op", "\n")
            i += 1
            if kind == "word":
                part += self.fill(t)
            elif kind == "inner":                  # "$(...)" inside quotation marks
                hit = depth < 3 and self.command(t, depth + 1)
                if hit:
                    return hit
            elif re.search("[<>]", t):
                target = tokens[i][1] if i < len(tokens) and tokens[i][0] == "word" else ""
                i += bool(target)
                if ">" in t and not (t == ">&" and re.fullmatch(r"\d+|-", target)) and any(self.data(x) for x in self.fill(target) if x):
                    return target
            else:
                before, said = (part, pipe), pipe + part
                hit = "" if t == "$(" else self.part(part, pipe, depth)
                if hit:
                    return hit
                pipe, part = pipe + part if t in ("|", "|&") else [], []
                if t in ("(", "$("):
                    outer.append((self.cwd, dict(self.vars), before if t == "$(" else None))
                    part, pipe = ([], []) if t == "$(" else (part, pipe)
                elif t == ")" and outer:
                    self.cwd, self.vars, back = outer.pop()
                    if back is not None:           # $(...): what it prints are words of the command around it
                        part, pipe = back[0], back[1]
                        if part and re.fullmatch(r"\w+=", part[-1]):
                            self.vars[part.pop()[:-1]] = names(said)
                        else:
                            part = part + names(said) + ["$()"]
        return ""

    def part(self, w, pipe, depth):
        while w and w[0] in WORDS | {"export", "local", "readonly", "declare"}:
            w = w[1:]
        while w and re.match(r"\w+=", w[0]):
            name, value = w[0].split("=", 1)
            self.vars[name] = [value]; w = w[1:]
        if w[:1] == ["for"] and "in" in w:
            self.vars[w[1]] = w[w.index("in") + 1:]
            return ""
        given = []
        while w and os.path.basename(w[0]) in BEFORE:
            given = names(pipe) if os.path.basename(w[0]) == "xargs" else given
            k = next((n for n, x in enumerate(w) if n and os.path.basename(x) in KNOWN | BEFORE), None)
            w = w[k:] if k else []
        if not w:
            return ""
        verb, opts, args = os.path.basename(w[0]), [x for x in w[1:] if x.startswith("-")], [x for x in w[1:] if not x.startswith("-")]
        after = lambda *names: [w[n + 1] for n, x in enumerate(w[:-1]) if x in names]
        first = lambda words, folder=False: next((x for x in words if self.data(x, folder)), "")
        if verb == "popd" or verb == "cd" and "-" in w:
            self.cwd, self.old = self.old, self.cwd
        elif verb in ("cd", "pushd") and args:
            self.old, self.cwd = self.cwd, os.path.normpath(os.path.join(self.cwd, os.path.expanduser(args[0].replace("$HOME", "~"))))
        elif verb == "read":                                    # ... | while read x; do rm "$x"; done
            self.vars.update({x: names(pipe) for x in args})
        elif verb in ("unzip", "sort"):
            if verb == "unzip" and not any(re.match(r"-\w*[ltpzZ]", o) for o in opts):
                return first(after("-d") or ["."])
            return first(after("-o")) if verb == "sort" else ""
        elif verb == "git":
            at = after("-C") or ["."]
            if "clean" in args and not any(re.match(r"-\w*n|--dry-run", o) for o in opts):
                return first(at, folder=True)
            if "restore" in args or "checkout" in args and "--" in w:
                return first((os.path.join(at[0], x) for x in w[(w.index("--") if "--" in w else w.index("restore")) + 1:] if not x.startswith("-")), folder=True)
        elif verb in SHELLS | {"eval"} and depth < 3:
            return self.command(" ".join(args) if verb == "eval" else next((w[n + 1] for n, x in enumerate(w[:-1]) if re.fullmatch(r"-\w*c", x)), ""), depth + 1)
        elif verb == "find":
            stop = next((n for n, x in enumerate(w) if n and x.startswith("-")), len(w))
            does = [w[n + 1:next((k for k in range(n, len(w)) if w[k] in (";", "+")), len(w))] for n, x in enumerate(w) if x in ("-exec", "-execdir", "-ok")]
            if "-delete" in w or any(self.changes(x) for x in does):
                return self.found(w[1:stop] or ["."], after("-name", "-iname"))
        elif verb == "sed" and any(re.match(r"-\w*i|--in-place", o) for o in opts) or verb == "perl" and any(re.match(r"-i|-[pnlae0]+i", o) for o in opts):
            return first(args + given)
        elif verb == "dd":
            return first(x[3:] for x in args if x.startswith("of="))
        elif verb in ("curl", "wget"):
            to = after("-o", "--output", "--output-document", "--output-dir", "-P") + (after("-O") if verb == "wget" else []) + [o.split("=", 1)[1] for o in opts if re.match(r"--(output|output-document|output-dir|directory-prefix)=", o)]
            return first(to or (["."] if verb == "wget" or any(re.fullmatch(r"-\w*O\w*|--remote-name", o) for o in opts) else []))
        elif verb == "tar" and re.match(r"-?\w*x|--extract", (w[1:] + [""])[0]):
            return first(after("-C", "--directory") or ["."])
        elif verb in PACKERS and only_reads(opts):
            return ""                              # these only read
        elif verb in CHANGES:
            args = [x for x in args if x not in after("-r", "--reference")] if verb == "touch" else args
            deep = verb in ("rm", "mv") or any(re.match(r"-\w*[rR]|--recursive", o) for o in opts)
            return first(args + given, folder=deep)
        elif verb in INTO:
            if "--remove-source-files" in opts and first(args[:-1], folder=True):
                return first(args[:-1], folder=True)
            to = after("-t", "--target-directory") or (args[-1:] if len(args) + len(given) > 1 else [])
            return first(to, folder=verb == "rsync" and any(o.startswith("--delete") for o in opts))
        return ""


    def found(self, folders, patterns):
        """Can find reach registered data in these folders? With -name only when a registered file has such a name."""
        for f in folders:
            if self.data(f, folder=True):
                key = D.rel(os.path.realpath(os.path.join(self.cwd, os.path.expanduser(f))))
                inside = [x for x in self.listed if key == "." or x == key or x.startswith(key + os.sep)]
                store = self.data(f) or any(key == "." or t.startswith(key + os.sep) for t in self.tiers)
                if store or not patterns or any(fnmatch.fnmatch(part.lower(), n.lower()) for x in inside for part in x.split(os.sep) for n in patterns):
                    return f
        return ""

    @staticmethod
    def changes(w):
        """Does the command behind find -exec change its file?"""
        verb, opts = os.path.basename(w[0]) if w else "", [x for x in w[1:] if x.startswith("-")]
        if verb in SHELLS:
            return bool(set(re.findall(r"[\w-]+", " ".join(w[1:]))) & (CHANGES - PACKERS) or ">" in " ".join(w))
        return verb in CHANGES and not (verb in PACKERS and only_reads(opts)) or verb in ("sed", "perl") and any(re.match(r"-[pnlae0]*i|--in-place", o) for o in opts)


def main():
    d = _safe.payload()
    ti, g = d.get("tool_input") or {}, Guard(d.get("cwd") or os.getcwd())
    if d.get("tool_name") == "Bash":
        hit = g.command(str(ti.get("command", "")))
    else:
        p = str(ti.get("file_path") or ti.get("notebook_path") or "")
        hit = p if p and g.data(p) else ""
    if hit:
        _safe.deny(WHY.format(p=hit))


_safe.run(main)
