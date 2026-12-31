Find what you see, try what's next to it. Still stuck? Ask in [Q&A](https://github.com/yourownweigh/YourOwnWeigh/discussions/categories/q-a) and tell us your scale model and whether you use Docker or Cloudflare.

> [!CAUTION]
> Never post your scale's **secret**. Check screenshots for it too.

## Bridge and Bluetooth

| What you see | What helps |
| --- | --- |
| The invitation doesn't work | It lasts ten minutes. Generate a new one. |
| `--resume` doesn't connect | The pairing is older than seven days. Start without `--resume`. |
| The bridge can't reach a Docker server | Turn on WebSockets in your reverse proxy. |
| The scan doesn't find the scale | Put it into setup mode again and move the computer closer. Close the Withings app. On macOS, check that your terminal may use Bluetooth. |
| The WS-30 or WS-50 doesn't show up on Windows | They don't work with Windows yet. Use macOS or Linux. |
| Body (WBS06) loses the connection or won't update | If it has firmware v551, use **Scan Classic** for the update. This needs macOS or Linux. |
| Windows can't pair after a factory reset | Remove the scale under **Settings → Bluetooth & devices** and scan again. |

## No readings

| What to check | Why |
| --- | --- |
| Does the scale start with a smiley? | If it says "Hello", it still runs the Withings firmware. Go back to [Install the firmware](Set-Up-Your-Scale#3-install-the-firmware). |
| Is the server name on the scale right? | Connect the bridge and click **Read From Scale**. |
| Is the server name too long? | 48 characters at most, 59 for WS-30 and WS-50. |
| Docker: which certificate do you use? | It has to be small, best is ECDSA. See [Server with Docker](Server-with-Docker#2-point-your-reverse-proxy-at-it). |
| WS-30 or WS-50 with Docker? | They need [HTTP on port 80](https://github.com/yourownweigh/YourOwnWeigh/blob/main/docker/README.md#how-it-is-wired) inside your home network. |
| Does **Scales** show a recent sync? | Then the scale reaches your server. Look for the reading under **Readings**, it may not be assigned to a person yet. |

## An update was interrupted

Connect again and send it once more. The scale keeps two copies of its firmware and an interrupted update only affects one of them. If Bluetooth is gone for good, see [recovery with a cable](https://github.com/yourownweigh/YourOwnWeigh/blob/main/tools/README.md).
