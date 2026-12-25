from dapr.ext.workflow import WorkflowRuntime, TaskFailedError, when_all
from attempts import increment, policy

runtime = WorkflowRuntime()


class SupplierClosed(Exception):
    pass


@runtime.activity()
def test_tube(ctx, tube):
    attempts = increment(f"{tube['instance']}-{tube['tubeId']}")
    if attempts <= tube["failFirst"]:
        raise RuntimeError("Tube flickered")
    return dict(tubeId=tube["tubeId"], attempts=attempts)


@runtime.activity()
def order_replacement(ctx, order):
    if order["supplier"] == "closed":
        raise SupplierClosed("supplier closed")
    return dict(status="ordered", tubes=order["worn"])


@runtime.workflow()
def test_bank(ctx, bank):
    jobs = [ctx.call_activity(test_tube, input=dict(tube, instance=ctx.instance_id),
                              retry_policy=policy()) for tube in bank["tubes"]]
    results = yield when_all(jobs)
    worn = [t["tubeId"] for t in results if t["attempts"] > 1]
    order = dict(status="unnecessary")
    if worn:
        try:
            order = yield ctx.call_activity(order_replacement, input=dict(
                worn=worn, supplier=bank["supplier"]))
        except TaskFailedError as error:
            if "supplier closed" not in str(error):
                raise
            order = dict(status="failed", reason="supplier closed")
    return dict(tubes=results, worn=worn, wornCount=len(worn), replacement=order,
                totalAttempts=sum(t["attempts"] for t in results))


workflow = test_bank
