import pytest
from plan_and_execute.models import (
    Step,
    CircularDependencyError,
    MissingDependencyError,
    SelfDependencyError
)
from plan_and_execute.executor import Executor
from plan_and_execute.planner import Planner


class TestTopologicalOrder:
    def test_simple_chain_order(self):
        steps = [
            Step(step_id="a", description="First", dependency_ids=[]),
            Step(step_id="b", description="Second", dependency_ids=["a"]),
            Step(step_id="c", description="Third", dependency_ids=["b"]),
        ]
        executor = Executor()
        order = executor._topological_sort(steps)
        
        assert order.index("a") < order.index("b")
        assert order.index("b") < order.index("c")

    def test_parallel_steps_first(self):
        steps = [
            Step(step_id="a", description="Parallel A", dependency_ids=[]),
            Step(step_id="b", description="Parallel B", dependency_ids=[]),
            Step(step_id="c", description="Depends on both", dependency_ids=["a", "b"]),
        ]
        executor = Executor()
        order = executor._topological_sort(steps)
        
        assert "c" not in order[:2]
        assert order.index("a") < order.index("c")
        assert order.index("b") < order.index("c")

    def test_complex_dag_order(self):
        steps = [
            Step(step_id="init", description="Init", dependency_ids=[]),
            Step(step_id="fetch_a", description="Fetch A", dependency_ids=["init"]),
            Step(step_id="fetch_b", description="Fetch B", dependency_ids=["init"]),
            Step(step_id="process", description="Process", dependency_ids=["fetch_a", "fetch_b"]),
            Step(step_id="finalize", description="Finalize", dependency_ids=["process"]),
        ]
        executor = Executor()
        order = executor._topological_sort(steps)
        
        assert order.index("init") < order.index("fetch_a")
        assert order.index("init") < order.index("fetch_b")
        assert order.index("fetch_a") < order.index("process")
        assert order.index("fetch_b") < order.index("process")
        assert order.index("process") < order.index("finalize")

    def test_execution_respects_dependencies(self):
        execution_order = []
        
        class TrackingExecutor(Executor):
            def _execute_step(self, step, inputs):
                execution_order.append(step.step_id)
                return super()._execute_step(step, inputs)
        
        steps = [
            Step(step_id="a", description="A", dependency_ids=[]),
            Step(step_id="b", description="B", dependency_ids=["a"]),
            Step(step_id="c", description="C", dependency_ids=["b"]),
        ]
        
        executor = TrackingExecutor(max_concurrency=1)
        executor.execute(steps)
        
        assert execution_order == ["a", "b", "c"]


class TestDependencyErrorDetection:
    def test_self_dependency_error(self):
        steps = [
            Step(step_id="a", description="Self dep", dependency_ids=["a"]),
        ]
        executor = Executor()
        
        with pytest.raises(SelfDependencyError) as exc_info:
            executor.execute(steps)
        
        assert "a" in str(exc_info.value)
        assert "cannot depend on itself" in str(exc_info.value)

    def test_missing_dependency_error(self):
        steps = [
            Step(step_id="a", description="Exists", dependency_ids=[]),
            Step(step_id="b", description="Missing dep", dependency_ids=["non_existent"]),
        ]
        executor = Executor()
        
        with pytest.raises(MissingDependencyError) as exc_info:
            executor.execute(steps)
        
        assert "b" in str(exc_info.value)
        assert "non_existent" in str(exc_info.value)
        assert "depends on non-existent" in str(exc_info.value)

    def test_simple_circular_dependency(self):
        steps = [
            Step(step_id="a", description="A", dependency_ids=["b"]),
            Step(step_id="b", description="B", dependency_ids=["a"]),
        ]
        executor = Executor()
        
        with pytest.raises(CircularDependencyError) as exc_info:
            executor.execute(steps)
        
        assert "Circular dependency" in str(exc_info.value)
        cycle = exc_info.value.cycle
        assert len(cycle) >= 3
        assert cycle[0] == cycle[-1]

    def test_three_node_cycle(self):
        steps = [
            Step(step_id="a", description="A", dependency_ids=["c"]),
            Step(step_id="b", description="B", dependency_ids=["a"]),
            Step(step_id="c", description="C", dependency_ids=["b"]),
        ]
        executor = Executor()
        
        with pytest.raises(CircularDependencyError):
            executor.execute(steps)

    def test_cycle_with_branch(self):
        steps = [
            Step(step_id="start", description="Start", dependency_ids=[]),
            Step(step_id="a", description="A", dependency_ids=["start"]),
            Step(step_id="b", description="B", dependency_ids=["a"]),
            Step(step_id="c", description="C", dependency_ids=["b", "d"]),
            Step(step_id="d", description="D", dependency_ids=["c"]),
        ]
        executor = Executor()
        
        with pytest.raises(CircularDependencyError):
            executor.execute(steps)

    def test_no_error_on_valid_dag(self):
        steps = [
            Step(step_id="a", description="A", dependency_ids=[]),
            Step(step_id="b", description="B", dependency_ids=["a"]),
            Step(step_id="c", description="C", dependency_ids=["a"]),
            Step(step_id="d", description="D", dependency_ids=["b", "c"]),
        ]
        executor = Executor()
        
        try:
            executor.execute(steps)
        except Exception as e:
            pytest.fail(f"Unexpected error: {e}")


class TestPlannerIntegration:
    def test_planner_generates_valid_steps(self):
        planner = Planner()
        steps = planner.plan("Test task")
        
        assert len(steps) > 0
        
        step_ids = {step.step_id for step in steps}
        for step in steps:
            for dep_id in step.dependency_ids:
                assert dep_id in step_ids, f"Step {step.step_id} depends on missing {dep_id}"

    def test_planner_adds_summary_step(self):
        planner = Planner()
        steps = planner.plan("Test task")
        
        summary_steps = [s for s in steps if s.step_id == "summary"]
        assert len(summary_steps) == 1
        
        summary = summary_steps[0]
        all_other_ids = {s.step_id for s in steps if s.step_id != "summary"}
        assert set(summary.dependency_ids) == all_other_ids

    def test_full_pipeline_executes_successfully(self):
        planner = Planner()
        executor = Executor()
        
        steps = planner.plan("Test task")
        results = executor.execute(steps, initial_input="test input")
        
        assert len(results) == len(steps)
        for step_id, result in results.items():
            assert result.success, f"Step {step_id} failed: {result.error}"
        
        final_answer = executor.get_final_answer(results)
        assert final_answer is not None
        assert "Final Answer" in final_answer
