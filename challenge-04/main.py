from datetime import timedelta
from dapr.ext.workflow import WorkflowRuntime

runtime = WorkflowRuntime()
READINGS = {"Comet": [(62, 310, False), (91, 320, False),
                      (70, 455, False), (66, 300, True)]}


@runtime.activity()
def read_telemetry(ctx, request):
    row = READINGS[request["reindeer"]][request["cycle"] - 1]
    return dict(zip(("heartRate", "harnessTension", "flightReady"), row))


@runtime.workflow()
def monitor(ctx, state):
    cycle = state["cycle"]
    reading = yield ctx.call_activity(read_telemetry, input=dict(
        reindeer=state["reindeer"], cycle=cycle))
    alerts = list(state["alerts"])
    for metric, limit in (("heartRate", 85), ("harnessTension", 400)):
        if reading[metric] > limit:
            alerts.append(dict(cycle=cycle, metric=metric, value=reading[metric]))
    if reading["flightReady"] or cycle >= state["cycleBudget"]:
        return dict(cyclesRun=cycle, alertCount=len(alerts), alerts=alerts,
                    status="flight-ready" if reading["flightReady"] else "budget-exhausted")
    yield ctx.create_timer(timedelta(seconds=2))
    ctx.continue_as_new(dict(state, cycle=cycle + 1, alerts=alerts))


workflow = monitor
