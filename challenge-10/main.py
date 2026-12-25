"""Day 10: wide fan-out, runtime-enforced three-activity power budget."""
from dapr.ext.workflow import WorkflowRuntime, when_all
from attempts import increment, policy

runtime = WorkflowRuntime()
WEIGHTS = {"TRAIN": 1200, "DOLL": 450, "KITE": 300, "ROBOT": 2100,
           "DRUM": 950, "BLOCKS": 600, "PUZZLE": 350}


@runtime.activity()
def assemble(ctx, item):
    toy = item["toy"]
    if toy == "ROBOT" and increment(f"day10-{item['instance']}-{toy}") == 1:
        raise RuntimeError("ROBOT assembly failed on first attempt")
    return {"toy": toy, "weightGrams": WEIGHTS[toy]}


@runtime.workflow()
def crate_plan(ctx, crate):
    jobs = [ctx.call_activity(assemble, input={"toy": toy, "instance": ctx.instance_id},
                              retry_policy=policy()) for toy in crate["toys"]]
    items = yield when_all(jobs)
    return {"crateId": crate["crateId"], "itemCount": len(items),
            "totalWeightGrams": sum(item["weightGrams"] for item in items)}


@runtime.workflow()
def batch_assembly(ctx, batch):
    jobs = [ctx.call_child_workflow(crate_plan, input=crate) for crate in batch["crates"]]
    crates = yield when_all(jobs)
    return {"batchId": batch["batchId"], "crates": crates,
            "totalItems": sum(crate["itemCount"] for crate in crates),
            "totalWeightGrams": sum(crate["totalWeightGrams"] for crate in crates)}


workflow = batch_assembly


if __name__ == "__main__":
    from worker import serve
    serve(runtime)
