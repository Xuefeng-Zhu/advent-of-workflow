# Advent of Workflow 2026

Python solutions for [Diagrid's challenges](https://github.com/diagrid-labs/advent-of-workflow/issues). Each folder contains the implementation, recorded JSON output and Dev Dashboard screenshots from December 18 (days 1–9) or December 24 (days 10–12). The runs used open source Dapr with SQLite.

## Reproduce the runs

Use Python 3.12, Dapr 1.19 or newer and an initialized local Dapr environment with an actor state store named `statestore`. Run one worker at a time from this directory.

```sh
python -m pip install -r requirements.txt
dapr run --app-id letters -- python challenge-01/main.py
for i in 2 3 4 5 6 7; do
  dapr run --app-id station -- python runner.py "$i"
done
```

The runner writes fresh results to the corresponding folders. For challenge 3 it sends an operator verdict on the first run and lets the second time out. Challenges 6, 7 and 9 share the retry policy in attempts.py. Expect intentional failures in the logs.

| Challenge | Pattern | Recorded result |
|---|---|---|
| [01](challenge-01/) | Activity chain | Ada scored 92 and received GIFT-BIK-0042 |
| [02](challenge-02/) | Parallel assembly | 5 built, YOYO defective, 5,000 g |
| [03](challenge-03/) | Event versus timer | Operator budget 0, timeout budget 100 |
| [04](challenge-04/) | Continue as new | Flight-ready after 4 cycles with 2 alerts |
| [05](challenge-05/) | Child workflows | 405 households, 10 sleigh loads |
| [06](challenge-06/) | Persistent retry counts | 11 attempts, 3 worn tubes, supplier closed |
| [07](challenge-07/) | Compensation | 3 releases in reverse order |
| [08](challenge-08/) | HTTP management | 4 stages on each launch |
| [09](challenge-09/) | Side-by-side versions | 7 legs on both versions |
| [10](challenge-10/) | Nested fan-out, concurrency and retry | 12 items, 10,600 g |
| [11](challenge-11/) | Cross-app activities and external event | 4 paint attempts; polar-express |
| [12](challenge-12/) | Cross-app workflow orchestration and management | 10 sleigh loads, 900 kg, launched |

## Mission Control

Run `dapr run --app-id advent -- python challenge-08/main.py`. Open http://127.0.0.1:8133/docs to exercise the API. Use the supplied input.json for POST /launch. GET the returned URL for status and append the action paths below to that URL for POST requests.

The original launch f728419868cf490f883ad79f0d2cdba7 returned HTTP 202. During the first hold I called /pause, verified SUSPENDED, called /resume and checked status until the decision wait. I sent /go-no-go?decision=go and verified four stages. I called /rerun?event=2 from the first timer and sent go again to e8ef18129b1049deb273ff33fc9b708a. Both runs launched. I captured both histories before calling /purge on each. I exercised /terminate on a separate launch during its hold so the two required launches could finish. I verified TERMINATED and purged that test too. All three status URLs then returned 404.

## Firmware upgrade

Keep the same Dapr app ID and persistent store across both invocations. Replace OLD_ID with the first command's printed ID.

```sh
dapr run --app-id station -- python -m challenge-09.main initial
dapr run --app-id station -- python -m challenge-09.main upgrade OLD_ID
```

I started afefde0191524c15937fd95730226dce with only v1 registered and stopped the worker while it waited for dispatch. I added upgrade.py and restarted with both versions registered. The new instance 557f73490fd8439e9d0d3a29eafa6991 started on v2 before I sent dispatch to either instance. The first used direct activities. The second used children and retried the airspace check. The dashboard's custom status shows the last checkpoint set before dispatch. ExecutionCompleted and the output show the final result.
## Remaining challenges (10–12)

Days 10–12 are implemented in `challenge-10/`, `challenge-11/` and `challenge-12/`. Current run instructions and evidence status are in [DAYS-10-12.md](DAYS-10-12.md). The original nine archived results remain unchanged.
