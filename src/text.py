"""Lightweight text utilities: normalisation, tokenisation and stemming.

The project deliberately avoids heavyweight NLP dependencies so that the
whole pipeline runs on a plain CPU machine with only numpy / scipy.
"""
from __future__ import annotations

import re
import unicodedata
from typing import List, Set

_TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS: Set[str] = {
    "a", "an", "the", "of", "in", "on", "at", "to", "for", "with", "by", "from",
    "as", "is", "are", "was", "were", "be", "been", "being", "am",
    "do", "does", "did", "doing", "done",
    "have", "has", "had", "having",
    "i", "you", "he", "she", "it", "we", "they", "them", "their", "his", "her",
    "its", "this", "that", "these", "those", "there", "here",
    "and", "or", "but", "if", "so", "than", "then", "also", "too", "very",
    "can", "could", "will", "would", "shall", "should", "may", "might", "must",
    "who", "whom", "whose", "what", "which", "when", "where", "why", "how",
    "me", "my", "we", "our", "us", "give", "tell", "please", "list",
    "some", "any", "all", "many", "much", "more", "most", "few", "other",
    "same", "such", "own", "each", "every", "both", "either", "neither",
    "not", "no", "nor", "only", "just", "about", "into", "over", "under",
    "between", "through", "during", "before", "after", "above", "below",
    "up", "down", "out", "off", "again", "once", "here", "there",
}

# Words that look like stopwords but carry the intent of a relation.
INTENT_WORDS: Set[str] = {"about", "when", "where", "who", "what", "which"}


def normalise(text: str) -> str:
    """Lowercase and strip accents so that 'Grégoire' matches 'gregoire'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower()


def tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(normalise(text))


def stem(word: str) -> str:
    """A compact suffix-stripping stemmer (Porter-flavoured, English only)."""
    w = word.lower()
    if len(w) <= 3:
        return w
    # plural / third person
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("sses"):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss") and not w.endswith("us"):
        w = w[:-1]
    # past tense / gerund
    if w.endswith("ied") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    elif w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    # agent nouns
    if w.endswith("ers") and len(w) > 5:
        w = w[:-1]
    if w.endswith("er") and len(w) > 5:
        w = w[:-2]
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def content_tokens(text: str) -> List[str]:
    """Tokenise, drop stopwords (keeping intent words), and stem."""
    out = []
    for tok in tokenize(text):
        if tok in INTENT_WORDS:
            out.append(tok)
        elif tok in STOPWORDS or len(tok) <= 1:
            continue
        else:
            out.append(stem(tok))
    return out


# ---------------------------------------------------------------------------
# Relation trigger lexicon.  Each relation is described by the English words
# that typically express it in a question.  This is the only hand-crafted
# prior in the system and is used by both the scorer and the search heuristic.
# ---------------------------------------------------------------------------
RELATION_KEYWORDS = {
    "directed_by": ["direct", "directed", "director", "directors", "directing", "directs"],
    "written_by": ["write", "wrote", "written", "writer", "writers", "author", "authors",
                   "creator", "creators", "screenplay", "screenwriter", "screenwriters",
                   "script", "scripts"],
    "starred_actors": ["star", "stars", "starred", "starring", "actor", "actors", "actress",
                       "actresses", "act", "acted", "acting", "cast", "appear", "appears",
                       "appeared", "co-stars", "costar", "costars", "co-star", "starring"],
    "release_year": ["year", "years", "release", "released", "releases", "date", "dates",
                     "when"],
    "has_genre": ["genre", "genres", "type", "types", "kind", "kinds"],
    "in_language": ["language", "languages", "spoken", "speak", "speaks", "spoke"],
    "has_tags": ["about", "tag", "tags", "subject", "plot", "describing", "describe",
                 "words", "theme", "themes", "story"],
    "has_imdb_rating": ["rating", "ratings", "rated", "imdb"],
    "has_imdb_votes": ["vote", "votes", "voted", "voters"],
}

# Pre-stemmed lookup: stem(token) -> relation
_TRIGGER_INDEX = {}
for _rel, _words in RELATION_KEYWORDS.items():
    for _w in _words:
        _TRIGGER_INDEX.setdefault(stem(_w), _rel)


def relation_of_token(token: str) -> str | None:
    """Return the relation triggered by a (stemmed) token, if any."""
    return _TRIGGER_INDEX.get(token)
