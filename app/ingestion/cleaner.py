import re                  # regular expressions
import unicodedata         # Unicode normalisation


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)    # e.g. the single "ﬁ" glyph -> "fi"
    text = text.replace("\x00", "")               # drop null characters
    text = text.replace("\r\n", "\n").replace("\r", "\n")   # one newline style
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # rejoin "manage-\nment"
    text = re.sub(r"[ \t]+", " ", text)           # many spaces/tabs -> one space
    text = re.sub(r" ?\n ?", "\n", text)          # trim spaces around newlines
    text = re.sub(r"\n{3,}", "\n\n", text)        # at most one blank line
    return text.strip()                           # trim both ends