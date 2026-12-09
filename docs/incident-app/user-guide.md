# User guide

> Independent community tool, not an official Miami-Dade County service. The demo uses fictional data. In an emergency call **911**.

## Report a problem (reporter)

No account is needed.

1. Open the home page and select the report link (`/report`).
2. **Emergency check.** Choose **No, it is not an emergency**. If you choose Yes or Not sure, you see 911 guidance and the form does not open.
3. **What and where.** Choose a category. **Place a pin on the map** (or use your location). You may also type a location description, but a report with only typed text cannot be published in this prototype, so always place a pin. The pin must be inside Miami-Dade County.
4. **Details.** Describe the issue (10 to 2000 characters). Optionally set the date and add up to 3 photos (JPEG, PNG or WebP). Photo metadata such as GPS is removed.
5. **Review and submit.** Check the values, wait a few seconds, then select **Submit report**.
6. **Save your reference.** The confirmation page shows a reference. Keep it: you need it to look up your report. It is never put in a web address.

Your report is not public until a moderator approves it. This tool does not send your report to the County.

## Check a report's status

Open the lookup page (`/lookup`) and enter your reference. You see whether the report is awaiting review, published with a status and public note, or not published with a reason. Too many wrong lookups are blocked for a while.

## Browse published reports

Open `/reports` for the list (20 per page, newest first) and the map. Select a report to see its rounded location, approved photos and status history. Pending and rejected reports are never shown. Use the language link to switch between English and Spanish.

## Moderate reports (staff)

Sign in at `/staff/sign-in` (demo logins: [run-guide.md](run-guide.md#demo-staff-sign-in)). Staff screens are in English only.

1. The queue lists reports awaiting review, oldest first.
2. Open a report. Review the text, exact location and each photo.
3. Decide each photo: approve or reject. All photos must be decided before you approve the report.
4. **Approve** the report (it needs a map point, and can carry a public note), or **reject** it with a reason.
5. The history shows each action with who and when. If two moderators act on the same report, the second gets a conflict message and must reload.

**What moderators cannot do in this prototype:** edit or redact a published report, change a status to in progress, resolved or closed, search or filter, or set a map point on a typed-only report. Admins can also create staff accounts and run retention at `/staff/settings`.

Sign out with the sign-out button.

## Troubleshooting

| Problem | What to do |
|---|---|
| Report cannot be approved: no map point | The reporter gave only typed text. Reject it, or submit reports with a map pin |
| "Too many requests" (429) | Wait; limits are per hour or per 15 minutes |
| Staff account locked | Wait 15 minutes |
| Map is blank | Map tiles come from OpenStreetMap and need internet |
