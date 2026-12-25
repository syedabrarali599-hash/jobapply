# Abrar's portfolio (static site)

Built by `scripts/build_portfolio.py` (all copy lives there). Rebuild after any change:

    python3 scripts/build_portfolio.py

## Deploy on Vercel

1. Vercel → Add New → Project → import this GitHub repo.
2. **Root Directory: `portfolio`** (important: only this folder gets served, not the job data).
3. Framework preset: Other. No build command, no output directory. Deploy.
4. `vercel.json` gives clean URLs (`/work`, `/case-studies/encore`) and redirects the old Framer paths.

## Encore screens

Drop the shots into `portfolio/assets/encore/` with these names (PNG or JPG, phone shots at the
phone's native size, e.g. 1179 x 2556), then rebuild. Each placeholder becomes the real screen.

| File | Where it shows |
|---|---|
| `cover-1`, `cover-2`, `cover-3` | Top of the case study (3 phones: home, booking, trip details) |
| `cover` (optional, wide 16:8) | Replaces the 3-phone card on the home and work pages |
| `booking-1`, `booking-2`, `booking-3` | "The app": booking a trip |
| `trips-1`, `trips-2`, `trips-3` | "The app": my trips, trip details, payment methods |
| `organizer-1`, `organizer-2` | "The app": organizer side (event, booking for a group) |
| `dashboard` (16:10) | "The desktop side" |

If a screen in the table doesn't exist in the app, tell Claude and it will change the slot and caption.
Add the App Store link as `APP_STORE_URL` in the script to show a "View on the App Store" button.

## Notes

- Images for Nike, BMI, Tonic, Enspirit, the logos, the grain texture and the portrait still load from the
  old Framer site (framerusercontent.com). Keep the Framer project until they are copied into `assets/`.
- Facts follow `profile/resume.yaml` and `profile/projects.md`: no invented results, quotes or numbers.
