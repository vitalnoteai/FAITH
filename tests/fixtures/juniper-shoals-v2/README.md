# Juniper Shoals synthetic home health agency

FAITH test input, version 2. The closing census is 1,000 on November 30, 2026. This fixture contains 12 reporting months plus earlier history for carry-in patients. All identities and agency operations are simulated. Use an isolated test tenant with external actions disabled.

From the root of this branch, run the following command with Python 3.10 or later and SQLite 3.38 or later.

    python tests/fixtures/juniper-shoals-v2/restore.py

The script verifies the archive, extracts all 69 CSV tables and their documentation, and builds the SQLite database with the original views and embedded attachments. No package installation or network connection is needed after checkout. Allow about 1.2 GB of free disk space.

The generated file is `tests/fixtures/juniper-shoals-v2/agency/agency.sqlite`. Use the `v_census` view for the closing roster. The full data includes former patients and repeat admissions. The adjacent README and Inventory.csv explain the source tables.

For CSV only, add `--csv-only`. For an integrity check, use `--verify-only`. The default output folder is ignored by Git. To keep a second copy, specify a new directory with `--output`. The files under parts belong together. Run the script from the checkout instead of opening the parts individually.

This fixture is for offline testing. The full history includes future events relative to earlier test dates. For time-based tests, expose events only when received. Synthetic results cannot validate clinical safety or real-world reimbursement accuracy.
