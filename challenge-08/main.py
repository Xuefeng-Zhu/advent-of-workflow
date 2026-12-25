import json
from datetime import timedelta
from typing import Literal
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime

runtime = WorkflowRuntime()
api = FastAPI()


@runtime.workflow()
def stage(ctx, name):
    return {"stage": name, "status": "complete"}


@runtime.workflow()
def launch(ctx, mission):
    completed = []
    for index, name in enumerate(mission["stages"]):
        if index:
            ctx.set_custom_status("hold")
            yield ctx.create_timer(timedelta(seconds=mission["holdSeconds"]))
        completed.append((yield ctx.call_child_workflow(stage, input=name)))
    ctx.set_custom_status("awaiting decision")
    decision = yield ctx.wait_for_external_event("go-no-go")
    status = "scrubbed"
    if decision["decision"] == "go":
        completed.append((yield ctx.call_child_workflow(stage, input="ignite")))
        status = "launched"
    ctx.set_custom_status(status)
    return dict(status=status, stages=completed, stagesCompleted=len(completed))


class Mission(BaseModel):
    missionId: str
    stages: list[str] = Field(min_length=1)
    holdSeconds: int = Field(gt=0)


def receipt(request, instance):
    return dict(instance=instance, url=str(request.url_for("status", instance=instance)))


@api.post("/launch", status_code=202)
def start(request: Request, mission: Mission):
    return receipt(request, client.schedule_new_workflow(launch, input=mission.model_dump()))


@api.get("/launch/{instance}")
def status(instance: str):
    state = client.get_workflow_state(instance, fetch_payloads=True)
    if state is None:
        raise HTTPException(404)
    return dict(state=state.runtime_status.name, phase=state.serialized_custom_status,
                output=json.loads(state.serialized_output or "null"))


@api.post("/launch/{instance}/go-no-go")
def decide(instance: str, decision: Literal["go", "no-go"]):
    client.raise_workflow_event(instance, "go-no-go", data={"decision": decision})


@api.post("/launch/{instance}/rerun", status_code=202)
def rerun(request: Request, instance: str, event: int):
    new_id = client.rerun_workflow_from_event(instance, event, new_instance_id=uuid4().hex)
    return receipt(request, new_id)


@api.post("/launch/{instance}/{action}")
def manage(instance: str, action: Literal["pause", "resume", "terminate", "purge"]):
    operations = {"pause": client.pause_workflow, "resume": client.resume_workflow,
                  "terminate": client.terminate_workflow, "purge": client.purge_workflow}
    operations[action](instance)


if __name__ == "__main__":
    runtime.start()
    client = DaprWorkflowClient()
    try:
        uvicorn.run(api, host="127.0.0.1", port=8133)
    finally:
        client.close()
        runtime.shutdown()
