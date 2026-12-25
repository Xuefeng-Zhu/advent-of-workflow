import json
from pathlib import Path
import sys
import time
from dapr.ext.workflow import WorkflowRuntime, DaprWorkflowClient

runtime = WorkflowRuntime()
root = Path(__file__).parent


@runtime.activity()
def plan_region(ctx, region):
    legs = {"north": 4, "east": 3, "south": 5, "west": 2}
    return dict(region=region, legs=legs[region])


@runtime.workflow()
def route_v1(ctx, request):
    ctx.set_custom_status("waiting for dispatch")
    yield ctx.wait_for_external_event("dispatch")
    plans = []
    for region in request["regions"]:
        plans.append((yield ctx.call_activity(plan_region, input=region)))
    return dict(version="v1", regions=plans, totalLegs=sum(p["legs"] for p in plans))


def start(client, workflow):
    instance = client.schedule_new_workflow(workflow, input=json.loads((root / "input.json").read_text()))
    print(instance, flush=True)
    for _ in range(100):
        state = client.get_workflow_state(instance)
        if state and state.serialized_custom_status == "waiting for dispatch":
            return instance
        time.sleep(0.1)
    raise RuntimeError("Dispatch wait not reached")


if __name__ == "__main__":
    if sys.argv[1] == "upgrade":
        from .upgrade import register_v2
        current = register_v2(runtime, plan_region)
    else:
        current = route_v1
    runtime.start()
    client = DaprWorkflowClient()
    try:
        new = start(client, current)
        if current == route_v1:
            print("Waiting on v1. Restart with upgrade and the ID above.")
        else:
            for instance in [sys.argv[2], new]:
                client.raise_workflow_event(instance, "dispatch", data={})
                state = client.wait_for_workflow_completion(instance, timeout_in_seconds=30)
                result = json.loads(state.serialized_output)
                print(result)
                (root / (result["version"] + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    finally:
        client.close()
        runtime.shutdown()
