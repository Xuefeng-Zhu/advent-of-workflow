"""Day 12 capstone: all districts planned before remote fueling and go/no-go."""
from dapr.ext.workflow import WorkflowRuntime, when_all
from worker import serve

runtime = WorkflowRuntime()


@runtime.activity()
def allocate_loads(ctx, district):
    return (district["households"] + 49) // 50


@runtime.activity()
def seal_manifest(ctx, district):
    return "MAN-" + district["district"]


@runtime.workflow()
def prepare_district(ctx, district):
    loads = yield ctx.call_activity(allocate_loads, input=district)
    manifest = yield ctx.call_activity(seal_manifest, input=district)
    return {"district": district["district"], "households": district["households"],
            "sleighLoads": loads, "manifestId": manifest}


@runtime.workflow()
def christmas_launch(ctx, request):
    jobs = [ctx.call_child_workflow(prepare_district, input=district)
            for district in request["districts"]]
    plans = yield when_all(jobs)
    total_loads = sum(plan["sleighLoads"] for plan in plans)
    fuel = yield ctx.call_activity("fuel-sleigh", app_id="hangar", input=total_loads)
    ctx.set_custom_status("awaiting go-no-go")
    decision = yield ctx.wait_for_external_event("go-no-go")
    status = "launched" if decision["decision"] == "go" else "scrubbed"
    ctx.set_custom_status(status)
    return {"launchId": request["launchId"], "districts": plans,
            "totalSleighLoads": total_loads, **fuel, "status": status}


if __name__ == "__main__":
    serve(runtime)
