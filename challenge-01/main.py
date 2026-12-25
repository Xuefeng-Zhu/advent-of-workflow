import json
import re

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime

LETTER = {
    "letterId": "L-0042",
    "child": "Ada",
    "text": "Dear Santa, I would like a Bicycle, a Chemistry Set and a puppy. Love, Ada",
}
CATALOGUE = {"bicycle": "BIK", "chemistry set": "CHM", "kite": "KIT", "puppy": "PUP"}
SCORES = {"Ada": 92, "Bo": 50, "Cy": 31}
runtime = WorkflowRuntime()


@runtime.activity()
def extract_wishes(ctx, letter):
    text = letter["text"].casefold()
    return {
        "child": letter["child"],
        "letterId": letter["letterId"],
        "wishes": [code for name, code in CATALOGUE.items() if name in text],
    }


@runtime.activity()
def check_nice_list(ctx, wishes):
    return {**wishes, "niceScore": SCORES[wishes["child"]]}


@runtime.activity()
def assign_gift(ctx, scored):
    digits = re.sub(r"\D", "", scored["letterId"])
    if scored["niceScore"] < 70:
        gift = f"COAL-{digits}"
    elif scored["wishes"]:
        gift = f"GIFT-{scored['wishes'][0]}-{digits}"
    else:
        raise ValueError("No catalogue wish to assign")
    return {**scored, "giftCode": gift}


@runtime.workflow()
def process_letter(ctx, letter):
    wishes = yield ctx.call_activity(extract_wishes, input=letter)
    scored = yield ctx.call_activity(check_nice_list, input=wishes)
    return (yield ctx.call_activity(assign_gift, input=scored))


if __name__ == "__main__":
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(process_letter, input=LETTER)
        print("Instance", instance, flush=True)
        result = client.wait_for_workflow_completion(instance, timeout_in_seconds=40)
        if not result or not result.serialized_output:
            raise RuntimeError(result.failure_details if result else "No result")
        print(json.dumps(json.loads(result.serialized_output), indent=2))
    finally:
        runtime.shutdown()
