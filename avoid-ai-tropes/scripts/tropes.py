"""The tropes a regex can find, from `tropes.md`.

Most of the 48 tropes in the catalogue need a reader: negative parallelism used once
for effect and used ten times are the same regex, and premise stacking is a property
of a paragraph's argument. What is here is the subset a machine can find without
guessing, so a scan is a worklist and the catalogue is still the thing to read.

Each entry is (trope, pattern, what to do). The trope name matches a heading in
`tropes.md` so a hit can be looked up.
"""

import bisect
import re

# ------------------------------------------------------------------ phrases

# (trope, regex, advice). Case-insensitive unless the pattern says otherwise: some
# of these are only tells when capitalised, because that is where a sentence starts.
PHRASES = [
    ("negative parallelism",
     # "It's not A. It's B", "This is not A. It is B", "The question isn't A, the
     # question is B", "They're not A, they're B".
     #
     # The negation has three spellings and the pattern needs all of them. It used
     # to require the `-n't` contraction, which missed both `is not` written out and
     # `it's not` -- and `it's not X, it's Y` is the catalogue's own headline example
     # of this trope, so the check was silent on the most common form of the thing it
     # was for.
     # no `don't` / `doesn't`: an imperative is not this trope, and
     # "Don't use viewport units; the canvas is fixed" is instruction prose that
     # matched every part of the shape. The forms this trope actually takes are the
     # copulas.
     r"(?:(?:is|was|are|were)(?:n[’']?t|\s+not)|[’'](?:s|re|m)\s+not)"
     # no newline in the gap. `[^.;!?]` excludes sentence punctuation, but the
     # pattern's own `[.;,]` terminator then let a match run on into the next
     # line, where `This` satisfies the echoed subject: two consecutive
     # parallelisms came back as one hit spanning both, and because `finditer`
     # is non-overlapping the second sentence's own instance was consumed and
     # never reported. A run of ten -- the case this trope is about -- scored
     # about five.
     r"\s+[^.;!?\n]{3,70}[.;,]\s+"
     # the echoed subject may be a noun phrase rather than a pronoun, so allow a few
     # words: "The real issue isn't technical. The real issue is organizational."
     r"(?:it|this|that|they|we|the\s+\w+(?:\s+\w+){0,2})"
     r"(?:[’'](?:s|re)|\s+(?:is|was|are|were))\b",
     "say what the thing is, without the setup"),
    ("negative parallelism",
     # the echo may be written out. "It is not just about speed, it is about
     # clarity" walked past a pattern that wanted `but` or the contraction.
     r"\bnot\s+(?:just|only|merely|simply)\s+[^.;!?\n]{3,60}[.;,]\s*"
     r"(?:but|it[’']s|it\s+is|that[’']s|they[’']re|they\s+are)\b",
     "say what the thing is, without the setup"),
    ("negative parallelism",
     # the pivot split across two sentences: "This is not dissolution. Rather, it
     # constitutes ..." -- the same move with a full stop where the comma was
     r"\b(?:is|are|was|were)\s+not\s+[^.;!?\n]{2,45}[.!?]\s+(?:Rather|Instead)\b",
     "say what the thing is, without the setup"),
    ("negative parallelism",
     # the degree hedge, the second shape the Washington Post analysis names
     r"\b(?:less|more)\s+about\s+[^.;!?\n]{2,50}?\s+(?:and\s+)?(?:more|less)\s+about\b",
     "say what the thing is, without the setup"),
    ("negative parallelism",
     r"\bnot\s+because\s+[^.;!?\n]{3,60},?\s*but\s+(?:because|rather)\b",
     "give the reason; the wrong one needs no airtime"),
    ("negative parallelism",
     # the reframe: a diagnosis nobody proposed, produced so it can be corrected
     r"\bwhat\s+(?:looks|seems|appears|sounds)\s+like\s+[^.;!?\n]{2,50}\s+"
     r"is\s+(?:actually|really|in\s+fact|instead)\b",
     "state what it is; drop the misreading"),
    ("negative parallelism",
     # "This isn't a caching problem, it's a data-modelling problem."
     r"\bnot\s+an?\s+[\w-]+\s+(?:problem|issue|bug|question|failure)\b"
     r"[^.;!?\n]{0,25}[,.;]\s*(?:it[’']s|it\s+is|that[’']s)\s+an?\b",
     "name the cause; the wrong label needs no airtime"),
    ("Preferential contrast",
     # "Y rather than X". The shape an edit produces when it deletes "it's not X,
     # it's Y", so it is the family's exit door and gets counted with it. Both
     # halves are positive, which is why it survives a read-through.
     r"\b(?:rather\s+than|instead\s+of|as\s+opposed\s+to)\b"
     r"|\b(?:cho(?:ose|se)|chosen|prefer(?:s|red|ring)?|favou?r(?:s|ed|ing)?|"
     r"prioriti[sz](?:e|es|ed|ing)|opt(?:s|ed|ing)?)\s+[^.;!?\n]{2,40}\s+over\b",
     "delete the rejected alternative and state what it does"),
    ("Tailing negation",
     # "..., not Y." / "..., no guessing." An afterthought clause with no verb,
     # correcting a reading the sentence never offered.
     r",\s*not\s+(?!just\b|only\b|merely\b|simply\b|because\b|that\b|to\s+mention\b)"
     r"[^.;:!?\n]{2,40}(?=[.;:!?]|\n|$)"
     r"|,\s*no\s+(?!longer\b|one\b|other\b)\w+(?:\s+\w+){0,2}(?=[.;:!?]|\n|$)"
     r"|\bnever\s+[^,.;!?\n]{2,40},\s*never\b",
     "delete the rejected alternative and state what it does"),
    ("Not X. Not Y. Just Z.",
     r"\bNot\s+[^.!?\n]{2,40}\.\s+Not\s+[^.!?\n]{2,40}\.\s+(?:Just|Simply|Only)\b",
     "one sentence, positively stated"),
    ("Not X. Not Y. Just Z.",
     # the comma-spliced lowercase variant Wikipedia records: "no X, no Y, just Z"
     r"(?i:\bno\s+[^,.;!?\n]{2,30},\s*no\s+[^,.;!?\n]{2,30},\s*(?:just|only|simply)\b)",
     "one sentence, positively stated"),
    ("It's worth noting",
     r"\bit(?:[’']s|\s+is)\s+worth\s+(?:noting|mentioning|remembering|pointing\s+out|"
     r"considering|highlighting)\b",
     "delete the frame and state the fact"),
    ("Delve and friends",
     r"\b(?:delve[sd]?|delving|myriad|plethora|multifaceted|intricacies|"
     r"in\s+the\s+realm\s+of|navigat(?:e|ing)\s+the\s+(?:complex|landscape)|"
     r"testament\s+to|a\s+(?:crucial|vital|pivotal|key)\s+role)\b",
     "use the ordinary word"),
    ("Tapestry and Landscape",
     r"\b(?:rich\s+tapestry|tapestry\s+of|"
     r"(?:evolving|shifting|changing|digital|technological|competitive|modern)\s+landscape|"
     r"ever-(?:evolving|changing))\b",
     "name the actual subject"),
    ("Let's break this down",
     r"\blet(?:[’']s|\s+us)\s+(?:break\s+(?:this|it)\s+down|dive\s+i?n|unpack|explore|"
     r"take\s+a\s+(?:look|closer\s+look))\b",
     "just do it"),
    ("Here's the kicker",
     r"\bhere(?:[’']s|\s+is)\s+(?:the|where)\s+(?:kicker|thing|catch|rub|twist|"
     r"it\s+gets)\b",
     "state the point"),
    ("Think of it as",
     r"\b(?:think\s+of\s+it\s+as|imagine\s+(?:a\s+world|if\s+you|for\s+a\s+moment)|"
     r"picture\s+this)\b",
     "describe the thing, not an analogy for it"),
    ("The Serves As dodge",
     r"\b(?:serves?|serving|served)\s+as\b",
     "use is, or the verb that is true"),
    ("Signposted conclusion",
     r"(?:^|[.!?]\s+)(?:In\s+conclusion|Ultimately|At\s+the\s+end\s+of\s+the\s+day|"
     r"In\s+summary|To\s+sum\s+up|All\s+in\s+all|The\s+bottom\s+line|In\s+essence|"
     r"That\s+said)\b",
     "stop when the point has landed"),
    ("Despite its challenges",
     r"\b[Dd]espite\s+(?:its|these|the|their)\s+"
     r"(?:challenges|limitations|drawbacks|shortcomings|complexity)\b",
     "cut the concession, or make it specific"),
    ("Grandiose stakes inflation",
     r"\b(?:game-?chang(?:er|ing)|revolutionis|revolutioniz|paradigm\s+shift|"
     r"seismic\s+shift|sea\s+change|watershed|fundamentally\s+(?:alters?|changes?)|"
     r"the\s+stakes\s+(?:are|could\s+not\s+be))\w*",
     "say the size of the effect"),
    ("Promotional language",
     r"\b(?:seamless(?:ly)?|robust|cutting-edge|state-of-the-art|best-in-class|"
     r"world-class|unparalleled|comprehensive|enterprise-grade|production-ready|"
     r"battle-tested|blazing(?:ly)?\s+fast|first-class\s+support)\b",
     "a claim a reader can check, or nothing"),
    ("Vague attributions",
     r"\b(?:many|some|most|several)\s+(?:experts|studies|researchers|developers|"
     r"critics|observers|people)\s+(?:say|said|believe|argue|suggest|show|indicate|"
     r"agree|note)\b"
     r"|\bit(?:[’']s|\s+is)\s+(?:often|widely|generally|commonly)\s+"
     r"(?:said|believed|thought|considered|known|accepted)\b"
     r"|\b(?:studies|research)\s+(?:show|shows|suggest|suggests|indicate)\b",
     "name the source or drop the claim"),
    ("Compulsive counting",
     r"(?:^|[.!?]\s+|^#{1,6}\s+)(?:There\s+are\s+)?"
     r"(?:Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve|Thirteen|"
     r"Fourteen|Fifteen|Sixteen|Seventeen|Eighteen|Nineteen|Twenty)\s+"
     r"(?:\w+\s+){0,2}(?:reasons?|things?|ways?|constraints?|factors?|steps?|"
     r"principles?|sections?|parts?|actions?|apps?|options?|rules?|checks?|"
     r"tests?|files?|are|shape|matter)\b",
     "a count goes stale on the next commit; drop it and use the plural"),
    ("Universal every",
     # bare `every` too, scored on density; frequency ("every 100 ms", "every
     # other day") is left out
     r"\b(?:each\s+and\s+)?every(?:\s+(?:single|last|part\s+of))?\b"
     r"(?!\s+\d|\s+(?:other|few|now|time|times|second|minute|hour|day|night|week|"
     r"month|quarter|year|run|tick|frame|cycle)s?\b)",
     "use the plural, or each or all"),
    ("Collaborative communication",
     r"\b(?:great\s+question|you(?:[’']re|\s+are)\s+absolutely\s+right|"
     r"I\s+hope\s+this\s+helps|let\s+me\s+know\s+if|happy\s+to\s+help|"
     r"excellent\s+point)\b",
     "cut it"),
    ("False ranges",
     r"\b(?:everything\s+from\s+\w+\s+to\s+\w+|"
     r"whether\s+(?:you(?:[’']re|\s+are)|it(?:[’']s|\s+is))\s+[^,]{2,30}\s+or\s+\w+)\b",
     "give the real span or one real example"),
    ("Quietly and other magic adverbs",
     # the vocabulary half has the full list; these are the ones the catalogue names
     r"\b(?:quietly|deeply|fundamentally|profoundly|inherently|precisely|genuinely|"
     r"plainly|deliberately|meaningfully|materially|crucially)\b",
     "delete it"),
]

