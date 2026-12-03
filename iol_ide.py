"""
IOL IDE - Integer-Oriented Language compiler and interpreter (Python, standard library only).

Run:  python iol_ide.py

Structure
  1. Lexical analysis ............ lex()          -> tokens, lexical errors, variable table, .tkn text
  2. Syntax + static semantics ... Parser         -> AST (recursive descent), syntax/semantic errors
  3. Execution ................... Interpreter    -> runtime evaluation + runtime type checking on BEG
  4. IDE (Tkinter) ............... IolIde         -> menus, editor, console, table of variables
"""
import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# ======================================================================
# 1. LEXICAL ANALYSIS
# ======================================================================
KEYWORDS = {"IOL", "LOI", "INT", "STR", "IS", "INTO", "BEG", "PRINT", "NEWLN",
            "ADD", "SUB", "MULT", "DIV", "MOD"}
OPS = {"ADD", "SUB", "MULT", "DIV", "MOD"}
STMT_START = {"INT", "STR", "INTO", "BEG", "PRINT", "NEWLN"}
TYPE_WORD = {"INT": "numerical", "STR": "string"}


class Token:
    __slots__ = ("name", "lexeme", "line")

    def __init__(self, name, lexeme, line):
        self.name, self.lexeme, self.line = name, lexeme, line


def classify(word):
    """Return the token name of a whitespace-delimited lexeme."""
    if word in KEYWORDS:                       # token name of a keyword is the keyword itself
        return word
    if re.fullmatch(r"[0-9]+", word):          # int -> digit { digit }
        return "INT_LIT"
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", word):   # var_name -> letter { letter | digit }
        return "IDENT"
    return "ERR_LEX"


def lex(source):
    """Scan the source. Returns (tokens, errors, variables, tkn_text)."""
    tokens, errors, tkn_lines = [], [], []
    for line_no, line in enumerate(source.splitlines(), start=1):
        names = []
        for word in line.split():              # spaces/tabs are the delimiters
            name = classify(word)
            tokens.append(Token(name, word, line_no))
            names.append(name)
            if name == "ERR_LEX":
                errors.append((line_no, f"Unknown word '{word}'"))
        tkn_lines.append(" ".join(names))

    variables, seen = [], set()               # table of variables (name, type)
    for i, tok in enumerate(tokens[:-1]):
        nxt = tokens[i + 1]
        if tok.name in ("INT", "STR") and nxt.name == "IDENT" and nxt.lexeme not in seen:
            seen.add(nxt.lexeme)
            variables.append((nxt.lexeme, tok.name))
    return tokens, errors, variables, "\n".join(tkn_lines) + "\n"


# ======================================================================
# 2. SYNTAX ANALYSIS + STATIC SEMANTICS (recursive descent)
#
#   program   -> IOL { statement } LOI
#   statement -> (INT | STR) IDENT [ IS expr ]
#              | INTO IDENT IS expr
#              | BEG IDENT
#              | PRINT expr
#              | NEWLN
#   expr      -> INT_LIT | IDENT | (ADD|SUB|MULT|DIV|MOD) expr expr      (prefix notation)
# ======================================================================
class SyntaxErr(Exception):
    def __init__(self, line, msg):
        super().__init__(msg)
        self.line, self.msg = line, msg


class Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0
        self.errors = []          # (line, kind, message)
        self.symbols = {}         # name -> 'INT' | 'STR'
        self.program = []         # list of statement nodes (AST)

    # ---- helpers -----------------------------------------------------
    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def last_line(self):
        return self.t[-1].line if self.t else 1

    def line_of(self, tok):
        return tok.line if tok else self.last_line()

    @staticmethod
    def found(tok):
        return "end of file" if tok is None else f"'{tok.lexeme}'"

    def expect(self, name, what):
        tok = self.peek()
        if tok is None or tok.name != name:
            raise SyntaxErr(self.line_of(tok), f"Expected {what} but found {self.found(tok)}")
        self.i += 1
        return tok

    def syntax(self, line, msg):
        self.errors.append((line, "Syntax", msg))

    def semantic(self, line, msg):
        self.errors.append((line, "Semantic", msg))

    def sync(self):
        """Panic-mode recovery: skip to the next statement start."""
        while True:
            tok = self.peek()
            if tok is None or tok.name in STMT_START or tok.name == "LOI":
                return
            self.i += 1

    # ---- program -----------------------------------------------------
    def parse(self):
        tok = self.peek()
        if tok is None or tok.name != "IOL":
            self.syntax(self.line_of(tok), f"Program must start with IOL but found {self.found(tok)}")
        else:
            self.i += 1

        while True:
            tok = self.peek()
            if tok is None:
                self.syntax(self.last_line(), "Program must end with LOI but end of file was reached")
                break
            if tok.name == "LOI":
                self.i += 1
                break
            try:
                self.program.append(self.statement())
            except SyntaxErr as e:
                self.syntax(e.line, e.msg)
                self.sync()

        extra = self.peek()
        if extra is not None:
            self.syntax(extra.line, f"Unexpected {self.found(extra)} after LOI; only whitespace may follow LOI")
        self.errors.sort(key=lambda e: e[0])
        return self.program

    # ---- statements --------------------------------------------------
    def statement(self):
        tok = self.peek()
        if tok.name in ("INT", "STR"):
            return self.definition()
        if tok.name == "INTO":
            return self.assignment()
        if tok.name == "BEG":
            self.i += 1
            ident = self.expect("IDENT", "a variable name after BEG")
            self.check_defined(ident)
            return ("beg", ident.lexeme, ident.line)
        if tok.name == "PRINT":
            self.i += 1
            node, _ = self.expr()
            return ("print", node, tok.line)
        if tok.name == "NEWLN":
            self.i += 1
            return ("newln", tok.line)
        raise SyntaxErr(tok.line, f"Unexpected '{tok.lexeme}': a statement must start with "
                                  "INT, STR, INTO, BEG, PRINT or NEWLN")

    def check_defined(self, ident):
        if ident.lexeme not in self.symbols:
            self.semantic(ident.line, f"Variable '{ident.lexeme}' is used before it is defined")
            return None
        return self.symbols[ident.lexeme]

    def definition(self):
        dtype_tok = self.peek()
        self.i += 1
        dtype = dtype_tok.name
        ident = self.expect("IDENT", f"a variable name after {dtype}")
        init = None
        nxt = self.peek()
        if nxt is not None and nxt.name == "IS":
            self.i += 1
            init, itype = self.expr()
            if itype and itype != dtype:
                self.semantic(ident.line, f"Incompatible types in the definition of '{ident.lexeme}': "
                                          f"a {dtype} variable cannot be given a {itype} value")
        if ident.lexeme in self.symbols:
            self.semantic(ident.line, f"Variable '{ident.lexeme}' is already defined")
        else:
            self.symbols[ident.lexeme] = dtype
        return ("def", dtype, ident.lexeme, init, ident.line)

    def assignment(self):
        into = self.peek()
        self.i += 1
        ident = self.expect("IDENT", "a variable name after INTO")
        vtype = self.check_defined(ident)
        self.expect("IS", "IS")
        node, etype = self.expr()
        if vtype and etype and vtype != etype:
            self.semantic(into.line, f"Incompatible types in assignment to '{ident.lexeme}': "
                                     f"expected a {TYPE_WORD[vtype]} value but the expression is {TYPE_WORD[etype]}")
        return ("assign", ident.lexeme, node, into.line)

    # ---- expressions -------------------------------------------------
    def expr(self):
        """Returns (node, type). type is None when it could not be determined."""
        tok = self.peek()
        if tok is None or not (tok.name in ("INT_LIT", "IDENT") or tok.name in OPS):
            raise SyntaxErr(self.line_of(tok), f"Expected an expression but found {self.found(tok)}")
        self.i += 1
        if tok.name == "INT_LIT":
            return ("int", int(tok.lexeme)), "INT"
        if tok.name == "IDENT":
            return ("var", tok.lexeme, tok.line), self.check_defined(tok)
        left, lt = self.expr()
        right, rt = self.expr()
        bad = [(n, t) for n, t in ((left, lt), (right, rt)) if t == "STR"]
        if bad:
            names = ", ".join(f"[{n[1]}]" if n[0] == "var" else "[expression]" for n, _ in bad)
            self.semantic(tok.line, f"Incompatible types found for the operation {tok.name}: expected two "
                                    f"numerical expressions but {'one given is' if len(bad) == 1 else 'both given are'} "
                                    f"not {names}")
        return ("op", tok.name, left, right, tok.line), "INT"


