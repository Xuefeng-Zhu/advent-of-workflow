"""Check the saved results against the fixed challenge inputs."""
import json
from pathlib import Path


def read(number, name="result"):
    folder = Path(__file__).parent / f"challenge-{number:02}"
    assert any(folder.glob("*.png")) or any(folder.glob("*.jpg")), folder
    return json.loads((folder / f"{name}.json").read_text())


letter = read(1, "output")
assert (letter["niceScore"], letter["giftCode"]) == (92, "GIFT-BIK-0042")
crate = read(2)
assert (crate["totalWeightGrams"], crate["built"], crate["defective"]) == (5000, 5, ["YOYO"])
for name, budget in [("operator", 0), ("timeout", 100)]:
    verdict = read(3, name)
    assert (verdict["decider"], verdict["giftBudget"], verdict["score"]) == (name, budget, 50)
monitor = read(4)
assert (monitor["cyclesRun"], monitor["alertCount"], monitor["status"]) == (4, 2, "flight-ready")
assert [a["value"] for a in monitor["alerts"]] == [91, 455]
assert (read(5)["totalHouseholds"], read(5)["totalSleighLoads"]) == (405, 10)
bank = read(6)
assert bank["totalAttempts"] == 11 and bank["worn"] == ["T1", "T3", "T5"]
assert bank["replacement"]["reason"] == "supplier closed"
assert read(7)["compensations"] == ["release_sleigh_bay", "release_wrapping_line", "release_stock"]
for name in ("original", "rerun"):
    launch = read(8, name)["output"]
    assert launch["stagesCompleted"] == 4 and launch["status"] == "launched"
for version in ("v1", "v2"):
    assert (read(9, version)["version"], read(9, version)["totalLegs"]) == (version, 7)
assert read(9, "v2")["airspace"] == "clear"
batch = read(10)
assert (batch["totalItems"], batch["totalWeightGrams"]) == (12, 10600)
assert [c["totalWeightGrams"] for c in batch["crates"]] == [4050, 2350, 4200]
shipment = read(11)
assert shipment["paintAttempts"] == 4 and shipment["carrier"] == "polar-express"
assert all(t["paintedBy"] == "southern-workshop" for t in shipment["toys"])
assert shipment["qualityCheck"] == {"passed": True, "checkedBy": "southern-workshop"}
launch = read(12)
assert [d["sleighLoads"] for d in launch["districts"]] == [3, 2, 5]
assert (launch["totalSleighLoads"], launch["fuelKg"], launch["fueledBy"], launch["status"]) == (10, 900, "hangar", "launched")
for number in (11, 12):
    assert (Path(__file__).parent / f"challenge-{number:02}" / "apps.jpg").is_file()
print("All twelve recorded challenge results checked.")
