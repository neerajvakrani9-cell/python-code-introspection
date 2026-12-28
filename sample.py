"""Small, deterministic example for the interactive tour."""
from statistics import mean


def above_average(scores: list[float]) -> list[float]:
    """Return scores strictly above the mean, keeping their original order."""
    if not scores:
        return []
    cutoff = mean(scores)
    return [score for score in scores if score > cutoff]


class Gradebook:
    """Keep a set of scores for one course."""

    def __init__(self):
        self.scores = []

    def record(self, score: float) -> None:
        """Append a score to the gradebook."""
        self.scores.append(score)

    def leaders(self) -> list[float]:
        return above_average(self.scores)


async def read_scores(stream) -> list[float]:
    """Read one whitespace-separated line of scores from an async stream."""
    return [float(value) for value in (await stream.readline()).split()]
