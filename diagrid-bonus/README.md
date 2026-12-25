# Diagrid Cloud bonus runs (December 24, 2026)

These are genuine workflow graphs from Diagrid Cloud Free, captured from the Monitoring → Workflows instance pages after actual completed runs. All 14 recorded cloud instance outputs were independently read back through Diagrid CLI 2.10.0 and compared with the corresponding archived Dapr OSS outputs at commit `19ba6142c06e96305df5686b4b3c717d2050c84c`. All matched. This is bonus evidence, not a claim of an official pass or award.

All workflows used the same Python Dapr SDK source. The only cloud-specific source adaptation was picking the managed KV component name `kvstore` through an environment variable instead of the default local `statestore` (see [patch](attempts-cloud.patch)). No workflow logic or retry policy changed. Each relevant worker connected with `diagrid dev run --project advent-workflow --id <app-id> --env ADVENT_STATESTORE=kvstore -- python ...` in a dedicated free cloud project.

| Challenge | Workflow / app | Completed instance | Graph | Output |
|---|---|---|---|---|
| 01 (graph) | `process_letter` / `letters` | `b875ebf3116b4e50ab5b8fda5921c4f7` | [Graph](challenge-01/graph.jpg) | [Output](challenge-01/graph-output.json) |
| 02 (graph) | `assemble` / `station` | `2d4f66ee19e8410894db15b083b08923` | [Graph](challenge-02/graph.jpg) | [Output](challenge-02/graph-output.json) |
| 03 (operator) | `evaluate_conduct` / `station` | `e128a5144a864814a8cf7d03df2c8f7e` | [Graph](challenge-03/operator.jpg) | [Output](challenge-03/operator-output.json) |
| 03 (timeout) | `evaluate_conduct` / `station` | `517ca31619914086896d6167b6272027` | [Graph](challenge-03/timeout.jpg) | [Output](challenge-03/timeout-output.json) |
| 04 (graph) | `monitor` / `station` | `65b51000f23546c29a46dbf286d89978` | [Graph](challenge-04/graph.jpg) | [Output](challenge-04/graph-output.json) |
| 05 (graph) | `station_plan` / `station` | `2aacec60e2b4463b92deb763bfaa691e` | [Graph](challenge-05/graph.jpg) | [Output](challenge-05/graph-output.json) |
| 06 (graph) | `test_bank` / `station` | `ec51f4c1b5504a7696e105d03d6cf13d` | [Graph](challenge-06/graph.jpg) | [Output](challenge-06/graph-output.json) |
| 07 (graph) | `book_sleigh` / `station` | `869c6138a7e240cc8c9f17defb22c31f` | [Graph](challenge-07/graph.jpg) | [Output](challenge-07/graph-output.json) |
| 08 (graph) | `launch` / `advent` | `c9f9da81171f4ac08afaf645dd211f63` | [Graph](challenge-08/graph.jpg) | [Output](challenge-08/graph-output.json) |
| 09 (v1) | `route_v1` / `station` | `1a427a055145439e8a4f0928ca8d7f95` | [Graph](challenge-09/v1.jpg) | [Output](challenge-09/v1-output.json) |
| 09 (v2) | `route_v2` / `station` | `79f8049a23434625a00859fb45654c7a` | [Graph](challenge-09/v2.jpg) | [Output](challenge-09/v2-output.json) |
| 10 (graph) | `batch_assembly` / `station` | `aow-10-c73b8e925a1c` | [Graph](challenge-10/graph.jpg) | [Output](challenge-10/graph-output.json) |
| 11 (graph) | `shipment` / `station` | `aow-11-28ffea7548e7` | [Graph](challenge-11/graph.jpg) | [Output](challenge-11/graph-output.json) |
| 12 (graph) | `christmas_launch` / `station` | `aow-12-3e981d2246c9` | [Graph](challenge-12/graph.jpg) | [Output](challenge-12/graph-output.json) |

Challenge 8: HTTP management facade started the launch, paused during the first durable hold, resumed it, and the same cloud instance survived a worker restart before receiving the go-no-go event and completing. Cloud instance retained for evidence; original OSS submission separately documented rerun, terminate and purge.

Challenge 9: v1 started and waited across a restart; v2 started after both versions were registered. Both produced the same expected seven legs, and v2 ran the state-backed retry.

Challenge 10: the Diagrid configuration `power-rationing` was created with `--activity-concurrency-limit assemble=3` and bound to app `station` with `--app-config power-rationing`. The remote configuration and app both returned ready, with `activityConcurrencyLimits: [{name: assemble, maxConcurrent: 3}]`. The graph shows the crate child workflows and the output matches the OSS run.

Challenges 11–12: separate `station` + `southern-workshop` / `hangar` workers connected to the same cloud project, using SDK cross-app calls. Day 12 started, paused, resumed, and received the event through the Diagrid workflow management API. No cleanup removed the histories.

A manifest with observed execution timestamps and graph/output paths is in [runs.json](runs.json).
