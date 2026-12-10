from dataclasses import dataclass


@dataclass(frozen=True)
class Arc:
    source: int
    target: int
    score: float

    @property
    def key(self):
        return self.source, self.target
