Step 1 of [Getting Started](Getting-Started), for a NAS, Pi or home server. No server? Take [Cloudflare](Server-on-Cloudflare) instead.

You need Docker, a reverse proxy (Caddy, Nginx Proxy Manager, Traefik, Synology …) and a subdomain with HTTPS, like `scale.example.com`.

> [!IMPORTANT]
> Keep the subdomain short. The whole name can have at most **48 characters** (59 for WS-30 and WS-50), longer ones don't fit on the scale.

## 1. Start the container

```sh
mkdir yow && cd yow
curl -O https://raw.githubusercontent.com/yourownweigh/YourOwnWeigh/main/docker/docker-compose.yml
curl -o .env https://raw.githubusercontent.com/yourownweigh/YourOwnWeigh/main/docker/.env.example
mkdir data && sudo chown 1000:1000 data
```

Open `.env` and set two values:

- `YOW_PUBLIC_ORIGIN`: your address, like `https://scale.example.com`
- `TZ`: your time zone, like `Europe/Berlin`

Then start it:

```sh
docker compose up -d
```

## 2. Point your reverse proxy at it

Forward the subdomain to `http://127.0.0.1:8080` and turn on **WebSockets**, the bridge needs them.

Your proxy runs on another machine? See [Proxy on another machine](https://github.com/yourownweigh/YourOwnWeigh/blob/main/docker/README.md#proxy-on-another-machine).

> [!TIP]
> Use an **ECDSA certificate**. Scales can't handle large ones like RSA-4096 and then never connect. Caddy gets it right by default, Traefik [needs one setting](https://github.com/yourownweigh/YourOwnWeigh/blob/main/docker/README.md#tls-certificate-keep-the-chain-small).

<details>
<summary><b>WS-30 or WS-50? One more step</b></summary>

These two only speak plain HTTP. They need a route on port 80 that is reachable **only inside your home network** and doesn't redirect to HTTPS. [How to set it up](https://github.com/yourownweigh/YourOwnWeigh/blob/main/docker/README.md#how-it-is-wired)

</details>

## 3. Create your login

1. Read the token: `docker logs yourownweigh`
2. Open your address in the browser and enter the token.
3. Choose a username and password. This is the first administrator. Up to v0.6.1 you only choose a password, the username is `admin`.

Next: [start the Bluetooth bridge](Bluetooth-Bridge)

## Updating

[Make a backup](Backup-and-Restore#make-a-backup) first, then:

```sh
docker compose pull && docker compose up -d
```
