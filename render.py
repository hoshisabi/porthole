"""Markdown to HTML for porthole's /view/ pages. Standard library only.

Covers what relay files use: headings, paragraphs, lists (nested by indent),
block quotes, fenced code, pipe tables, rules, and inline code, emphasis,
links and images. All text is HTML-escaped; raw HTML in a file shows as text.

URLs go through two callbacks from the caller, so the caller decides what a
file may point at: `image(src)` and `link(href)` return a URL to use, or None
to drop it (an image then shows its alt text, a link shows its text).
"""

import html
import re

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
RULE = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
ITEM = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$")
QUOTE = re.compile(r"^\s{0,3}>\s?(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")

INLINE = re.compile(
    r"(?P<code>`+)(?P<codebody>.+?)(?P=code)"
    r"|!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
    r"|\[(?P<text>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<href>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
    r"|<(?P<auto>https?://[^>\s]+)>"
    r"|(?P<bare>https?://[^\s<>()]+[^\s<>().,;:!?'\"])"
)
STRONG = re.compile(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1")
EM = re.compile(r"(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?![\w*])|(?<![\w_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![\w_])")
STRIKE = re.compile(r"~~(?=\S)(.+?)(?<=\S)~~")


def esc(s):
    return html.escape(s, quote=True)


class Renderer:
    def __init__(self, image=None, link=None):
        self.image = image or (lambda src: None)
        self.link = link or (lambda href: None)

    # ---- inline ----------------------------------------------------------

    def text(self, s):
        s = esc(s)
        s = STRONG.sub(lambda m: f"<strong>{m.group(2)}</strong>", s)
        s = EM.sub(lambda m: f"<em>{m.group(1) or m.group(2)}</em>", s)
        return STRIKE.sub(lambda m: f"<del>{m.group(1)}</del>", s)

    def inline(self, s):
        out, pos = [], 0
        for m in INLINE.finditer(s):
            out.append(self.text(s[pos:m.start()]))
            pos = m.end()
            if m.group("code"):
                out.append(f"<code>{esc(m.group('codebody').strip())}</code>")
            elif m.group("src") is not None:
                url = self.image(m.group("src"))
                alt = m.group("alt")
                out.append(f'<img src="{esc(url)}" alt="{esc(alt)}">' if url
                           else f'<span class="missing">[image: {esc(alt or m.group("src"))}]</span>')
            elif m.group("href") is not None:
                url = self.link(m.group("href"))
                inner = self.inline(m.group("text"))
                out.append(f'<a href="{esc(url)}">{inner}</a>' if url else inner)
            else:
                url = m.group("auto") or m.group("bare")
                out.append(f'<a href="{esc(url)}">{esc(url)}</a>')
        out.append(self.text(s[pos:]))
        return "".join(out)

    # ---- blocks ----------------------------------------------------------

    def render(self, text):
        return "\n".join(self.blocks(text.replace("\r\n", "\n").replace("\t", "    ").split("\n")))

    def starts_block(self, lines, i):
        line = lines[i]
        return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line) or QUOTE.match(line)
                    or ITEM.match(line) or self.is_table(lines, i))

    @staticmethod
    def is_table(lines, i):
        return "|" in lines[i] and i + 1 < len(lines) and "-" in lines[i + 1] and bool(TABLE_SEP.match(lines[i + 1]))

    def blocks(self, lines):
        out, i, n = [], 0, len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
            elif m := FENCE.match(line):
                mark, body = m.group(1), []
                i += 1
                while i < n and not lines[i].strip().startswith(mark):
                    body.append(lines[i])
                    i += 1
                i += 1
                out.append(f"<pre><code>{esc(chr(10).join(body))}</code></pre>")
            elif m := HEADING.match(line):
                level = len(m.group(1))
                out.append(f"<h{level}>{self.inline(m.group(2))}</h{level}>")
                i += 1
            elif RULE.match(line):
                out.append("<hr>")
                i += 1
            elif QUOTE.match(line):
                body = []
                while i < n and lines[i].strip() and ((q := QUOTE.match(lines[i])) or not self.starts_block(lines, i)):
                    body.append(q.group(1) if q else lines[i])
                    i += 1
                out.append(f"<blockquote>{self.render(chr(10).join(body))}</blockquote>")
            elif ITEM.match(line):
                i = self.list_block(lines, i, out)
            elif self.is_table(lines, i):
                i = self.table(lines, i, out)
            else:
                para = []
                while i < n and lines[i].strip() and (not para or not self.starts_block(lines, i)):
                    para.append(lines[i].strip())
                    i += 1
                out.append(f"<p>{self.inline(' '.join(para))}</p>")
        return out

    def list_block(self, lines, i, out):
        first = ITEM.match(lines[i])
        indent = len(first.group(1))
        ordered = first.group(2)[0].isdigit()
        tag = "ol" if ordered else "ul"
        start = int(first.group(2)[:-1]) if ordered else 1
        items, loose, n = [], False, len(lines)
        while i < n:
            m = ITEM.match(lines[i])
            if not m or len(m.group(1)) != indent or m.group(2)[0].isdigit() != ordered:
                break
            body = [m.group(3)]
            cont = indent + len(m.group(2)) + 1
            i += 1
            while i < n:
                line = lines[i]
                if not line.strip():
                    # A blank line ends the item unless indented content follows.
                    if i + 1 < n and lines[i + 1].strip() and len(lines[i + 1]) - len(lines[i + 1].lstrip()) > indent:
                        body.append("")
                        loose = loose or not ITEM.match(lines[i + 1])
                        i += 1
                        continue
                    break
                lead = len(line) - len(line.lstrip())
                if lead > indent:
                    body.append(line[min(lead, cont):])
                elif ITEM.match(line) or self.starts_block(lines, i):
                    break
                else:
                    body.append(line.strip())  # lazy continuation
                i += 1
            items.append(body)
            if i < n and not lines[i].strip() and i + 1 < n and (m2 := ITEM.match(lines[i + 1])) \
                    and len(m2.group(1)) == indent and m2.group(2)[0].isdigit() == ordered:
                loose = True
                i += 1
        html_items = []
        for body in items:
            inner = self.blocks(body)
            if not loose and inner and inner[0].startswith("<p>"):
                inner[0] = inner[0][3:-4]
            html_items.append(f"<li>{''.join(inner)}</li>")
        attr = f' start="{start}"' if ordered and start != 1 else ""
        out.append(f"<{tag}{attr}>{''.join(html_items)}</{tag}>")
        return i

    def table(self, lines, i, out):
        def cells(line):
            line = line.strip()
            if line.startswith("|"):
                line = line[1:]
            if line.endswith("|") and not line.endswith("\\|"):
                line = line[:-1]
            return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]

        head = cells(lines[i])
        aligns = []
        for c in cells(lines[i + 1]):
            aligns.append("center" if c.startswith(":") and c.endswith(":") else
                          "right" if c.endswith(":") else "left" if c.startswith(":") else None)
        i += 2

        def row(cs, tag):
            parts = []
            for k, c in enumerate(cs):
                a = aligns[k] if k < len(aligns) else None
                style = f' style="text-align:{a}"' if a else ""
                parts.append(f"<{tag}{style}>{self.inline(c)}</{tag}>")
            return f"<tr>{''.join(parts)}</tr>"

        body = []
        while i < len(lines) and lines[i].strip() and "|" in lines[i]:
            body.append(row(cells(lines[i]), "td"))
            i += 1
        out.append(f"<table><thead>{row(head, 'th')}</thead><tbody>{''.join(body)}</tbody></table>")
        return i


def render(text, image=None, link=None):
    return Renderer(image, link).render(text)
