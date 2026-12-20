from typing_extensions import TypedDict
from src.schemas.models import CompetitiveIntelReport


class LaunchLensState(TypedDict):
    product_idea: str
    research_notes: str
    report: CompetitiveIntelReport | None
    publish_log: str