# ======================================================================
# 3. EXECUTION
# ======================================================================
class RuntimeErr(Exception):
    pass


class Interpreter:
    def __init__(self, program, types, write, ask):
        self.program, self.types = program, types
        self.write, self.ask = write, ask           # console output / BEG input callbacks
        self.env = {}

    def run(self):
        for stmt in self.program:
            kind = stmt[0]
            if kind == "def":
                _, dtype, name, init, _line = stmt
                self.env[name] = self.eval(init) if init is not None else (0 if dtype == "INT" else "")
            elif kind == "assign":
                self.env[stmt[1]] = self.eval(stmt[2])
            elif kind == "beg":
                self.read(stmt[1], stmt[2])
            elif kind == "print":
                self.write(str(self.eval(stmt[1])))
            elif kind == "newln":
                self.write("\n")

    def read(self, name, line):
        value = self.ask(name, self.types[name])
        if value is None:
            raise RuntimeErr(f"Line {line}: input for '{name}' was cancelled")
        if self.types[name] == "INT":                       # runtime type checking
            if not re.fullmatch(r"[0-9]+", value.strip()):
                raise RuntimeErr(f"Line {line}: type mismatch on BEG {name}: '{value}' is not a valid "
                                 f"integer for the INT variable '{name}'")
            value = int(value.strip())
        self.write(f"Input for {name}: {value}\n")
        self.env[name] = value

    def eval(self, e):
        kind = e[0]
        if kind == "int":
            return e[1]
        if kind == "var":
            return self.env[e[1]]
        _, op, left, right, line = e
        a, b = self.eval(left), self.eval(right)
        if op == "ADD":
            return a + b
        if op == "SUB":
            return a - b
        if op == "MULT":
            return a * b
        if b == 0:
            raise RuntimeErr(f"Line {line}: division by zero in {op}")
        q = abs(a) // abs(b)                    # C semantics: truncate toward zero
        q = q if (a >= 0) == (b >= 0) else -q
        return q if op == "DIV" else a - q * b  # MOD: sign follows the dividend, like C's %


# ======================================================================
# 4. IDE
# ======================================================================
DEFAULT_CODE = "IOL\n\n\nLOI\n"


