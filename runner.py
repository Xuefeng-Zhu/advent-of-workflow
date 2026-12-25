"""Run one challenge at a time against a local Dapr sidecar."""
import importlib
import json
from pathlib import Path
import sys
import time

from dapr.ext.workflow import DaprWorkflowClient


def run(number):
    root = Path(f"challenge-{number:02}")
    app = importlib.import_module(root.name + ".main")
    payload = json.loads((root / "input.json").read_text())
    app.runtime.start()
    client = DaprWorkflowClient()
    try:
        for label in (["operator", "timeout"] if number == 3 else ["result"]):
            instance = client.schedule_new_workflow(app.workflow, input=payload)
            print(number, label, instance, flush=True)
            if label == "operator":
                client.wait_for_workflow_start(instance, timeout_in_seconds=10)
                time.sleep(1)  # Simulate an operator outside the workflow.
                client.raise_workflow_event(instance, "verdict", data={"verdict": "naughty"})
            state = client.wait_for_workflow_completion(instance, timeout_in_seconds=90)
            if not state or not state.serialized_output:
                raise RuntimeError(state.failure_details if state else "Timed out")
            output = json.loads(state.serialized_output)
            print(output, flush=True)
            (root / f"{label}.json").write_text(json.dumps(output, indent=2) + "\n")
    finally:
        client.close()
        app.runtime.shutdown()


if __name__ == "__main__":
    run(int(sys.argv[1]))
