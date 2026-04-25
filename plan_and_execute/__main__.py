import sys
from .planner import Planner
from .executor import Executor
from .models import Step


def main():
    if len(sys.argv) > 1:
        task = " ".join(sys.argv[1:])
    else:
        task = "Write a comprehensive report about climate change impacts"
    
    print("=" * 60)
    print(f"Task: {task}")
    print("=" * 60)
    print()
    
    planner = Planner()
    executor = Executor(max_concurrency=planner.default_concurrency)
    
    print("[Phase 1] Planning...")
    steps = planner.plan(task)
    print(f"Generated {len(steps)} steps:")
    for step in steps:
        deps = f" -> depends on {step.dependency_ids}" if step.dependency_ids else " (no dependencies, can run in parallel)"
        print(f"  - [{step.step_id}] {step.description}{deps}")
    print()
    
    print("[Phase 2] Executing...")
    results = executor.execute(steps, initial_input=f"Original task: {task}")
    
    print("Execution results:")
    for step_id, result in sorted(results.items()):
        status = "SUCCESS" if result.success else "FAILED"
        print(f"  [{status}] {step_id}")
        if result.output:
            print(f"      Output: {str(result.output)[:100]}...")
        if result.error:
            print(f"      Error: {result.error}")
    print()
    
    print("[Phase 3] Final Answer:")
    final_answer = executor.get_final_answer(results)
    if final_answer:
        print(final_answer)
    else:
        print("No final answer generated.")
    print()
    
    print("=" * 60)
    print("Execution complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
