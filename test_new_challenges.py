"""Offline behavior and orchestration-contract tests (not Dashboard evidence)."""
import importlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent
D10 = importlib.import_module("challenge-10.main")
D11A = importlib.import_module("challenge-11.station")
D11B = importlib.import_module("challenge-11.workshop")
D12A = importlib.import_module("challenge-12.station")
D12B = importlib.import_module("challenge-12.hangar")


def input_for(day):
    return json.loads((ROOT / f"challenge-{day}" / "input.json").read_text())


class Task:
    def __init__(self, kind, name, options, result=None):
        self.kind, self.name, self.options, self.result = kind, name, options, result

    def get_result(self):
        return self.result


class Context:
    instance_id = "fresh-instance"

    def __init__(self):
        self.calls = []
        self.statuses = []

    def schedule(self, kind, name, **options):
        task = Task(kind, getattr(name, "_dapr_alternate_name", name), options)
        self.calls.append(task)
        return task

    def call_activity(self, name, **options):
        return self.schedule("activity", name, **options)

    def call_child_workflow(self, name, **options):
        return self.schedule("child", name, **options)

    def wait_for_external_event(self, name):
        return self.schedule("event", name)

    def create_timer(self, duration):
        return self.schedule("timer", "timeout", duration=duration)

    def set_custom_status(self, status):
        self.statuses.append(status)


def complete(gen, value):
    try:
        gen.send(value)
    except StopIteration as end:
        return end.value
    raise AssertionError("Expected workflow to complete")


class AdventTests(unittest.TestCase):
    def test_10_robot_retry_per_crate_and_catalog(self):
        counters = {}
        def increment(key):
            counters[key] = counters.get(key, 0) + 1
            return counters[key]
        with patch.object(D10, "increment", side_effect=increment):
            fn = D10.assemble.__wrapped__
            for crate in ("child-one", "child-three"):
                payload = {"toy": "ROBOT", "instance": crate}
                with self.assertRaisesRegex(RuntimeError, "first attempt"):
                    fn(None, payload)
                self.assertEqual(fn(None, payload), {"toy": "ROBOT", "weightGrams": 2100})
        self.assertEqual(len(counters), 2)
        for toy, weight in D10.WEIGHTS.items():
            if toy != "ROBOT":
                self.assertEqual(D10.assemble.__wrapped__(None, {"toy": toy})["weightGrams"], weight)

    def test_10_fan_out_and_batch_order(self):
        batch = input_for(10)
        crate_results = []
        with patch.object(D10, "when_all", side_effect=lambda jobs: jobs):
            for crate in batch["crates"]:
                ctx = Context()
                gen = D10.crate_plan.__wrapped__(ctx, crate)
                tasks = next(gen)
                self.assertEqual(len(tasks), len(crate["toys"]))
                self.assertTrue(all(t.options["retry_policy"] is not None for t in tasks))
                self.assertTrue(all(t.options["input"]["instance"] == ctx.instance_id for t in tasks))
                crate_results.append(complete(gen, [{"toy": t, "weightGrams": D10.WEIGHTS[t]}
                                                    for t in crate["toys"]]))
            ctx = Context()
            gen = D10.batch_assembly.__wrapped__(ctx, batch)
            tasks = next(gen)
            self.assertEqual([t.kind for t in tasks], ["child"] * 3)
            result = complete(gen, crate_results)
        self.assertEqual([p["crateId"] for p in result["crates"]], ["C1", "C2", "C3"])
        self.assertEqual((result["totalItems"], result["totalWeightGrams"]), (12, 10600))
        self.assertRegex((ROOT / "challenge-10/config.yaml").read_text(),
                         r"activityConcurrencyLimits:\s+- name: assemble\s+maxConcurrent: 3")

    def test_11_paint_attempts_and_quality(self):
        counts = {}
        def increment(key):
            counts[key] = counts.get(key, 0) + 1
            return counts[key]
        painted = []
        with patch.object(D11B, "increment", side_effect=increment):
            for toy in input_for(11)["toys"]:
                payload = {"toy": toy, "colour": "red", "instance": "ship-workflow"}
                if toy == "KITE":
                    with self.assertRaises(RuntimeError):
                        D11B.paint.__wrapped__(None, payload)
                painted.append(D11B.paint.__wrapped__(None, payload))
        self.assertEqual(sum(p["attempts"] for p in painted), 4)
        self.assertEqual(D11B.quality_check.__wrapped__(None, {"toys": painted, "colour": "red"}),
                         {"passed": True, "checkedBy": "southern-workshop"})
        self.assertFalse(D11B.quality_check.__wrapped__(None, {"toys": painted, "colour": "blue"})["passed"])

    def test_11_event_and_timeout_both_schedule_remote_quality(self):
        request = input_for(11)
        painted = [{"toy": toy, "colour": "red", "attempts": 2 if toy == "KITE" else 1,
                    "paintedBy": "southern-workshop"} for toy in request["toys"]]
        for confirmed in (True, False):
            ctx = Context()
            with patch.object(D11A, "when_all", side_effect=lambda jobs: jobs), \
                    patch.object(D11A, "when_any", side_effect=lambda jobs: jobs):
                gen = D11A.shipment.__wrapped__(ctx, request)
                jobs = next(gen)
                self.assertEqual(len(jobs), 3)
                self.assertTrue(all(t.name == "paint" and t.options["app_id"] == "southern-workshop"
                                    and t.options["retry_policy"] for t in jobs))
                event, timer = gen.send(painted)
                self.assertEqual((event.name, timer.kind), ("shipment-confirmed", "timer"))
                event.result = {"carrier": "polar-express"}
                quality = gen.send(event if confirmed else timer)
                self.assertEqual((quality.name, quality.options["app_id"]),
                                 ("quality-check", "southern-workshop"))
                result = complete(gen, {"passed": True, "checkedBy": "southern-workshop"})
                self.assertEqual((result["paintAttempts"], result["carrier"]),
                                 (4, "polar-express" if confirmed else "unconfirmed"))

    def test_12_chain_parallel_children_and_hangar(self):
        request = input_for(12)
        districts = []
        for district in request["districts"]:
            gen = D12A.prepare_district.__wrapped__(Context(), district)
            self.assertEqual(next(gen).name, "allocate_loads")
            loads = D12A.allocate_loads.__wrapped__(None, district)
            self.assertEqual(gen.send(loads).name, "seal_manifest")
            districts.append(complete(gen, D12A.seal_manifest.__wrapped__(None, district)))
        for decision, expected_status in (("go", "launched"), ("no-go", "scrubbed")):
            ctx = Context()
            with patch.object(D12A, "when_all", side_effect=lambda jobs: jobs):
                gen = D12A.christmas_launch.__wrapped__(ctx, request)
                jobs = next(gen)
                self.assertEqual([t.kind for t in jobs], ["child"] * 3)
                fuel = gen.send(districts)
                self.assertEqual((fuel.name, fuel.options["app_id"], fuel.options["input"]),
                                 ("fuel-sleigh", "hangar", 10))
                event = gen.send(D12B.fuel_sleigh.__wrapped__(None, 10))
                self.assertEqual(event.name, "go-no-go")
                self.assertEqual(ctx.statuses[-1], "awaiting go-no-go")
                result = complete(gen, {"decision": decision})
            self.assertEqual((result["totalSleighLoads"], result["fuelKg"], result["fueledBy"], result["status"]),
                             (10, 900, "hangar", expected_status))
            self.assertEqual([d["sleighLoads"] for d in result["districts"]], [3, 2, 5])


if __name__ == "__main__":
    unittest.main()
