"""Reads the command line of the checks; --help prints the text at the top of a program.  Anything that
is not understood stops it with one line and its usage, so that nobody takes the default run for the large one."""
import sys


def stop(why, doc):
    """doc: the text at the top of the program; its last line says how to call it."""
    sys.exit("%s\nusage: %s" % (why, doc.strip().splitlines()[-1].strip()))


def words(doc):
    given = sys.argv[1:]
    if given in (["--help"], ["-h"]):
        print(doc.strip())
        sys.exit()
    return given


def flag(word, doc):
    """Was this word, the only option there is, given?"""
    given = words(doc)
    if given not in ([], [word]):
        stop("cannot use: " + " ".join(given), doc)
    return bool(given)


def counts(doc, *defaults, least=1):
    """Whole numbers in the order of the usage line; what is left out keeps its default.  The last of several is a seed and may be 0."""
    given = words(doc)
    if len(given) > len(defaults):
        stop("too many numbers: " + " ".join(given), doc)
    for place, word in enumerate(given):
        lowest = 0 if place == len(defaults) - 1 > 0 else least
        if not word.isdecimal() or int(word) < lowest:
            stop("not a whole number from %d on: %s" % (lowest, word), doc)
    return [int(word) for word in given] + list(defaults[len(given):])
