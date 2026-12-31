A backup is one file with everything in it: people, readings, scales and accounts.

> [!CAUTION]
> The file contains your scale's secret and password hashes. With OpenID Connect, the client secret is in there as plain text. Keep it private and never attach it to an issue.

## Make a backup

Go to **Admin → Backup And Restore** (up to v0.6.1: **Settings**) and click **Export Database**. Do this before every update. An older version can't open the database of a newer one, so the backup is your way back.

## Restore it

1. In the same place, click **Import Database** and choose the file.
2. Click **Review Import**. You see what's in it before anything changes.
3. Choose **Add Missing Data** to keep what you have, or **Replace Household Data** to start over with the backup.
4. Click **Import Backup**.

Your current passwords stay as they are, unless you choose to restore the access settings too.

## Move to another server

1. Export a backup on the old server.
2. Set up the new one with [Docker](Server-with-Docker) or on [Cloudflare](Server-on-Cloudflare) and create a login.
3. Restore the backup there.
4. Does the address change? Then connect the [bridge](Bluetooth-Bridge) to the new server and [point the scale at it](Set-Up-Your-Scale#4-point-it-at-your-server). You don't need to install the firmware again.