# these read as tells only where a sentence starts, so their patterns keep their case
CASE_SENSITIVE = {"Not X. Not Y. Just Z.", "Signposted conclusion",
                  "Compulsive counting", "Despite its challenges"}

# Tropes scored on density rather than on presence, as hits per 1,000 words.
#
# `rather than` and `, not X` are ordinary English in an instruction: "use the full
# hash rather than the tag" is the sentence a reader needs. What the evidence says
# about this family is a rate, not a verdict -- LLMs run about 3x the human rate of
# contrastive phrasing -- so a single occurrence is not a finding and a page of them
# is. Under the threshold the hits are still listed, because each one is still a
# rejected alternative that is usually better deleted; they just do not move the
# tropes/1k score. Over it, they count like any other trope.
#
# The floors are measured. Across seven hand-written man pages (bash, git-rebase,
# rsync, ssh, tar, systemd.unit, docker) preferential contrast tops out at 1.4 per
# 1,000 words and tailing negation at 0.5; across this repository's generated skill
# documents they run to 4.6 and 6.1. The floors sit above the hand-written ceiling
# and below the generated one. Bare `every`, frequency excluded, runs 0.0 to 0.4 in
# bash, git-rebase, rsync, ssh, tar, find and systemd.unit, and to 7.4 in this
# repository's skill documents.
DENSITY = {"Preferential contrast": 2.0, "Tailing negation": 1.5, "Universal every": 1.0}

