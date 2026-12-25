"""Day 11 station: remote workflow activities, durable shipment event."""
from datetime import timedelta
from dapr.ext.workflow import WorkflowRuntime, when_all, when_any
from attempts import policy
from worker import serve

runtime = WorkflowRuntime()
WORKSHOP = "southern-workshop"


@runtime.workflow()
def shipment(ctx, request):
    jobs = [ctx.call_activity("paint", app_id=WORKSHOP, input={
        "toy": toy, "colour": request["colour"], "instance": ctx.instance_id},
        retry_policy=policy()) for toy in request["toys"]]
    painted = yield when_all(jobs)
    ctx.set_custom_status("awaiting shipment-confirmed")
    event = ctx.wait_for_external_event("shipment-confirmed")
    timer = ctx.create_timer(timedelta(seconds=60))
    winner = yield when_any([event, timer])
    carrier = event.get_result()["carrier"] if winner == event else "unconfirmed"
    check = yield ctx.call_activity("quality-check", app_id=WORKSHOP,
                                    input={"toys": painted, "colour": request["colour"]})
    ctx.set_custom_status("shipment checked")
    return {"shipmentId": request["shipmentId"], "toys": painted,
            "paintAttempts": sum(item["attempts"] for item in painted),
            "carrier": carrier, "qualityCheck": check}


if __name__ == "__main__":
    serve(runtime)
