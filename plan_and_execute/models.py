from dataclasses import dataclass, field
from typing import List, Any, Dict


@dataclass
class Step:
    step_id: str
    description: str
    dependency_ids: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not isinstance(self.step_id, str) or not self.step_id.strip():
            raise ValueError("step_id must be a non-empty string")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not isinstance(self.dependency_ids, list):
            raise ValueError("dependency_ids must be a list")
        for dep_id in self.dependency_ids:
            if not isinstance(dep_id, str) or not dep_id.strip():
                raise ValueError("All dependency_ids must be non-empty strings")


class ExecutionResult:
    def __init__(self, step_id: str, output: Any, success: bool = True, error: str = None):
        self.step_id = step_id
        self.output = output
        self.success = success
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "output": self.output,
            "success": self.success,
            "error": self.error
        }


class DependencyError(Exception):
    pass


class CircularDependencyError(DependencyError):
    def __init__(self, cycle: List[str]):
        self.cycle = cycle
        super().__init__(f"Circular dependency detected: {' -> '.join(cycle)}")


class MissingDependencyError(DependencyError):
    def __init__(self, step_id: str, missing_dep_id: str):
        self.step_id = step_id
        self.missing_dep_id = missing_dep_id
        super().__init__(f"Step '{step_id}' depends on non-existent step '{missing_dep_id}'")


class SelfDependencyError(DependencyError):
    def __init__(self, step_id: str):
        self.step_id = step_id
        super().__init__(f"Step '{step_id}' cannot depend on itself")
