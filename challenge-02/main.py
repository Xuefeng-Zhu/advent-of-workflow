from dapr.ext.workflow import WorkflowRuntime, when_all

runtime = WorkflowRuntime()
WEIGHTS = {"TRAIN": 1200, "DOLL": 450, "KITE": 300, "ROBOT": 2100,
           "DRUM": 950, "BLOCKS": 600, "PUZZLE": 350, "YOYO": 80}


@runtime.activity()
def manufacture(ctx, toy):
    return dict(toy=toy, grams=WEIGHTS[toy], defective=toy == "YOYO")


@runtime.workflow()
def assemble(ctx, crate):
    jobs = [ctx.call_activity(manufacture, input=toy) for toy in crate["toys"]]
    toys = yield when_all(jobs)
    built = [toy for toy in toys if not toy["defective"]]
    return dict(crateId=crate["crateId"], total=len(toys), built=len(built),
                defective=[toy["toy"] for toy in toys if toy["defective"]],
                totalWeightGrams=sum(toy["grams"] for toy in built))


workflow = assemble