PHRASE_RE = [(name, re.compile(pat, 0 if name in CASE_SENSITIVE else re.I), note)
             for name, pat, note in PHRASES]

# ------------------------------------------------------------------ structure

EM_DASH = "—"
# arrows, checkmarks, stars, emoji and smart quotes. NOT `•`, `‣` or `▪`: a rendered
# man page is full of them and they are how a list is drawn, not decoration.
DECORATION = re.compile(r"[→←↑↓⇒⇐✓✗✔✘★☆]|[\U0001F300-\U0001FAFF☀-➿]|[“”‘’]")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
BULLET = re.compile(r"^\s*[-*+]\s+\*\*[^*]{2,60}\*\*\s*[:.—-]?\s+\S")
CAP_WORD = re.compile(r"^[A-Z][a-z]{2,}$")
# words a title-case check must not count: they are capitalised in a sentence-case
# heading too, and counting them called every two-word heading title case
LOWER_IN_TITLE = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "is",
                  "it", "of", "on", "or", "the", "to", "with", "not", "no", "if"}
SENTENCE_END = re.compile(r"[.!?][\"')\]]*$")


def title_case_heading(text):
    """Is this heading Title Cased rather than sentence cased?

    Counting capitals alone flagged `Time Machine`, `Open WebUI` and every heading
    naming a product. The test that works is on the words the two styles disagree
    about: a sentence-case heading leaves `the`, `of` and `is` lowercase, and a
    Title Cased one does not. One lowercase function word settles it.
    """
    words = text.split()
    if len(words) < 3:
        return False
    rest = words[1:]
    if any(w.lower() in LOWER_IN_TITLE and w[:1].islower() for w in rest):
        return False
    caps = sum(1 for w in rest if w[:1].isupper())
    return caps >= 2 and caps >= 0.6 * len(rest)


LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,2}[.)])\s")


def paragraphs(lines):
    """(first lineno, text) per prose paragraph, skipping lists, tables and headings.

    An indented line is a continuation and not a paragraph of its own. Without that,
    a three-line bullet had its second and third lines read as two new paragraphs,
    and the last few words of the item came back as a punchy fragment. Which is the
    trope's own failure mode: the check was finding the shape and not the writing.
    """
    buf, start = [], 0
    for lineno, line in lines + [(0, "")]:
        stripped = line.strip()
        skip = (not stripped
                or line[:1] in (" ", "\t")          # a continuation, or a code block
                or stripped[0] in "#>|"
                or LIST_ITEM.match(line))
        if skip:
            if buf:
                yield start, " ".join(buf)
                buf = []
            continue
        if not buf:
            start = lineno
        buf.append(stripped)


INLINE_CODE = re.compile(r"`[^`]*`", re.S)
URL = re.compile(r"https?://[^\s<>\"'`)\]}]+")


def _pad(m):
    """Blank a match, keeping its length and any newlines inside it."""
    return "".join("\n" if c == "\n" else " " for c in m.group(0))


def blank_code(lines):
    """`lines` with inline code spans and links blanked out, same shape.

    Done across the joined text rather than line by line, because prose wraps and
    a code span wraps with it. Per line, `` `zfs load-key tank && zfs `` and
    `` mount -a` `` each hold one backtick, so neither matched, and the contents
    were read as English: the same paragraph scored 148 hits per 1,000 words with
    the span split over two lines and 42 with it on one. `refused` and `carries`
    inside a command were being counted as register.

    Length and newlines are preserved so an offset still maps to its own line.
    """
    joined = "\n".join(text for _, text in lines)
    joined = INLINE_CODE.sub(_pad, URL.sub(_pad, joined))
    out = joined.split("\n")
    return list(zip([n for n, _ in lines], out))


