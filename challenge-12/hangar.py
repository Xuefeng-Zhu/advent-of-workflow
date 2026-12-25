"""Day 12 remote worker: the only owner of the fuel-sleigh activity."""
from dapr.ext.workflow import WorkflowRuntime
from worker import serve

runtime = WorkflowRuntime()


@runtime.activity(name="fuel-sleigh")
def fuel_sleigh(ctx, loads):
    return {"fuelKg": 90 * loads, "fueledBy": "hangar"}


if __name__ == "__main__":
    serve(runtime)
