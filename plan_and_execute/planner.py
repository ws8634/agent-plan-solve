from typing import List
from .models import Step


class Planner:
    DEFAULT_CONCURRENCY = 3

    def plan(self, task: str) -> List[Step]:
        steps = self._generate_steps(task)
        self._add_summary_step(steps)
        return steps

    def _generate_steps(self, task: str) -> List[Step]:
        return [
            Step(
                step_id="step_1",
                description="Analyze the task and break it down",
                dependency_ids=[]
            ),
            Step(
                step_id="step_2",
                description="Gather necessary information",
                dependency_ids=[]
            ),
            Step(
                step_id="step_3",
                description="Process the gathered information",
                dependency_ids=["step_1", "step_2"]
            ),
            Step(
                step_id="step_4",
                description="Validate the processed results",
                dependency_ids=["step_3"]
            )
        ]

    def _add_summary_step(self, steps: List[Step]) -> None:
        existing_ids = [step.step_id for step in steps]
        summary_step = Step(
            step_id="summary",
            description="Summarize all results and produce final answer",
            dependency_ids=existing_ids
        )
        steps.append(summary_step)

    @property
    def default_concurrency(self) -> int:
        return self.DEFAULT_CONCURRENCY
