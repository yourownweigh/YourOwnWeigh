Step 1 of [Getting Started](Getting-Started), without a server of your own. Your readings are stored in your own Cloudflare account. Rather keep them at home? Take [Docker](Server-with-Docker).

You need a free [Cloudflare account](https://dash.cloudflare.com/sign-up), [Git](https://git-scm.com/downloads) and [Node.js 24](https://nodejs.org/) or newer on your computer.

## 1. Download YOW

```sh
git clone https://github.com/yourownweigh/YourOwnWeigh.git
cd YourOwnWeigh
npm ci
```

## 2. Deploy it

Pick a short name in lowercase letters, like `my-scale`:

```sh
npx wrangler login
npm run setup:cloudflare -- --name my-scale --deploy
```

The first command opens your browser to sign in. The second one creates the database, uploads YOW and prints your address and a token.

> [!IMPORTANT]
> The address looks like `my-scale.your-account.workers.dev`. All of it can have at most **48 characters** (59 for WS-30 and WS-50), longer ones don't fit on the scale.

## 3. Create your login

1. Open the address and enter the token.
2. Choose a username and password. This is the first administrator.

Next: [start the Bluetooth bridge](Bluetooth-Bridge)

## Updating

[Make a backup](Backup-and-Restore#make-a-backup) first. Then run this in the same folder, with **the same name** as before:

```sh
git pull
npm ci
npm run setup:cloudflare -- --name my-scale --deploy
```

Your readings stay where they are.
