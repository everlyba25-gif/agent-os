#!/usr/bin/env python3
"""Deterministic LaTeX math normalization and PDF math degradation detection.

Cleanly converts Unicode Mathematical Alphanumerics (U+1D400..U+1D7FF) and common
math symbols into ASCII LaTeX, fixes Pandoc-breaking constructs inside `$...$` and
`$$...$$` (such as `\\<`, `\\>`, `\\vphantom{...}`, nested `\\(`, or stray `\\var`),
and wraps remaining inline Unicode math runs outside math delimiters into `$...$`.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List, Match, Tuple

# Mathematical Bold / Italic / Bold-Italic / Script / Fraktur / Double-struck / Sans / Monospace ranges
_MATH_BOLD_UPPER = (0x1D400, 0x1D419, "A")
_MATH_BOLD_LOWER = (0x1D41A, 0x1D433, "a")
_MATH_ITALIC_UPPER = (0x1D434, 0x1D44D, "A")
_MATH_ITALIC_LOWER = (0x1D44E, 0x1D467, "a")
_MATH_BOLD_ITALIC_UPPER = (0x1D468, 0x1D481, "A")
_MATH_BOLD_ITALIC_LOWER = (0x1D482, 0x1D49B, "a")
_MATH_SANS_UPPER = (0x1D5A0, 0x1D5B9, "A")
_MATH_SANS_LOWER = (0x1D5BA, 0x1D5D3, "a")
_MATH_SANS_BOLD_UPPER = (0x1D5D4, 0x1D5ED, "A")
_MATH_SANS_BOLD_LOWER = (0x1D5EE, 0x1D607, "a")
_MATH_SANS_ITALIC_UPPER = (0x1D608, 0x1D621, "A")
_MATH_SANS_ITALIC_LOWER = (0x1D622, 0x1D63B, "a")
_MATH_BOLD_DIGITS = (0x1D7CE, 0x1D7D7, "0")
_MATH_SANS_BOLD_DIGITS = (0x1D7EC, 0x1D7F5, "0")
_MATH_MONO_DIGITS = (0x1D7F6, 0x1D7FF, "0")

_SPECIAL_CHARS: Dict[str, str] = {
    "\u210E": "h",  # Planck constant h
    "\u211D": r"\mathbb{R}",
    "\u2124": r"\mathbb{Z}",
    "\u2115": r"\mathbb{N}",
    "\u2102": r"\mathbb{C}",
    "\u211A": r"\mathbb{Q}",
    "\U0001D53C": r"\mathbb{E}",
    "\U0001D54D": r"\mathbb{V}",
    "\u2119": r"\mathbb{P}",
    "\U0001D540": r"\mathbb{I}",
    "\U0001D54F": r"\mathbb{X}",
    # Greek uppercase (math italic/bold -> LaTeX)
    "\U0001D6A8": r"\mathbf{A}", "\U0001D6A9": r"\mathbf{B}", "\U0001D6AA": r"\mathbf{\Gamma}",
    "\U0001D6AB": r"\mathbf{\Delta}", "\U0001D6AE": r"\mathbf{H}", "\U0001D6AF": r"\mathbf{\Theta}",
    "\U0001D6B0": r"\mathbf{I}", "\U0001D6B1": r"\mathbf{K}", "\U0001D6B2": r"\mathbf{\Lambda}",
    "\U0001D6B3": r"\mathbf{M}", "\U0001D6B4": r"\mathbf{N}", "\U0001D6B5": r"\mathbf{\Xi}",
    "\U0001D6B7": r"\mathbf{\Pi}", "\U0001D6B9": r"\mathbf{\Sigma}", "\U0001D6BA": r"\mathbf{T}",
    "\U0001D6BC": r"\mathbf{\Phi}", "\U0001D6BE": r"\mathbf{\Psi}", "\U0001D6C0": r"\mathbf{\Omega}",
    # Bold Greek lowercase
    "\U0001D6C2": r"\boldsymbol{\alpha}", "\U0001D6C3": r"\boldsymbol{\beta}",
    "\U0001D6C4": r"\boldsymbol{\gamma}", "\U0001D6C5": r"\boldsymbol{\delta}",
    "\U0001D6C6": r"\boldsymbol{\varepsilon}", "\U0001D6C7": r"\boldsymbol{\zeta}",
    "\U0001D6C8": r"\boldsymbol{\eta}", "\U0001D6C9": r"\boldsymbol{\theta}",
    "\U0001D6CB": r"\boldsymbol{\kappa}", "\U0001D6CC": r"\boldsymbol{\lambda}",
    "\U0001D6CD": r"\boldsymbol{\mu}", "\U0001D6CE": r"\boldsymbol{\nu}",
    "\U0001D6CF": r"\boldsymbol{\xi}", "\U0001D6D1": r"\boldsymbol{\pi}",
    "\U0001D6D2": r"\boldsymbol{\rho}", "\U0001D6D3": r"\boldsymbol{\varsigma}",
    "\U0001D6D4": r"\boldsymbol{\sigma}", "\U0001D6D5": r"\boldsymbol{\tau}",
    "\U0001D6D7": r"\boldsymbol{\varphi}", "\U0001D6D8": r"\boldsymbol{\chi}",
    "\U0001D6D9": r"\boldsymbol{\psi}", "\U0001D6DA": r"\boldsymbol{\omega}",
    # Italic Greek uppercase
    "\U0001D6E2": "A", "\U0001D6E3": "B", "\U0001D6E4": r"\Gamma", "\U0001D6E5": r"\Delta",
    "\U0001D6E9": r"\Theta", "\U0001D6EC": r"\Lambda", "\U0001D6EF": r"\Xi",
    "\U0001D6F1": r"\Pi", "\U0001D6F4": r"\Sigma", "\U0001D6F7": r"\Phi",
    "\U0001D6F9": r"\Psi", "\U0001D6FA": r"\Omega",
    # Italic Greek lowercase
    "\U0001D6FC": r"\alpha", "\U0001D6FD": r"\beta", "\U0001D6FE": r"\gamma",
    "\U0001D6FF": r"\delta", "\U0001D700": r"\varepsilon", "\U0001D701": r"\zeta",
    "\U0001D702": r"\eta", "\U0001D703": r"\theta", "\U0001D704": r"\iota",
    "\U0001D705": r"\kappa", "\U0001D706": r"\lambda", "\U0001D707": r"\mu",
    "\U0001D708": r"\nu", "\U0001D709": r"\xi", "\U0001D70B": r"\pi",
    "\U0001D70C": r"\rho", "\U0001D70D": r"\varsigma", "\U0001D70E": r"\sigma",
    "\U0001D70F": r"\tau", "\U0001D710": r"\upsilon", "\U0001D711": r"\varphi",
    "\U0001D712": r"\chi", "\U0001D713": r"\psi", "\U0001D714": r"\omega",
    "\U0001D716": r"\varepsilon", "\U0001D717": r"\vartheta", "\U0001D719": r"\phi",
    # Bold-Italic Greek lowercase
    "\U0001D736": r"\boldsymbol{\alpha}", "\U0001D737": r"\boldsymbol{\beta}",
    "\U0001D73D": r"\boldsymbol{\theta}", "\U0001D740": r"\boldsymbol{\lambda}",
    "\U0001D741": r"\boldsymbol{\mu}", "\U0001D747": r"\boldsymbol{\varsigma}",
    "\U0001D748": r"\boldsymbol{\sigma}", "\U0001D74B": r"\boldsymbol{\varphi}",
    # Common Greek literals
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta",
    "ε": r"\varepsilon", "ζ": r"\zeta", "η": r"\eta", "θ": r"\theta",
    "κ": r"\kappa", "λ": r"\lambda", "μ": r"\mu", "ν": r"\nu",
    "ξ": r"\xi", "π": r"\pi", "ρ": r"\rho", "ς": r"\varsigma",
    "σ": r"\sigma", "τ": r"\tau", "φ": r"\varphi", "χ": r"\chi",
    "ψ": r"\psi", "ω": r"\omega",
    "Γ": r"\Gamma", "Δ": r"\Delta", "Θ": r"\Theta", "Λ": r"\Lambda",
    "Ξ": r"\Xi", "Π": r"\Pi", "Σ": r"\Sigma", "Φ": r"\Phi",
    "Ψ": r"\Psi", "Ω": r"\Omega",
    # Operators & symbols
    "∂": r"\partial", "\U0001D715": r"\partial", "\U0001D6DB": r"\boldsymbol{\partial}",
    "∇": r"\nabla", "\U0001D6C1": r"\boldsymbol{\nabla}",
    "⋅": r"\cdot", "×": r"\times", "÷": r"\div", "±": r"\pm", "∓": r"\mp",
    "≤": r"\le", "≥": r"\ge", "≠": r"\ne", "≈": r"\approx", "≡": r"\equiv",
    "←": r"\leftarrow", "→": r"\to", "↦": r"\mapsto", "⇒": r"\Rightarrow", "⇔": r"\Leftrightarrow",
    "∈": r"\in", "∉": r"\notin", "⊂": r"\subset", "⊆": r"\subseteq",
    "∪": r"\cup", "∩": r"\cap", "∀": r"\forall", "∃": r"\exists",
    "∞": r"\infty", "∫": r"\int", "∑": r"\sum", "∏": r"\prod",
    "√": r"\sqrt", "⋯": r"\cdots", "…": r"\dots", "⋱": r"\ddots", "⋮": r"\vdots",
    "−": "-", "–": "-", "‖": r"\|", "⟨": r"\langle", "⟩": r"\rangle",
    "′": "'", "∘": r"\circ", "⊗": r"\otimes", "⊕": r"\oplus", "⊥": r"\perp",
    "∗": "*", "¬": r"\neg", "∧": r"\land", "∨": r"\lor",
}

_COMBINING_DECORATORS: Dict[str, str] = {
    "\u0302": r"\hat",
    "\u0303": r"\tilde",
    "\u0304": r"\bar",
    "\u0307": r"\dot",
    "\u0308": r"\ddot",
    "\u20D7": r"\vec",
}

_SUPERSCRIPT_CHARS: Dict[str, str] = {
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
    "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "-", "ᵀ": "T", "ⁿ": "n", "ⁱ": "i",
}
_SUBSCRIPT_CHARS: Dict[str, str] = {
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
    "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
    "ᵢ": "i", "ⱼ": "j", "ₖ": "k", "ₙ": "n",
}

_UNICODE_MATH_CHAR_RE = re.compile(
    r"[\U0001D400-\U0001D7FF\u210E\u2115\u2119\u211A\u211D\u2124"
    r"∀∃∈∉⊂⊆∪∩≤≥≠≈≡∞∫∑∏√∂∇←→↦⇒⇔‖⟨⟩⋅×]"
)


def _map_single_math_char(ch: str) -> str:
    if ch in _SPECIAL_CHARS:
        return _SPECIAL_CHARS[ch]
    cp = ord(ch)
    for start, end, base in (_MATH_BOLD_UPPER, _MATH_BOLD_LOWER, _MATH_SANS_BOLD_UPPER, _MATH_SANS_BOLD_LOWER):
        if start <= cp <= end:
            return rf"\mathbf{{{chr(ord(base) + (cp - start))}}}"
    for start, end, base in (
        _MATH_ITALIC_UPPER,
        _MATH_ITALIC_LOWER,
        _MATH_BOLD_ITALIC_UPPER,
        _MATH_BOLD_ITALIC_LOWER,
        _MATH_SANS_UPPER,
        _MATH_SANS_LOWER,
        _MATH_SANS_ITALIC_UPPER,
        _MATH_SANS_ITALIC_LOWER,
    ):
        if start <= cp <= end:
            return chr(ord(base) + (cp - start))
    for start, end, base in (_MATH_BOLD_DIGITS, _MATH_SANS_BOLD_DIGITS, _MATH_MONO_DIGITS):
        if start <= cp <= end:
            digit = chr(ord(base) + (cp - start))
            if start in (_MATH_BOLD_DIGITS[0], _MATH_SANS_BOLD_DIGITS[0]):
                return rf"\mathbf{{{digit}}}"
            return digit
    return ch


def _join_latex_tokens(tokens: List[str]) -> str:
    out: List[str] = []
    for tok in tokens:
        if not tok:
            continue
        if out:
            prev = out[-1]
            # Avoid concatenating `\alpha` + `x` into `\alphax`
            if re.search(r"\\[A-Za-z]+$", prev) and tok[0].isalpha():
                out.append(" ")
        out.append(tok)
    return "".join(out)


def unicode_math_to_ascii_latex(expr: str) -> str:
    """Convert Unicode mathematical alphanumerics, operators, and combining hats to LaTeX."""
    if not expr:
        return expr

    tokens: List[str] = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]

        # Handle combining prefix decorator e.g. `\u0302A` or base followed by combining char
        if ch in _COMBINING_DECORATORS and i + 1 < n:
            macro = _COMBINING_DECORATORS[ch]
            nxt = _map_single_math_char(expr[i + 1])
            tokens.append(f"{macro}{{{nxt}}}")
            i += 2
            continue

        if i + 1 < n and expr[i + 1] in _COMBINING_DECORATORS:
            macro = _COMBINING_DECORATORS[expr[i + 1]]
            base = _map_single_math_char(ch)
            tokens.append(f"{macro}{{{base}}}")
            i += 2
            continue

        if ch in _SUPERSCRIPT_CHARS:
            sup_buf = []
            while i < n and expr[i] in _SUPERSCRIPT_CHARS:
                sup_buf.append(_SUPERSCRIPT_CHARS[expr[i]])
                i += 1
            sup_str = "".join(sup_buf)
            tokens.append(f"^{sup_str}" if len(sup_str) == 1 else f"^{{{sup_str}}}")
            continue

        if ch in _SUBSCRIPT_CHARS:
            sub_buf = []
            while i < n and expr[i] in _SUBSCRIPT_CHARS:
                sub_buf.append(_SUBSCRIPT_CHARS[expr[i]])
                i += 1
            sub_str = "".join(sub_buf)
            tokens.append(f"_{sub_str}" if len(sub_str) == 1 else f"_{{{sub_str}}}")
            continue

        tokens.append(_map_single_math_char(ch))
        i += 1

    return _join_latex_tokens(tokens)


def sanitize_tex_math(tex: str) -> str:
    """Fix common Pandoc-incompatible or LLM-corrupted TeX constructs inside $...$ / $$...$$."""
    if not tex:
        return tex

    out = tex
    # Convert escaped comparisons placed inside math delimiters
    out = out.replace(r"\<", "<").replace(r"\>", ">")
    # Remove \vphantom{...} (Pandoc texmath raises unexpected control sequence \vphantom)
    out = re.sub(r"\\vphantom\s*\{[^{}]*\}", "", out)
    # Remove invalid \( or \) accidentally nested inside $...$ / $$...$$
    out = out.replace(r"\(", "(").replace(r"\)", ")")
    # Replace invalid \var(...) macro if left inside TeX
    out = re.sub(r"\\var\b", r"\\varsigma", out)
    # Convert any leftover Unicode math chars inside $...$
    out = unicode_math_to_ascii_latex(out)
    return out


# Inline math-run matcher outside $...$ / code / links: finds tokens containing >=1 Unicode math symbol
_MATH_TOKEN = (
    r"(?:[\U0001D400-\U0001D7FF\u210E\u2115\u2119\u211A\u211D\u2124"
    r"∀∃∈∉⊂⊆∪∩≤≥≠≈≡∞∫∑∏√∂∇←→↦⇒⇔‖⟨⟩⋅×−′̂]"
    r"|[α-ωΑ-Ω](?=[0-9A-Za-z_^\(\)\[\]=<>+\-*/⋅×≤≥≠≈]|$))"
)
_MATH_FUNC = r"(?:tanh|sinh|cosh|sin|cos|tan|exp|log|ln|softmax|diag|argmax|argmin|max|min|det|dim|tr)"
_MATH_VAR = r"[A-Za-z](?![^\W\d_])"
_MATH_CONT = (
    rf"(?:"
    rf"(?:[ \t]*(?:=|\<|\>|\\<|\\>|\+|\-|\*|/|⋅|×|≤|≥|≠|≈|≡|∈|∉|⊂|⊆|∪|∩|←|→|↦|⇒|⇔|[_\^\|])[ \t]*(?:{_MATH_TOKEN}|{_MATH_FUNC}|-?\d+(?:\.\d+)?|{_MATH_VAR})?)"
    rf"|(?:[ \t]*[\(\)\[\]])"
    rf"|(?:[ \t]*,[ \t]*(?:{_MATH_TOKEN}|-?\d+(?:\.\d+)?|{_MATH_VAR}))"
    rf"|(?:[ \t]+(?:{_MATH_TOKEN}|{_MATH_FUNC}|-?\d+(?:\.\d+)?))"
    rf"|{_MATH_TOKEN}"
    rf"|\d+(?:\.\d+)?"
    rf"|'(?![^\W\d_])"
    rf")"
)
_OUTSIDE_MATH_RUN_RE = re.compile(
    rf"(?<![^\W\d_\\])"
    rf"(?:(?:-?\d+(?:\.\d+)?|{_MATH_FUNC}|{_MATH_VAR}|\\(?:<|>)|\|)[ \t]*(?:[=<>≤≥≠≈+\-*/⋅×∈←→↦]|\\<|\\>)[ \t]*)?"
    rf"(?:{_MATH_FUNC}[ \t]*\(?[ \t]*)?"
    rf"{_MATH_TOKEN}"
    rf"{_MATH_CONT}*"
)


def _should_wrap_math_run(raw: str) -> bool:
    s = raw.strip()
    if not s:
        return False
    # Do not wrap pure punctuation or standalone long non-math words
    return bool(_UNICODE_MATH_CHAR_RE.search(s))


def _format_outside_run(m: Match[str]) -> str:
    raw = m.group(0)
    lead_ws = raw[: len(raw) - len(raw.lstrip())]
    trail_ws = raw[len(raw.rstrip()) :]
    core = raw.strip()

    # Keep trailing sentence punctuation outside math delimiters
    end_punct = ""
    while core and core[-1] in ".,;:":
        end_punct = core[-1] + end_punct
        core = core[:-1].rstrip()

    if not _should_wrap_math_run(core):
        return raw

    core = core.replace(r"\<", "<").replace(r"\>", ">")
    latex = unicode_math_to_ascii_latex(core).strip()
    latex = re.sub(r"\b(tanh|sinh|cosh|sin|cos|tan|exp|log|ln|softmax|diag|argmax|argmin|max|min|det|dim)\b", r"\\\1", latex)
    latex = re.sub(r"\s{2,}", " ", latex)
    return f"{lead_ws}${latex}${end_punct}{trail_ws}"


def _wrap_outside_unicode_math(segment: str) -> str:
    if not _UNICODE_MATH_CHAR_RE.search(segment):
        return segment
    # Protect Markdown links/images, HTML tags, and inline code spans while wrapping outside text
    protected_re = re.compile(r"(`[^`\n]+`|!\[[^\]]*\]\([^)]*\)|\[[^\]]*\]\([^)]*\)|<[^>]+>)")
    parts = protected_re.split(segment)
    for idx in range(0, len(parts), 2):
        if parts[idx]:
            parts[idx] = _OUTSIDE_MATH_RUN_RE.sub(_format_outside_run, parts[idx])
    return "".join(parts)


_CODE_FENCE_OR_MATH_RE = re.compile(
    r"(```[\s\S]*?```|~~~[\s\S]*?~~~|\$\$[\s\S]*?\$\$|(?<!\\)\$(?!\$)(?:\\.|[^$\\\n])+(?<!\\)\$(?!\$))"
)


def normalize_latex_math(md_text: str) -> str:
    """Normalize existing $...$/$$...$$ blocks and convert outside Unicode math runs into LaTeX."""
    if not md_text:
        return md_text

    tokens = _CODE_FENCE_OR_MATH_RE.split(md_text)
    out: List[str] = []
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("```") or tok.startswith("~~~"):
            out.append(tok)
        elif tok.startswith("$$") and tok.endswith("$$") and len(tok) >= 4:
            inner = sanitize_tex_math(tok[2:-2])
            out.append(f"$${inner}$$")
        elif tok.startswith("$") and tok.endswith("$") and len(tok) >= 2:
            inner = sanitize_tex_math(tok[1:-1])
            out.append(f"${inner}$")
        else:
            out.append(_wrap_outside_unicode_math(tok))
    return "".join(out)


def detect_calibre_math_degradation(md_text: str) -> Dict[str, Any]:
    """Detect whether a converted Markdown document suffers from Calibre-mangled PDF math."""
    outside = _CODE_FENCE_OR_MATH_RE.sub(" ", md_text or "")
    unicode_math_count = len(_UNICODE_MATH_CHAR_RE.findall(outside))
    latex_inline_count = len(re.findall(r"(?<!\$)\$(?!\$)(?:\\.|[^$\\\n])+(?<!\\)\$(?!\$)", md_text or ""))
    latex_display_count = len(re.findall(r"\$\$[\s\S]*?\$\$", md_text or ""))
    empty_matrix_brackets = len(re.findall(r"\\\[\s*\\\]", md_text or ""))
    degraded = (unicode_math_count >= 25 or empty_matrix_brackets >= 3) and (latex_inline_count + latex_display_count < 10)
    return {
        "degraded": degraded,
        "unicode_math_chars": unicode_math_count,
        "empty_matrix_brackets": empty_matrix_brackets,
        "latex_formulas": latex_inline_count + latex_display_count,
    }


def has_unconverted_math_issues(md_text: str) -> bool:
    """Return True if chunk has Unicode math outside delimiters, empty matrix brackets, or broken TeX."""
    outside = _CODE_FENCE_OR_MATH_RE.sub(" ", md_text or "")
    if _UNICODE_MATH_CHAR_RE.search(outside):
        return True
    if re.search(r"\\\[\s*\\\]", md_text or ""):
        return True
    if re.search(r"\\var\b|\\vphantom|\\\(\\mathbf", md_text or ""):
        return True
    # Check \< or \> inside $...$ / $$...$$
    for m in re.finditer(r"\$\$[\s\S]*?\$\$|(?<!\\)\$(?!\$)(?:\\.|[^$\\\n])+(?<!\\)\$(?!\$)", md_text or ""):
        if r"\<" in m.group(0) or r"\>" in m.group(0):
            return True
    return False
