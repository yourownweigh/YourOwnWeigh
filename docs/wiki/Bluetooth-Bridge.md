Step 2 of [Getting Started](Getting-Started). The bridge is a small program on your computer. It connects the web app to your scale over Bluetooth. You need it for setup, firmware updates and a new Wi-Fi, not for weighing.

## 1. Start it

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It takes care of Python for you.
2. In the web app, open **Firmware Bridge** and copy the command that starts with `uvx`. One click selects all of it.
3. Paste it into a terminal and press Enter. On Windows, use PowerShell.

No such command on the page? Your server runs v0.6.1 or older. Use this one:

```sh
uvx --from "https://github.com/yourownweigh/YourOwnWeigh/archive/refs/tags/v0.6.1.zip#subdirectory=bridge" yow-bridge
```

It now asks for an invitation.

<details>
<summary><b>Linux: check Bluetooth first</b></summary>

You need BlueZ 5.55 or newer, and Bluetooth has to be on. Run the bridge as your normal user, not with `sudo`. [More about Linux](https://github.com/yourownweigh/YourOwnWeigh/blob/main/bridge/README.md#linux-setup)

</details>

<details>
<summary><b>Rather use pip?</b></summary>

With Python 3.11 or newer. Replace `ADDRESS` with the address in quotes from the command in the web app:

```sh
python3 -m venv yow-bridge
yow-bridge/bin/pip install "ADDRESS"
yow-bridge/bin/yow-bridge
```

On Windows, use `py -m venv yow-bridge` and `yow-bridge\Scripts\` instead of `yow-bridge/bin/`.

</details>

## 2. Connect it to your server

1. Go back to **Firmware Bridge** in the web app.
2. Click **Generate Connection Invitation** and copy it.
3. Paste it into the terminal and press Enter. An invitation lasts ten minutes.
4. macOS asks for Bluetooth access for your terminal: allow it.

The page now shows the bridge as connected. **Keep the terminal open** until your scale is done.

Next: [set up your scale](Set-Up-Your-Scale)

## Later

Add `--resume` to the command to reconnect without a new invitation. That works for seven days.
