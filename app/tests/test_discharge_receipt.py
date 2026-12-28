"""A clinician verifies a previous send in the simulator without issuing a duplicate."""
from test_step6_episodes import branch, count, monday, record, told, two, words, worked


def test_existing_delivery_has_requirements_and_does_not_send_or_close_the_call(a, monday):
    key, episode = next((key, row) for key, row in sorted(worked(a, "way-out").items(), reverse=True)
                        if row["stage"] == "watching" and {"Summary to the doctor", "The call after discharge"}
                        <= {item["what"] for item in row["open"]})
    pid, url = episode["patient"], f"/episodes/{key}"
    manager, other = two(a, "Patient care manager", branch(a, pid))
    receipt = url + "/receipt"
    data = dict(day=episode["end"], recipient="Example practice", reference="SIM-900")
    assert "Record prior delivery" in words(manager, url + "/transition")
    assert "between discharge and today" in told(manager, manager.post(receipt, **dict(data, day="2026-05-26")))
    assert "transmission reference" in told(manager, manager.post(receipt, **dict(data, reference=" ")))
    assert not record(a, "documents", key + "-SUMMARY-RECEIPT")
    assert "Delivery recorded" in told(manager, manager.post(receipt, **data))
    assert "already went" in told(other, other.post(receipt, **data))
    assert "already went" in told(other, other.post(url + "/summary", words="Duplicate"))
    evidence = record(a, "documents", key + "-SUMMARY-RECEIPT")
    assert evidence["reference"] == "SIM-900" and evidence["recorded_by"] == manager.id
    assert evidence["discharged"] == episode["end"] and evidence["signed_at"] is None
    assert count(a, "source='documents' and record_key=%s", key + "-SUMMARY-RECEIPT") == 1
    assert not count(a, "source='outside-request' and record_key=%s", key + "-summary")
    left = {r["what"] for r in worked(a, "way-out", pid)[key]["open"]}
    assert "Summary to the doctor" not in left and "The call after discharge" in left
