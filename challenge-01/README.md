# The Pneumatic Letter Tube

[Challenge 01](https://github.com/diagrid-labs/advent-of-workflow/issues/8)

With Python 3.12 and Dapr 1.19+ initialized locally with an actor state store, run from this directory.

```sh
python -m pip install -r requirements.txt
python -m unittest
dapr run --app-id letters --dapr-grpc-port 50001 -- python main.py
```

Each run creates a fresh workflow. The included event-history.png shows the local SQLite-backed run on 18 December 2026. The three activities each completed once in sequence. The captured output is in output.json.
