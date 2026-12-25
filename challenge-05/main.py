from dapr.ext.workflow import WorkflowRuntime, when_all

runtime = WorkflowRuntime()


@runtime.activity()
def load_roster(ctx, district):
    return district["households"]


@runtime.activity()
def allocate_capacity(ctx, households):
    return (households + 49) // 50


@runtime.activity()
def seal_manifest(ctx, plan):
    return "MAN-" + plan["district"]


@runtime.workflow()
def district_plan(ctx, district):
    count = yield ctx.call_activity(load_roster, input=district)
    loads = yield ctx.call_activity(allocate_capacity, input=count)
    plan = dict(district=district["district"], households=count, sleighLoads=loads)
    plan["manifestId"] = yield ctx.call_activity(seal_manifest, input=plan)
    return plan


@runtime.workflow()
def station_plan(ctx, request):
    jobs = [ctx.call_child_workflow(district_plan, input=d) for d in request["districts"]]
    plans = yield when_all(jobs)
    return dict(planId=request["planId"], districts=plans,
                totalHouseholds=sum(p["households"] for p in plans),
                totalSleighLoads=sum(p["sleighLoads"] for p in plans))


workflow = station_plan
