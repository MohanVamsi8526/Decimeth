
from pydantic import BaseModel


class AffectedFile(BaseModel):

    file: str
    impact_type: str
    reason: str
    affected_components: list[str]
    recommended_changes: list[str]


class ImplementationStep(BaseModel):

    step_number: int
    title: str
    description: str
    files: list[str]


class EngineeringRisk(BaseModel):

    risk: str
    severity: str
    mitigation: str


class TestingStrategy(BaseModel):

    unit_tests: list[str]
    integration_tests: list[str]
    regression_tests: list[str]


class EffortEstimate(BaseModel):

    complexity: str
    estimated_hours_min: int
    estimated_hours_max: int
    justification: str


class EngineeringDecisionReport(BaseModel):

    decision_summary: str

    technical_objective: str

    impact_summary: str

    affected_files: list[AffectedFile]

    implementation_plan: list[ImplementationStep]

    effort_estimation: EffortEstimate

    risks: list[EngineeringRisk]

    recommendations: list[str]

    testing_strategy: TestingStrategy

    deployment_strategy: list[str]

    assumptions: list[str]

    limitations: list[str]
