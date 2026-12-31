Step 3 of [Getting Started](Getting-Started). Your [server](Getting-Started#1-set-up-the-server) runs and the [bridge](Bluetooth-Bridge) is connected? Then open **Firmware Bridge** in the web app.

> [!IMPORTANT]
> **Body Smart (WBS13):** the order is different. Reset the scale to factory settings if it was used with Withings, [install the firmware](#3-install-the-firmware) first, then connect again and [import the scale](#2-import-the-scale).

## 1. Connect the scale

1. Put the scale into setup mode with its button and place it near your computer.
2. Click **Scan BLE**. For the WS-30 and WS-50, click **Scan Classic**.
3. Click **Connect** next to your scale. If your computer asks for a code, look at the display of the scale. YOW then shows the model and firmware.

Does the model match the number under the batteries? Then go on.

## 2. Import the scale

Click **Import Device**, give the scale a name and check the time zone.

Who can use the scale depends on the model:

| Scale | People |
| --- | --- |
| Body, Body Cardio, WS-30, WS-50 | YOW reads them from Withings, you choose who to import |
| Body+, Body Smart | Add them under **Users**, then select them under **Scales → Edit Settings** |

## 3. Install the firmware

> [!WARNING]
> Don't interrupt the update. Keep the scale powered, the terminal open and the computer awake. It takes several minutes.

1. Click **Generate Firmware For** your model. The bridge downloads the original from Withings and changes it on your computer.
2. Check the model and version, then click **Send Update To Device**.
3. Type `FLASH` to confirm.
4. The scale restarts. Put it into setup mode and connect again to see the new version.

No connection after the restart? Take the batteries out for a moment. With YOW, the scale starts with a **smiley** instead of "Hello".

## 4. Point it at your server

Still connected, go to **Configure**:

1. **Server:** click **Use This Server's Hostname** (or enter it yourself if there's no such button) and choose **HTTPS** (**HTTP** for WS-30 and WS-50). Then click **Save Server On Scale**.
2. **Wi-Fi:** enter your network and password if they've changed and click **Save And Connect Wi-Fi**.
3. Wi-Fi stays the same? Click **Complete Setup**.

That's it. You can close the bridge now.

Next: [weigh yourself](Getting-Started#4-weigh-yourself)
