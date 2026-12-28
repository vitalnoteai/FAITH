# Railway deployment for the practice agency

This service uses made-up patients. Keep all clinical messages, phone calls, faxes, orders and claims on their stand-ins. The only external email in this deployment is an owner password link.

## Before deploying

1. Identify the existing FAITH web service and PostgreSQL service in the production environment. Record the deployed commit and back up both PostgreSQL and the settings volume. A database restore needs the matching settings file. Never publish the file or the backup.
2. Keep the existing agency slug, database URL and volume. On a new installation, use a private PostgreSQL URL with database and role creation privileges for `FAITH_ADMIN`. Set `FAITH_AGENCY` to a stable lowercase short name. The administrator connection is used during provisioning. The app uses per-agency database credentials afterward.
3. Mount a persistent volume at `/data` for `FAITH_HOME`. The non-root `faith` user must be able to write there. Keep one replica. Do not change the slug to get past a startup failure. That would create another agency.
4. Use the repository root as the build context. The root `railway.toml` selects `app/Dockerfile`, starts `python -m faith.host` and checks `/health` after the calculation engine warms up. Railway supplies `PORT`. Leave `FAITH_HTTP` unset so session cookies require HTTPS.
5. Confirm the Railway-generated domain serves the sign-in page. Use that HTTPS origin for mail until the custom domain and its certificate work.

## DNS

Add the custom hostname on the existing Railway web service and read its current CNAME and TXT values. Run the helper from a trusted operator environment with `CLOUDFLARE_API_TOKEN` in its secret store. Scope the token to Zone Read and DNS Edit on the one zone. The running app needs no Cloudflare credentials.

```sh
export FAITH_ZONE=vitalnote-ai.com
export RAILWAY_CNAME='replace-with-the-service-target.up.railway.app'
export RAILWAY_VERIFY='railway-verify=replace-with-current-verification-value'
python app/host/railway_dns.py
python app/host/railway_dns.py --apply
```

The check reads both names before writing. Apply creates missing records in a batch and reads them back. It never overwrites an existing record. A conflict requires review. The CNAME stays DNS-only. Confirm public answers and wait for Railway's certificate before changing the mail origin.

```sh
dig +short CNAME faith.vitalnote-ai.com
dig +short TXT _railway-verify.faith.vitalnote-ai.com
curl -fsS https://faith.vitalnote-ai.com/health
curl -fsS https://faith.vitalnote-ai.com/sign-in | grep 'Welcome back'
```

## Owner setup and recovery

Set these Railway variables together after verifying the mailbox spelling with the owner. Store the key as a sealed variable. Disable email click tracking on the sending domain so password links go directly to FAITH.

| Variable | Value |
| --- | --- |
| `FAITH_OWNER_EMAIL` | One private owner address. This is the only destination. |
| `FAITH_MAIL_FROM` | A sending address on a Resend-verified domain, without a display name. |
| `RESEND_API_KEY` | A sending-only key scoped to the sender domain. |
| `FAITH_PUBLIC_URL` | The verified HTTPS origin, for example `https://faith.vitalnote-ai.com`. |

Remove the old `FAITH_FIRST_PASSWORD` variable when enabling owner email. The first startup revokes the temporary owner password, ends owner sessions, retires the synthetic staff's shared password and queues one email. Individually chosen passwords survive. The owner can still use **Day & people** to work as a staff member. A staff member needing individual access can get a new first password under **Administration → People**.

The owner opens the email, sets a password of at least 12 characters and signs in as `cody`. The profile shows the confirmed address. Opening the email link alone consumes nothing. Saving a password invalidates all outstanding owner links and previous sessions. Links expire after 30 minutes. Recovery requires the configured address and allows one request every five minutes. An address change or removal of the mail configuration stops startup. Restore the original settings to recover. There is no public route to change ownership.

For diagnostics, use the agency database owner to check the following fields. Never log the token, request body, settings file or authorization header.

```sql
select confirmed_at, pending, attempted_at, attempts, outcome from owner_mailbox;
```

Check Resend's delivery event separately. An accepted message may still bounce. The worker retries failures twice at two-minute intervals. After correcting provider settings, use **Email the owner a password link** on the sign-in page. A restart preserves the queue and does not reissue a used link.

## Release checks

- Confirm the deployed commit in Railway, HTTPS, health, sign-in, owner confirmation, rejection of a reused link, recovery, sign-out and revocation on a second device.
- Test staff onboarding, permissions, branch changes and a departure with synthetic accounts. A hosted reactivation issues a fresh first password. The profile's **Change password** signs the account out on every device.
- Check My day and Patients under the founder, a branch manager and a nurse. Change the date twice quickly, wait for the latest date to finish and compare the handoff to the selected day. Time the response and the finished calculation separately.
- Restart the service. Verify the same people, saved places, password and confirmation status. If a release fails, keep both stores intact and restore a compatible application version. After going back to e292c69, a staff sign-in that's turned off and on again has no password, whatever the page says. Press **New first password** for that person. Do not boot a legacy first-password release with a live bootstrap credential.
