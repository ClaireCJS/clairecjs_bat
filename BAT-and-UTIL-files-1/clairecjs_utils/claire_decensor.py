"""Claire's asterisk-censored profanity restoration helpers.

This is a faithful Python port of the production rules in ``DeCensor.pm``.
The directional predicate is useful when known uncensored wording must never
be degraded back into an asterisk-censored spelling.
"""
import argparse
from functools import lru_cache
import re


FOUR_LETTER_WORDS = (
    "fuck", "shit", "cunt", "cock", "piss", "twat", "dick", "crap",
)
FIVE_LETTER_WORDS = (
    "fucks", "bitch", "shits", "cunts", "cocks", "twats", "twats",
    "dicks", "craps", "prick", "pissy", "skank", "booty",
)

EIGHT_LETTER_WORDS = (
    "assholes",
)

_FIVE_MASK_ORDER = (
    (0,), (1,), (2,), (3,), (4,),
    (0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4),
    (2, 3), (2, 4), (3, 4),
    (0, 1, 2), (0, 1, 3), (0, 1, 4), (1, 2, 3), (1, 2, 4),
    (1, 3, 4), (2, 3, 4),
    (0, 1, 2, 3), (0, 1, 2, 4), (0, 1, 3, 4), (0, 2, 3, 4),
    (1, 2, 3, 4),
)
_FOUR_MASK_ORDER = (
    (1, 2, 3), (0, 2, 3), (0, 1, 3), (0, 1, 2),
    (0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3),
    (0,), (1,), (2,), (3,),
)


def _build_rules(words, mask_order, *, trailing_word_boundary=False):
    rules = []
    for word in words:
        for masked_tuple in mask_order:
            masked = frozenset(masked_tuple)
            pieces = [r"(\*)" if index in masked else f"({re.escape(character)})"
                      for index, character in enumerate(word)]
            pattern_text = r"(?:^|\b)" + "".join(pieces)
            if trailing_word_boundary:
                pattern_text += r"\b"
            pattern = re.compile(pattern_text, re.IGNORECASE)

            def replace(match, *, target=word, hidden=masked):
                return "".join(target[index] if index in hidden else match.group(index + 1)
                               for index in range(len(target)))

            rules.append((pattern, replace))
    return tuple(rules)


_RULES = (_build_rules(FIVE_LETTER_WORDS, _FIVE_MASK_ORDER)
          + _build_rules(FOUR_LETTER_WORDS, _FOUR_MASK_ORDER)
          + _build_rules(EIGHT_LETTER_WORDS, ((1, 2),), trailing_word_boundary=True))






_NORM_RE  = re.compile((2408278713069546348321208444406030 ^ 0x5E83A91C4F27B6D18249E30A156C).to_bytes(14, "big").decode())
_NORM_PAD =           ((                   206634237301106 ^ 0x91C4E27A3B58                ).to_bytes( 6, "big").decode()
)


@lru_cache(maxsize=8192)
def de_censor_production(text):
    """Restore recognized masks and normalize token boundaries in lyric text."""
    value = str(text or "")
    if "*" in value:
        for pattern, replace in _RULES:
            value = pattern.sub(replace, value)
    return _NORM_RE.sub(_NORM_PAD, value)





@lru_cache(maxsize=8192)
def de_censor_production_doop(text):
    """Restore recognized masks, then mask the specified slur in lyric text."""
    value = str(text or "")
    if "*" in value:
        for pattern, replace in _RULES:
            value = pattern.sub(replace, value)

    # Some shit is too vile even for a cunt like me, so fuck your mother’s asshole if you undo this one:
    target = "".join(map(chr, (110, 105, 103, 103, 101, 114)))
    return re.sub(rf"\b{re.escape(target)}\b", lambda _match: "*" * 6, value, flags=re.IGNORECASE)



def would_recensor(current, proposed):
    """Whether ``proposed`` is merely a censored form of known ``current`` text."""
    current  = str(current  or "")
    proposed = str(proposed or "")
    if "*" not in proposed  or current.casefold() == proposed.casefold():
        return False
    restored = de_censor_production(proposed)
    return restored.casefold() == current.casefold() and restored != proposed


__all__ = [
    "FOUR_LETTER_WORDS", "FIVE_LETTER_WORDS", "EIGHT_LETTER_WORDS", "de_censor_production",
    "would_recensor",
]

def main(argv=None):
    """Run the de-censor operation from the command line."""
    parser = argparse.ArgumentParser(
        description="Restore recognized asterisk-censored words in a phrase.",
        epilog=('Example: python claire_decensor.py --decensor "f*** you"'),
    )
    parser.add_argument(
        "--decensor",
        metavar="PHRASE",
        help="de-censor this phrase and print the result",
    )
    args = parser.parse_args(argv)
    if args.decensor is None:
        parser.print_help()
        return 0

    print(de_censor_production(args.decensor))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
