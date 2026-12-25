from datetime import timedelta
from dapr.ext.workflow import WorkflowRuntime, when_any

runtime = WorkflowRuntime()


@runtime.activity()
def score_conduct(ctx, deeds):
    return sum(deed["points"] for deed in deeds)


@runtime.workflow()
def evaluate_conduct(ctx, child):
    score = yield ctx.call_activity(score_conduct, input=child["deeds"])
    band = "naughty" if score < 40 else "nice" if score > 60 else "grey"
    verdict, decider = band, "automatic"
    if band == "grey":
        event = ctx.wait_for_external_event("verdict")
        timeout = ctx.create_timer(timedelta(seconds=10))
        winner = yield when_any([event, timeout])
        if winner == event:
            verdict, decider = event.get_result()["verdict"], "operator"
        else:
            verdict, decider = "nice", "timeout"
    return dict(score=score, band=band, verdict=verdict, decider=decider,
                giftBudget=100 if verdict == "nice" else 0)


workflow = evaluate_conduct
