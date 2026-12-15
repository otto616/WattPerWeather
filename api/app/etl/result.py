from dataclasses import dataclass, field


@dataclass
class EtlResult:
    fetched: int = 0
    stored: int = 0
    errors: list[str] = field(default_factory=list)

    def merge(self, other: "EtlResult") -> None:
        self.fetched += other.fetched
        self.stored += other.stored
        self.errors.extend(other.errors)
