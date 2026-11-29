"""Turns a stream of speech-to-text transcripts into a stable word list for the agent.

Streaming recognisers revise their partial transcripts as more audio arrives. The agent must
see each word once and in order, so a word is released only when it has stayed the same in the
same position across `confirmations` consecutive partials, or when its segment is committed
(final). If a committed transcript rewrites a word that was already released, the stabiliser
reports a rewind so the caller replays the agent from the corrected word list.
"""
import re
from dataclasses import dataclass, field

from .normalise import normalise_token

FILLERS = {"um", "uh", "umm", "uhh", "hmm", "hm", "er", "erm", "ah"}
_PUNCT_ONLY = re.compile(r"^[\W_]+$", re.UNICODE)


def normalise_words(text: str) -> list[str]:
    """Split a transcript into words the agent can read. Keeps punctuation attached (the agent
    uses commas and full stops as phrase boundaries) and drops pure hesitation sounds."""
    out = []
    for w in (text or "").split():
        bare = w.strip(".,!?;:").lower()
        if not bare and _PUNCT_ONLY.match(w):
            if out:
                out[-1] = out[-1] + w
            continue
        if bare in FILLERS:
            continue
        out.append(normalise_token(w)[0])
    return out


@dataclass
class Update:
    stable: list[str]          # every released word so far
    new_words: list[str]       # released by this call
    partial_tail: list[str]    # words heard but not yet released
    rewind: bool = False       # an already released word changed


@dataclass
class Stabilizer:
    confirmations: int = 2
    committed: list[str] = field(default_factory=list)   # words from finished segments
    released: list[str] = field(default_factory=list)    # words given to the agent
    _last_partial: list[str] = field(default_factory=list)
    _streak: list[int] = field(default_factory=list)

    def partial(self, text: str) -> Update:
        words = normalise_words(text)
        streak = []
        for i, w in enumerate(words):
            same = i < len(self._last_partial) and self._last_partial[i] == w
            prev = self._streak[i] if i < len(self._streak) and same else 0
            streak.append(prev + 1 if same else 1)
        self._last_partial, self._streak = words, streak
        # a word is stable if it and every word before it reached the confirmation count;
        # the last word of a partial is never stable (it may still be growing)
        k = 0
        while k < len(words) - 1 and streak[k] >= self.confirmations:
            k += 1
        candidate = self.committed + words[:k]
        return self._release(candidate, self.committed + words)

    def final(self, text: str) -> Update:
        words = normalise_words(text)
        self.committed = self.committed + words
        self._last_partial, self._streak = [], []
        return self._release(self.committed, self.committed)

    def _release(self, candidate: list[str], heard: list[str]) -> Update:
        rewind = False
        # released words must stay a prefix of what we now believe
        common = 0
        while common < len(self.released) and common < len(candidate) and self.released[common] == candidate[common]:
            common += 1
        if common < len(self.released):
            if len(candidate) >= len(self.released) or candidate is self.committed:
                rewind = True
                self.released = list(candidate)
                return Update(list(self.released), [], heard[len(self.released):], rewind=True)
            # candidate is shorter (a partial dropped words): keep what was released
            return Update(list(self.released), [], heard[len(self.released):])
        new = candidate[len(self.released):]
        self.released = list(candidate)
        return Update(list(self.released), new, heard[len(self.released):], rewind=rewind)

    def reset(self) -> None:
        self.committed, self.released, self._last_partial, self._streak = [], [], [], []
