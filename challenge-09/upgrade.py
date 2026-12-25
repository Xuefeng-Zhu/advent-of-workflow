from attempts import increment, policy


def register_v2(runtime, plan_region):
    @runtime.activity()
    def check_airspace(ctx, instance):
        if increment("airspace-" + instance) == 1:
            raise RuntimeError("Airspace check temporarily unavailable")
        return "clear"

    @runtime.workflow()
    def region_plan(ctx, region):
        return (yield ctx.call_activity(plan_region, input=region))

    @runtime.workflow()
    def route_v2(ctx, request):
        ctx.set_custom_status("waiting for dispatch")
        yield ctx.wait_for_external_event("dispatch")
        plans = []
        for region in request["regions"]:
            plans.append((yield ctx.call_child_workflow(region_plan, input=region)))
        clearance = yield ctx.call_activity(check_airspace, input=ctx.instance_id,
                                            retry_policy=policy())
        return dict(version="v2", regions=plans, airspace=clearance,
                    totalLegs=sum(p["legs"] for p in plans))

    return route_v2