def structural(lines):
    """(lineno, trope, detail, advice).

    `lines` is (lineno, text) as written. The shape checks need it that way -- a
    line's indentation and its bullet marker are the signal -- while the phrase
    patterns need code and links out of the way first, or `plainly` as the name of a
    flag reads as a magic adverb and a link to `example.com/quietly` reads as prose.
    """
    out = []
    for lineno, line in lines:
        for _ in range(line.count(EM_DASH)):
            out.append((lineno, "Em-dash addiction", "em dash",
                        "comma, period or parentheses"))
        for m in DECORATION.finditer(line):
            out.append((lineno, "Unicode decoration", repr(m.group(0)),
                        "plain ascii, or a real word"))
        h = HEADING.match(line)
        if h and title_case_heading(h.group(2)):
            out.append((lineno, "Title case headings", h.group(2)[:40],
                        "sentence case"))
        if BULLET.match(line):
            out.append((lineno, "Bold-first bullets", line.strip()[:40],
                        "write the sentence, drop the label"))

    for lineno, para in paragraphs(lines):
        # inline code counts as one word however long it is, so `zfs list -t snapshot`
        # does not make a three-word paragraph look like a sentence
        words = re.sub(r"`[^`]*`", "X", para).split()
        if 3 <= len(words) <= 6 and SENTENCE_END.search(para) and len(para) >= 15:
            out.append((lineno, "Short punchy fragments", para[:44],
                        "join it to the paragraph it belongs to"))

    # blanked to the same length rather than removed, so an offset in this text is
    # still an offset in the original and the line number stays right.
    #
    # A heading is filled with dots rather than blanked, for the same reason and one
    # more: the gap in a phrase pattern may cross a line, because prose wraps, but it
    # must not cross a heading. `## What the list is not` sitting above a paragraph
    # that opens `It measures ...` read as one negative-parallelism sentence, and a
    # check that invents a sentence out of a heading plus the text under it will do
    # that on any document with a heading ending in a negation. A dot is what those
    # patterns stop at.
    def hide(line):
        # code and links are already gone; a heading is dot-filled so no phrase
        # pattern can build a sentence out of a heading plus the text under it
        return "." * len(line) if HEADING.match(line) else line

    # A match's offset has to come back as the line it is really on. Counting
    # newlines works only where every line was handed over, which is true of
    # markdown and false of source: `prose_lines` yields a source file's comment
    # lines and skips its code, so the lines are sparse and the nth newline in the
    # joined text is not the nth line of the file. Every trope reported in a .py or
    # .ts file pointed at the wrong line. So the real numbers are carried alongside
    # and an offset is looked up in them.
    hidden = [hide(line) for _, line in blank_code(lines)]
    numbers = [n for n, _ in lines]
    blank = "\n".join(hidden)
    starts, at = [], 0
    for h in hidden:
        starts.append(at)
        at += len(h) + 1

    def line_of(offset):
        i = bisect.bisect_right(starts, offset) - 1
        return numbers[i] if 0 <= i < len(numbers) else (numbers[0] if numbers else 1)

    # Several patterns per trope means one sentence can satisfy two of them --
    # "not just about speed, it is about clarity" is both the copula shape and the
    # scalar one -- and counting it twice would make the density thresholds mean
    # something different for tropes with more patterns than for tropes with one.
    # A hit overlapping a kept hit of the same trope is the same sentence.
    kept = {}
    for name, rx, note in PHRASE_RE:
        for m in rx.finditer(blank):
            spans = kept.setdefault(name, [])
            if any(m.start() < e and s < m.end() for s, e in spans):
                continue
            spans.append((m.start(), m.end()))
            lineno = line_of(m.start())
            out.append((lineno, name, " ".join(m.group(0).split())[:44], note))

    out.sort(key=lambda h: (h[0], h[1]))
    return out
