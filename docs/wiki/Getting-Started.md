Your scale already knows how to send readings over Wi-Fi. YOW changes where they go: to your own server instead of Withings.

```mermaid
flowchart TB
    scale["Your scale"] -- "Wi-Fi, every weigh-in" --> server["YOW server"]
    server --> web["Web app"]
    server --> apps["Apple Health, Home Assistant, …"]
    computer["Computer with the bridge"] -. "Bluetooth, only for setup" .-> scale
    computer -.-> server
```

You need the computer only for setup and firmware updates. After that, the scale talks to your server on its own.

## Before you start

- **A supported scale.** Look at the model number under the batteries and compare it with the [model list](https://github.com/yourownweigh/YourOwnWeigh#supported-models). The name alone isn't enough, "Body" and "Body Smart" exist in several versions.
- **A computer with Bluetooth** near the scale: macOS, Linux or Windows. On Windows, the WS-30 and WS-50 don't work yet.
- **A place for the server**, see step 1.
- **Fresh batteries** or a charged scale, for the firmware update.

> [!WARNING]
> Your scale gets modified firmware. It has worked well on the supported models so far, but there's always a small risk that a scale stops working. Withings doesn't support this. [More about the risk](FAQ#can-this-break-my-scale)

## 1. Set up the server

| | [Docker](Server-with-Docker) | [Cloudflare](Server-on-Cloudflare) |
| --- | --- | --- |
| **Good if** | you already have a NAS, Pi or home server with a reverse proxy | you don't run a server |
| **Your data is** | at home | in your Cloudflare account |
| **You need** | a domain with HTTPS | a free Cloudflare account |

Not sure? If "reverse proxy" doesn't ring a bell, take Cloudflare. You can [move later](Backup-and-Restore#move-to-another-server).

## 2. Start the bridge

One command on your computer, then paste a code from the web app: [Bluetooth Bridge](Bluetooth-Bridge).

## 3. Set up the scale

Install the firmware and tell the scale where your server is: [Set Up Your Scale](Set-Up-Your-Scale).

## 4. Weigh yourself

Step on the scale, wait about a minute and open **Readings**. There it is!

Nothing there? See [Troubleshooting](Troubleshooting).

## What's next

- **Bring your history:** [import your Withings readings](Accounts-and-People#bring-readings-from-withings)
- **Apple Health:** [set up the Shortcut](https://github.com/yourownweigh/YourOwnWeigh/blob/main/connectors/Apple%20Health/README.md)
- **Home Assistant:** [yow-ha](https://github.com/MatzeKitt/yow-ha)
- **More people:** [give them their own login](Accounts-and-People)
