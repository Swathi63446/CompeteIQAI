from pydantic import BaseModel, Field


class CompetitorProfile(BaseModel):
    name: str = Field(description="Competitor product or company name")
    url: str = Field(description="Primary website URL")
    pricing_summary: str = Field(
        description="Pricing tiers, free plan availability, and key rates"
    )
    core_features: list[str] = Field(
        description="Top 3-5 differentiating product features"
    )
    positioning_gap: str = Field(
        description="Where our product can out-position or beat them"
    )


class BacklogTask(BaseModel):
    title: str = Field(description="Actionable Linear issue title")
    description: str = Field(
        description="Detailed acceptance criteria and competitive context"
    )
    priority: int = Field(
        ge=1,
        le=4,
        description="Linear priority: 1=Urgent, 2=High, 3=Medium, 4=Low",
    )


class CompetitiveIntelReport(BaseModel):
    market_overview: str = Field(
        description="Executive summary of the competitive landscape"
    )
    competitors: list[CompetitorProfile] = Field(
        description="Analyzed competitors"
    )
    recommended_actions: list[BacklogTask] = Field(
        description="3-5 strategic backlog tasks"
    )
    slack_digest: str = Field(
        description="Concise bulleted summary formatted for #all-launchlens"
    )