"""A founder can resume one simulated patient using the same pages staff use."""
import re
from test_step3_desk import clock

def test_resume_keeps_the_right_patient_and_date(cody):
    clock(cody, "2026-07-23", "09:00")
    page = cody.text("/practice?patient=mu-0001")
    assert "Follow one patient" in page
    for path in ("/operations/referrals/RFL-MU-0001", "/patients/MU-0001", "/patients/MU-0001/needs",
                 "/patients/MU-0001/weeks", "/revenue/claims/MU-0001-C01", "/revenue/claims/MU-0001-C02",
                 "/episodes/MU-0001-E1/transition"):
        assert f'href="{path}"' in page
        assert cody.get(path).status_code == 200
    assert "Review synthetic charts" in page
    assert not re.search(r'href="/revenue/claims/MU-(?!0001)', page)
    clock(cody, "2026-05-04", "16:30")
    earlier = cody.text("/practice?patient=MU-0001")
    assert 'href="/operations/referrals/RFL-MU-0001"' in earlier
    assert '/revenue/claims/MU-0001-C' not in earlier and '/episodes/MU-0001-E1/' not in earlier
    assert "No patient with that number" in cody.text("/practice?patient=MU-999999")

def test_staff_cannot_use_the_founders_patient_shortcuts(staff):
    assert staff("Biller").get("/practice?patient=MU-0001").status_code == 403
