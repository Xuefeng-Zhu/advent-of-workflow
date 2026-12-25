"""Explicit management client for challenges 10–12; no workflow starts on import."""
import argparse
import json
from pathlib import Path
from dapr.ext.workflow import DaprWorkflowClient

ROOT = Path(__file__).parent
WORKFLOWS = {10: ("batch_assembly", None, None),
             11: ("shipment", "shipment-confirmed", {"carrier": "polar-express"}),
             12: ("christmas_launch", "go-no-go", {"decision": "go"})}


def response(state):
    if state is None:
        raise RuntimeError("Workflow not found")
    return {"status": state.runtime_status.name, "phase": state.serialized_custom_status,
            "output": json.loads(state.serialized_output or "null")}


def run(args):
    workflow, event, payload = WORKFLOWS[args.challenge]
    client = DaprWorkflowClient(host="127.0.0.1", port=str(args.grpc_port))
    try:
        if args.action == "start":
            input_data = json.loads((ROOT / f"challenge-{args.challenge}" / "input.json").read_text())
            print(client.schedule_new_workflow(workflow, input=input_data), flush=True)
            return
        if args.action == "status":
            print(json.dumps(response(client.get_workflow_state(args.instance)), indent=2))
        elif args.action == "signal":
            if event is None:
                raise ValueError("This challenge has no external event")
            client.raise_workflow_event(args.instance, event, data=payload)
            print(f"Raised {event} for {args.instance}")
        elif args.action == "wait":
            state = client.wait_for_workflow_completion(args.instance, timeout_in_seconds=90)
            result = response(state)
            print(json.dumps(result, indent=2))
            if result["status"] != "COMPLETED" or result["output"] is None:
                raise RuntimeError(f"Workflow did not complete: {result['status']}")
            (ROOT / f"challenge-{args.challenge}" / "result.json").write_text(
                json.dumps(result["output"], indent=2) + "\n")
        else:
            operations = {"pause": client.pause_workflow, "resume": client.resume_workflow,
                          "terminate": client.terminate_workflow, "purge": client.purge_workflow}
            operations[args.action](args.instance)
            print(f"{args.action}: {args.instance}")
    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("challenge", type=int, choices=WORKFLOWS)
    parser.add_argument("action", choices=["start", "status", "signal", "wait", "pause", "resume",
                                          "terminate", "purge"])
    parser.add_argument("instance", nargs="?")
    parser.add_argument("--grpc-port", type=int, default=50001)
    args = parser.parse_args()
    if args.action != "start" and not args.instance:
        parser.error("instance is required for management actions other than start")
    run(args)
