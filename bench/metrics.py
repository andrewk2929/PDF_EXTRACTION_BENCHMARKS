"""Scores for one page. Every score is 0 to 1 and higher is better.

None means "does not apply": the page has no table, or the tool does not
return that kind of output.
"""
import re
from collections import Counter

from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

# Typographic variants of the same character are not errors.
SAME = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                      "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00a0": " "})


def norm(s):
    return " ".join(s.translate(SAME).split())


def text_accuracy(truth, got):
    """1 minus edit distance over the longer length. Sensitive to order."""
    return Levenshtein.normalized_similarity(norm(truth), norm(got))


def word_f1(truth, got):
    """Were the right words read, wherever they ended up on the page?"""
    a, b = Counter(norm(truth).split()), Counter(norm(got).split())
    hit = sum((a & b).values())
    return 2 * hit / (sum(a.values()) + sum(b.values())) if a or b else 1.0


def reading_order(blocks, got, min_match=70):
    """Share of adjacent answer-key blocks that come out in the right order.

    Each block is found in the output by fuzzy match. A pair with a block that
    can't be found counts as wrong. Blocks that are very short, or whose text
    also appears elsewhere on the page (a repeated subject line, a signature),
    could match the wrong spot, so they are skipped. Interleaved columns break
    the match and score low.
    """
    got = norm(got)
    blocks = [norm(b) for b in blocks]
    spots = []
    for i, b in enumerate(blocks):
        rest = " ".join(blocks[:i] + blocks[i + 1:])
        if len(b) < 15 or fuzz.partial_ratio(b, rest) >= min_match:
            continue
        m = fuzz.partial_ratio_alignment(b, got) if got else None
        spots.append(m.dest_start if m and m.score >= min_match else None)
    pairs = list(zip(spots, spots[1:]))
    if not pairs:
        return None
    return sum(a is not None and b is not None and a < b for a, b in pairs) / len(pairs)


def pii_found(items, got):
    """For each planted value: is it in the output, character for character?

    Whitespace is normalised so a name may wrap across lines. Digits or letters
    touching either end mean it is a different value, so that is a miss.
    """
    got = norm(got)
    return [{**i, "found": re.search(r"(?<!\w)" + re.escape(norm(i["value"])) + r"(?!\w)", got) is not None}
            for i in items]


def table_cells(truth_tables, got_tables):
    """Share of cells with the right text in the right row and column.

    Each true table is compared with its best match in the output. The match
    may start up to two rows early or late, so a stray title row doesn't zero
    the whole table.
    """
    if not truth_tables or got_tables is None:
        return None
    right = total = 0
    for truth in truth_tables:
        cells = [(r, c, norm(v)) for r, row in enumerate(truth) for c, v in enumerate(row)]
        best = 0
        for got in got_tables:
            for shift in range(-2, 3):
                best = max(best, sum(0 <= r + shift < len(got) and c < len(got[r + shift])
                                     and norm(got[r + shift][c]) == v for r, c, v in cells))
        right += best
        total += len(cells)
    return right / total


def words_located(truth_words, got_words):
    """Share of true words returned with the right text at the right place.

    "Right place" means the centre of the returned box is inside the true box.
    Overlap (IoU) would punish tools for drawing tighter boxes than the font's
    line height.
    """
    if got_words is None:
        return None
    if not truth_words:
        return None
    centres = [((w["box"][0] + w["box"][2]) / 2, (w["box"][1] + w["box"][3]) / 2, norm(w["text"]))
               for w in got_words]
    hit = 0
    for w in truth_words:
        x0, y0, x1, y1 = w["box"]
        t = norm(w["text"])
        hit += any(x0 <= x <= x1 and y0 <= y <= y1 and s == t for x, y, s in centres)
    return hit / len(truth_words)


def score_page(key, ex):
    return dict(text_accuracy=text_accuracy(key["text"], ex.text),
                word_f1=word_f1(key["text"], ex.text),
                reading_order=reading_order(key["blocks"], ex.text),
                table_cells=table_cells(key["tables"], ex.tables),
                words_located=words_located(key["words"], ex.words),
                pii=pii_found(key["pii"], ex.text))
