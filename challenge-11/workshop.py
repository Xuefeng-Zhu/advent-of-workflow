"""Day 11 worker: activities registered ONLY on southern-workshop."""
from dapr.ext.workflow import WorkflowRuntime
from attempts import increment
from worker import serve

runtime = WorkflowRuntime()


@runtime.activity()
def paint(ctx, item):
    attempts = increment(f"day11-{item['instance']}-{item['toy']}")
    if item["toy"] == "KITE" and attempts == 1:
        raise RuntimeError("KITE needs a second paint attempt")
    return {"toy": item["toy"], "colour": item["colour"],
            "paintedBy": "southern-workshop", "attempts": attempts}


@runtime.activity(name="quality-check")
def quality_check(ctx, request):
    return {"passed": all(toy["colour"] == request["colour"] for toy in request["toys"]),
            "checkedBy": "southern-workshop"}


if __name__ == "__main__":
    serve(runtime)
