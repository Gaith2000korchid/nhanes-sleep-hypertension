"""Fixed CDC/NCHS source catalogue for the 2017–2018 public release."""

from dataclasses import dataclass

BASE_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles"
CYCLE = "2017-2018"


@dataclass(frozen=True)
class Source:
    name: str
    expected_rows: int
    required_columns: tuple[str, ...]

    @property
    def filename(self) -> str:
        return f"{self.name}.xpt"

    @property
    def url(self) -> str:
        return f"{BASE_URL}/{self.filename}"

    @property
    def codebook(self) -> str:
        return f"{BASE_URL}/{self.name}.htm"


# Expected rows are independently documented in the CDC codebook frequencies.
SOURCES = (
    Source(
        "DEMO_J", 9254,
        ("SEQN", "RIDAGEYR", "RIAGENDR", "RIDRETH3", "DMDEDUC2", "INDFMPIR",
         "WTMEC2YR", "SDMVSTRA", "SDMVPSU", "RIDSTATR", "RIDEXPRG"),
    ),
    Source("SLQ_J", 6161, ("SEQN", "SLD012", "SLD013")),
    Source(
        "BPX_J", 8704,
        ("SEQN", "BPXSY1", "BPXSY2", "BPXSY3", "BPXSY4",
         "BPXDI1", "BPXDI2", "BPXDI3", "BPXDI4"),
    ),
    Source("BPQ_J", 6161, ("SEQN", "BPQ020", "BPQ040A", "BPQ050A")),
    Source("BMX_J", 8704, ("SEQN", "BMXBMI")),
    Source("SMQ_J", 6724, ("SEQN", "SMQ020", "SMQ040")),
)
