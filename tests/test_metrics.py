from bench import metrics as m


def test_text_accuracy():
    assert m.text_accuracy("abcd", "abcd") == 1
    assert m.text_accuracy("abcd", "abcx") == 0.75
    assert m.text_accuracy("abcd", "") == 0
    assert m.text_accuracy("it\u2019s  a\nline", "it's a line") == 1


def test_word_f1_ignores_order_but_not_extra_words():
    assert m.word_f1("a b c", "c a b") == 1
    assert m.word_f1("a b", "a b c d") == 2 * 2 / 6


BLOCKS = ["The first paragraph is about freight.", "Second, the depot was closed early.",
          "Third, nobody signed the delivery slip."]


def test_reading_order():
    assert m.reading_order(BLOCKS, "\n".join(BLOCKS)) == 1
    assert m.reading_order(BLOCKS, "\n".join(reversed(BLOCKS))) == 0
    assert m.reading_order(BLOCKS, "") == 0
    assert m.reading_order(BLOCKS, "\n".join(BLOCKS[:2])) == 0.5
    assert m.reading_order(["short"], "short") is None


def test_reading_order_skips_repeated_blocks():
    blocks = [BLOCKS[0], BLOCKS[1], BLOCKS[0], BLOCKS[2]]
    assert m.reading_order(blocks, "\n".join(blocks)) == 1


def test_reading_order_drops_when_columns_interleave():
    left = "The train stopped short of its mark and the gap was wide there".split()
    right = "A survey had listed that curved section as a priority repair before".split()
    mixed = " ".join(w for i in range(0, 12, 3) for w in left[i:i + 3] + right[i:i + 3])
    assert m.reading_order([" ".join(left), " ".join(right)], mixed) == 0


def test_pii_is_exact():
    def found(v, got):
        return m.pii_found([{"kind": "x", "value": v}], got)[0]["found"]
    assert found("Ana Ruiz", "Dear Ana\nRuiz,")
    assert found("(212) 555-0147", "call (212) 555-0147.")
    assert not found("(212) 555-0147", "call (212) 555-0141.")
    assert not found("912-34-5678", "1912-34-5678")
    assert not found("Ana Ruiz", "ana ruiz")


def test_table_cells():
    t = [["Item", "Cost"], ["Pump", "$4.00"]]
    assert m.table_cells([t], [t]) == 1
    assert m.table_cells([t], [[["Title", ""], *t]]) == 1
    assert m.table_cells([t], [[["Item", "Cost"], ["Pump", "$4.80"]]]) == 0.75
    assert m.table_cells([t], [[["Item Cost"], ["Pump $4.00"]]]) == 0
    assert m.table_cells([t], []) == 0
    assert m.table_cells([t], None) is None
    assert m.table_cells([], [t]) is None


def test_words_located():
    truth = [{"text": "hi", "box": [0.1, 0.1, 0.2, 0.2]}, {"text": "you", "box": [0.3, 0.1, 0.4, 0.2]}]
    tight = [{"text": "hi", "box": [0.12, 0.13, 0.18, 0.17]}, {"text": "you", "box": [0.7, 0.1, 0.8, 0.2]}]
    assert m.words_located(truth, truth) == 1
    assert m.words_located(truth, tight) == 0.5
    assert m.words_located(truth, None) is None
