from docsearch.bm25 import Bm25Index, tokenize
from docsearch.chunking import Chunk


def _chunk(cid, text):
    return Chunk(cid, cid + ".md", "T", (), text)


def test_polish_letters_kept_and_long_tokens_cut():
    assert tokenize("Prędkość samochodu") == ["prędko", "samoch"]


def test_inflected_forms_share_a_token():
    assert tokenize("prędkości") == ["prędko"]
    assert tokenize("prędkością") == ["prędko"]


def test_short_tokens_digits_and_underscore_unchanged():
    assert tokenize("km/h 50 api_v2") == ["km", "h", "50", "api_v2"]


def test_empty_text():
    assert tokenize("") == []


def test_query_in_another_inflected_form_ranks_first():
    text = "Dopuszczalna prędkość pojazdu wynosi 50 km/h"
    index = Bm25Index([_chunk("a", text), _chunk("b", "Kierujący musi zachować ostrożność")])
    assert index.search("prędkością pojazdu")[0].chunk.id == "a"
    # The ranking alone also holds with fragmented words; every query token must match.
    assert set(tokenize("prędkością pojazdu")) <= set(tokenize(text))


def test_english_exact_word_still_found():
    index = Bm25Index([_chunk("a", "run the server locally"), _chunk("b", "install the package with pip")])
    assert index.search("pip")[0].chunk.id == "b"
