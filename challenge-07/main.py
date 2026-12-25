from dapr.ext.workflow import WorkflowRuntime, TaskFailedError
from attempts import policy

runtime = WorkflowRuntime()


@runtime.activity()
def reserve_stock(ctx, booking):
    return dict(toy=booking["toy"], quantity=booking["quantity"])


@runtime.activity()
def reserve_wrapping_line(ctx, booking):
    return booking["wrappingLine"]


@runtime.activity()
def reserve_sleigh_bay(ctx, booking):
    return booking["sleighBay"]


@runtime.activity()
def assign_pilot(ctx, booking):
    if not booking["pilotAvailable"]:
        raise RuntimeError("Pilot unavailable")
    return booking["pilot"]


@runtime.activity()
def release_stock(ctx, stock):
    return dict(released=stock)


@runtime.activity()
def release_wrapping_line(ctx, line):
    return dict(released=line)


@runtime.activity()
def release_sleigh_bay(ctx, bay):
    return dict(released=bay)


@runtime.workflow()
def book_sleigh(ctx, booking):
    completed, undo, releases = [], [], []
    for reserve, release in [(reserve_stock, release_stock),
                             (reserve_wrapping_line, release_wrapping_line),
                             (reserve_sleigh_bay, release_sleigh_bay),
                             (assign_pilot, None)]:
        try:
            receipt = yield ctx.call_activity(reserve, input=booking, retry_policy=policy())
        except TaskFailedError:
            for action, previous in reversed(undo):
                yield ctx.call_activity(action, input=previous)
                releases.append(action.__name__)
            return dict(status="compensated", failed=reserve.__name__, completed=completed,
                        compensations=releases, compensationsRun=len(releases))
        completed.append(reserve.__name__)
        if release:
            undo.append((release, receipt))
    return dict(status="booked", completed=completed, compensationsRun=0)


workflow = book_sleigh