class IolIde(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("IOL IDE - Integer-Oriented Language")
        self.geometry("1150x720")
        self.path = None
        self.dirty = False
        self.compiled = None            # (source_text, program, types) of the last successful compile
        self.var_rows = []
        self._build_menu()
        self._build_layout()
        self._new_buffer()

    # ---- layout ------------------------------------------------------
    def _build_menu(self):
        bar = tk.Menu(self)
        f = tk.Menu(bar, tearoff=0)
        f.add_command(label="New File", accelerator="Ctrl+N", command=self.new_file)
        f.add_command(label="Open File...", accelerator="Ctrl+O", command=self.open_file)
        f.add_command(label="Save", accelerator="Ctrl+S", command=self.save)
        f.add_command(label="Save As...", accelerator="Ctrl+Shift+S", command=self.save_as)
        f.add_separator()
        f.add_command(label="Exit", command=self.on_exit)
        bar.add_cascade(label="File", menu=f)

        b = tk.Menu(bar, tearoff=0)
        b.add_command(label="Compile Code", accelerator="F5", command=self.compile_code)
        b.add_command(label="Show Tokenized Code", accelerator="F6", command=self.show_tokens)
        bar.add_cascade(label="Compile", menu=b)

        r = tk.Menu(bar, tearoff=0)
        r.add_command(label="Execute Code", accelerator="F7", command=self.execute_code)
        bar.add_cascade(label="Run", menu=r)
        self.config(menu=bar)

        for seq, fn in (("<Control-n>", self.new_file), ("<Control-o>", self.open_file),
                        ("<Control-s>", self.save), ("<Control-S>", self.save_as),
                        ("<F5>", self.compile_code), ("<F6>", self.show_tokens),
                        ("<F7>", self.execute_code)):
            self.bind(seq, lambda e, fn=fn: (fn(), "break")[1])
        self.protocol("WM_DELETE_WINDOW", self.on_exit)

    def _build_layout(self):
        outer = ttk.PanedWindow(self, orient="horizontal")
        outer.pack(fill="both", expand=True)
        left = ttk.PanedWindow(outer, orient="vertical")
        outer.add(left, weight=3)

        # code editor (tab label = file name)
        self.notebook = ttk.Notebook(left)
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="untitled.iol")
        self.gutter = tk.Text(tab, width=4, padx=4, takefocus=0, state="disabled", bg="#eeeeee",
                              fg="#666666", font=("Consolas", 12), relief="flat", cursor="arrow")
        self.gutter.tag_configure("r", justify="right")
        self.vbar = ttk.Scrollbar(tab, orient="vertical")
        self.editor = tk.Text(tab, undo=True, wrap="none", font=("Consolas", 12),
                              yscrollcommand=self._on_scroll)
        self.vbar.config(command=self._yview)
        self.gutter.pack(side="left", fill="y")
        self.vbar.pack(side="right", fill="y")
        self.editor.pack(side="left", fill="both", expand=True)
        self.editor.bind("<<Modified>>", self._on_modified)
        left.add(self.notebook, weight=3)

        # console
        cf = ttk.LabelFrame(left, text="Console")
        self.console = tk.Text(cf, height=10, state="disabled", font=("Consolas", 11),
                               bg="#1e1e1e", fg="#e6e6e6", wrap="word")
        self.console.tag_configure("err", foreground="#ff6b6b")
        self.console.tag_configure("ok", foreground="#7ee787")
        cs = ttk.Scrollbar(cf, command=self.console.yview)
        self.console.config(yscrollcommand=cs.set)
        cs.pack(side="right", fill="y")
        self.console.pack(fill="both", expand=True)
        left.add(cf, weight=1)

        # table of variables
        rf = ttk.LabelFrame(outer, text="Table of Variables")
        self.table = ttk.Treeview(rf, columns=("name", "type", "value"), show="headings")
        for col, w in (("name", 110), ("type", 60), ("value", 120)):
            self.table.heading(col, text=col.capitalize())
            self.table.column(col, width=w, anchor="w")
        self.table.pack(fill="both", expand=True)
        outer.add(rf, weight=1)

    def _yview(self, *args):
        self.editor.yview(*args)
        self.gutter.yview(*args)

    def _on_scroll(self, first, last):
        self.vbar.set(first, last)
        self.gutter.yview_moveto(first)

    def _update_gutter(self):
        n = int(self.editor.index("end-1c").split(".")[0])
        self.gutter.config(state="normal")
        self.gutter.delete("1.0", "end")
        self.gutter.insert("1.0", "\n".join(str(i) for i in range(1, n + 1)), "r")
        self.gutter.config(state="disabled")
        self.gutter.yview_moveto(self.editor.yview()[0])

    def _on_modified(self, _event=None):
        if self.editor.edit_modified():
            self.dirty = True
            self.compiled = None
            self._refresh_tab()
            self._update_gutter()
            self.editor.edit_modified(False)

    def _refresh_tab(self):
        name = os.path.basename(self.path) if self.path else "untitled.iol"
        self.notebook.tab(0, text=name + (" *" if self.dirty else ""))

    # ---- console / table helpers ---------------------------------------
    def log(self, text, tag=None):
        self.console.config(state="normal")
        self.console.insert("end", text, tag)
        self.console.see("end")
        self.console.config(state="disabled")
        self.update_idletasks()

    def clear_console(self):
        self.console.config(state="normal")
        self.console.delete("1.0", "end")
        self.console.config(state="disabled")

    def set_variables(self, rows, values=None):
        self.var_rows = rows
        self.table.delete(*self.table.get_children())
        for name, vtype in rows:
            shown = "" if not values or name not in values else values[name]
            self.table.insert("", "end", values=(name, vtype, shown))

    # ---- file operations -----------------------------------------------
    def _new_buffer(self, text=DEFAULT_CODE, path=None):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.edit_reset()
        self.path = path
        self.compiled = None
        self.set_variables([])
        self._update_gutter()
        self.dirty = False
        self.editor.edit_modified(False)
        self._refresh_tab()

    def _confirm_discard(self):
        if not self.dirty:
            return True
        ans = messagebox.askyesnocancel("Unsaved changes", "Save changes to the current file first?")
        if ans is None:
            return False
        return self.save() if ans else True

    def new_file(self):
        if self._confirm_discard():
            self._new_buffer()
            self.clear_console()

    def open_file(self):
        if not self._confirm_discard():
            return
        path = filedialog.askopenfilename(filetypes=[("IOL source", "*.iol"), ("All files", "*.*")])
        if path:
            with open(path, "r", encoding="utf-8") as fh:
                self._new_buffer(fh.read(), path)
            self.clear_console()

    def save(self):
        return self._write(self.path) if self.path else self.save_as()

    def save_as(self):
        initial = os.path.basename(self.path) if self.path else "untitled.iol"
        path = filedialog.asksaveasfilename(defaultextension=".iol", initialfile=initial,
                                            filetypes=[("IOL source", "*.iol")])
        return self._write(path) if path else False

    def _write(self, path):
        if not path.lower().endswith(".iol"):
            path += ".iol"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.editor.get("1.0", "end-1c"))
        self.path, self.dirty = path, False
        self._refresh_tab()
        return True

    def on_exit(self):
        if self._confirm_discard():
            self.destroy()

    # ---- compile -------------------------------------------------------
    def compile_code(self):
        if not self.save():
            return False
        src = self.editor.get("1.0", "end-1c")
        name = os.path.basename(self.path)
        self.clear_console()
        self.compiled = None
        self.log(f"Compiling {name}...\n\n")

        # Lexical analysis
        tokens, lex_errors, variables, tkn_text = lex(src)
        self.set_variables(variables)
        tkn_path = os.path.splitext(self.path)[0] + ".tkn"
        with open(tkn_path, "w", encoding="utf-8") as fh:
            fh.write(tkn_text)
        if lex_errors:
            self.log("LEXICAL ERRORS FOUND:\n", "err")
            for line, msg in lex_errors:
                self.log(f"  Line {line}: {msg}\n", "err")
            self.log(f"\nCompilation failed: {len(lex_errors)} lexical error(s).\n", "err")
            return False
        self.log(f"Lexical analysis successful. Token stream saved to {os.path.basename(tkn_path)}\n", "ok")

        # Syntax analysis and static semantics
        parser = Parser(tokens)
        program = parser.parse()
        if parser.errors:
            self.log("\nSYNTAX / SEMANTIC ERRORS FOUND:\n", "err")
            for line, kind, msg in parser.errors:
                self.log(f"  Line {line} [{kind}]: {msg}\n", "err")
            self.log(f"\nCompilation failed: {len(parser.errors)} error(s).\n", "err")
            return False
        self.log("Syntax and static semantics analysis successful.\n", "ok")
        self.log(f"\n{name} compiled with no errors found.\n", "ok")
        self.compiled = (src, program, dict(parser.symbols))
        return True

    def show_tokens(self):
        src = self.editor.get("1.0", "end-1c")
        _, errors, _, tkn_text = lex(src)
        win = tk.Toplevel(self)
        win.title("Tokenized Code")
        win.geometry("560x420")
        box = tk.Text(win, font=("Consolas", 11), wrap="none")
        box.pack(fill="both", expand=True)
        box.insert("1.0", tkn_text)
        if errors:
            box.insert("end", "\nLexical errors:\n" + "\n".join(f"  Line {l}: {m}" for l, m in errors))
        box.config(state="disabled")

    # ---- execute -------------------------------------------------------
    def execute_code(self):
        src = self.editor.get("1.0", "end-1c")
        if self.dirty or self.compiled is None or self.compiled[0] != src:
            self.log("\nCannot execute: compile the current source code successfully first (F5).\n", "err")
            return
        _, program, types = self.compiled
        stem = os.path.splitext(os.path.basename(self.path))[0]
        self.log(f"Program {stem} will now be executed...\n\nIOL Execution:\n\n")

        def ask(name, vtype):
            return simpledialog.askstring(f"Input for {name}", f"Enter a value for {name} ({vtype}):",
                                          parent=self)

        interp = Interpreter(program, types, self.log, ask)
        try:
            interp.run()
            self.log("\n\nProgram terminated successfully...\n", "ok")
        except RuntimeErr as e:
            self.log(f"\n\nRUNTIME ERROR: {e}\nProgram terminated with an error...\n", "err")
        self.set_variables(self.var_rows, interp.env)


if __name__ == "__main__":
    IolIde().mainloop()
