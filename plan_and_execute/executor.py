from typing import List, Dict, Any, Optional, Set
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import deque
from .models import (
    Step, 
    ExecutionResult, 
    CircularDependencyError,
    MissingDependencyError,
    SelfDependencyError
)


class Executor:
    DEFAULT_CONCURRENCY = 3

    def __init__(self, max_concurrency: Optional[int] = None):
        self.max_concurrency = max_concurrency if max_concurrency is not None else self.DEFAULT_CONCURRENCY

    def execute(self, steps: List[Step], initial_input: Any = None) -> Dict[str, ExecutionResult]:
        self._validate_dependencies(steps)
        execution_order = self._topological_sort(steps)
        step_map = {step.step_id: step for step in steps}
        
        results: Dict[str, ExecutionResult] = {}
        ready_queue: deque = deque()
        in_degree: Dict[str, int] = {}
        reverse_deps: Dict[str, List[str]] = {}

        for step in steps:
            in_degree[step.step_id] = len(step.dependency_ids)
            reverse_deps[step.step_id] = []
            if in_degree[step.step_id] == 0:
                ready_queue.append(step.step_id)

        for step in steps:
            for dep_id in step.dependency_ids:
                if dep_id in reverse_deps:
                    reverse_deps[dep_id].append(step.step_id)

        with ThreadPoolExecutor(max_workers=self.max_concurrency) as pool:
            future_to_step: Dict[Any, str] = {}
            
            while ready_queue or future_to_step:
                while ready_queue and len(future_to_step) < self.max_concurrency:
                    step_id = ready_queue.popleft()
                    step = step_map[step_id]
                    inputs = self._gather_inputs(step, results, initial_input)
                    
                    future = pool.submit(self._execute_step, step, inputs)
                    future_to_step[future] = step_id

                if future_to_step:
                    for future in as_completed(future_to_step):
                        step_id = future_to_step.pop(future)
                        try:
                            result = future.result()
                            results[step_id] = result
                        except Exception as e:
                            results[step_id] = ExecutionResult(
                                step_id=step_id,
                                output=None,
                                success=False,
                                error=str(e)
                            )

                        for dependent_id in reverse_deps.get(step_id, []):
                            in_degree[dependent_id] -= 1
                            if in_degree[dependent_id] == 0:
                                ready_queue.append(dependent_id)
                        break

        return results

    def _validate_dependencies(self, steps: List[Step]) -> None:
        step_ids = {step.step_id for step in steps}
        id_to_step = {step.step_id: step for step in steps}

        for step in steps:
            if step.step_id in step.dependency_ids:
                raise SelfDependencyError(step.step_id)

            for dep_id in step.dependency_ids:
                if dep_id not in step_ids:
                    raise MissingDependencyError(step.step_id, dep_id)

        self._detect_cycles(steps, id_to_step)

    def _detect_cycles(self, steps: List[Step], id_to_step: Dict[str, Step]) -> None:
        WHITE, GRAY, BLACK = 0, 1, 2
        color: Dict[str, int] = {step.step_id: WHITE for step in steps}
        path: List[str] = []

        def dfs(node_id: str) -> bool:
            color[node_id] = GRAY
            path.append(node_id)

            step = id_to_step[node_id]
            for dep_id in step.dependency_ids:
                if color[dep_id] == GRAY:
                    cycle_start = path.index(dep_id)
                    cycle = path[cycle_start:] + [dep_id]
                    raise CircularDependencyError(cycle)
                if color[dep_id] == WHITE:
                    if dfs(dep_id):
                        return True

            color[node_id] = BLACK
            path.pop()
            return False

        for step in steps:
            if color[step.step_id] == WHITE:
                dfs(step.step_id)

    def _topological_sort(self, steps: List[Step]) -> List[str]:
        id_to_step = {step.step_id: step for step in steps}
        in_degree: Dict[str, int] = {step.step_id: len(step.dependency_ids) for step in steps}
        queue: deque = deque()

        for step in steps:
            if in_degree[step.step_id] == 0:
                queue.append(step.step_id)

        result: List[str] = []
        while queue:
            step_id = queue.popleft()
            result.append(step_id)

            for step in steps:
                if step_id in step.dependency_ids:
                    in_degree[step.step_id] -= 1
                    if in_degree[step.step_id] == 0:
                        queue.append(step.step_id)

        return result

    def _gather_inputs(self, step: Step, results: Dict[str, ExecutionResult], initial_input: Any) -> Dict[str, Any]:
        inputs: Dict[str, Any] = {"initial": initial_input}
        
        for dep_id in step.dependency_ids:
            if dep_id in results:
                inputs[dep_id] = results[dep_id].output
        
        return inputs

    def _execute_step(self, step: Step, inputs: Dict[str, Any]) -> ExecutionResult:
        if step.step_id == "summary":
            return self._execute_summary(step, inputs)
        
        input_str = self._format_inputs(inputs)
        output = f"[Step {step.step_id}] {step.description} | Inputs: {input_str}"
        
        return ExecutionResult(
            step_id=step.step_id,
            output=output,
            success=True
        )

    def _execute_summary(self, step: Step, inputs: Dict[str, Any]) -> ExecutionResult:
        step_outputs = []
        for key, value in sorted(inputs.items()):
            if key != "initial" and value is not None:
                step_outputs.append(f"{key}: {value}")
        
        if step_outputs:
            final_output = "Final Answer based on all steps:\n" + "\n".join(step_outputs)
        else:
            final_output = "Final Answer: No step results to summarize."
        
        return ExecutionResult(
            step_id=step.step_id,
            output=final_output,
            success=True
        )

    def _format_inputs(self, inputs: Dict[str, Any]) -> str:
        parts = []
        for key, value in sorted(inputs.items()):
            if value is not None:
                parts.append(f"{key}={str(value)[:50]}")
        return ", ".join(parts) if parts else "None"

    def get_final_answer(self, results: Dict[str, ExecutionResult]) -> Optional[str]:
        if "summary" in results and results["summary"].success:
            return results["summary"].output
        
        all_outputs = []
        for step_id, result in sorted(results.items()):
            if result.success and result.output is not None:
                all_outputs.append(f"[{step_id}] {result.output}")
        
        return "\n".join(all_outputs) if all_outputs else None
