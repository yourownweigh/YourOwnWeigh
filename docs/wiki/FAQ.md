## Can this break my scale?

It's unlikely, but possible. The scales we know keep two copies of their firmware, and an update only replaces one of them. If an update gets interrupted, you can usually send it again. In the worst case, Bluetooth stops working and the scale needs a [repair with a cable](https://github.com/yourownweigh/YourOwnWeigh/blob/main/tools/README.md).

## Does YOW contain Withings firmware?

No. The bridge downloads the original from Withings and changes it on your computer.

## Is the connection from the scale secure?

With HTTPS, the scale encrypts its traffic but doesn't check the server's certificate. WS-30 and WS-50 only speak plain HTTP, so keep them inside your home network. The bridge, your browser and the import from Withings use ordinary verified HTTPS.

## Do I still need the Withings app?

Not for syncing. Body, Body Cardio, WS-30 and WS-50 get their people from Withings during setup, so they need to be set up there first.

## How do I know my scale runs YOW?

Take the batteries out for a moment. YOW starts with a smiley, the original firmware says "Hello". You also see the version under **Scales**.

## Does the computer have to stay on?

No. You only need it and the [bridge](Bluetooth-Bridge) for setup, firmware updates and a new Wi-Fi. The server has to stay on, though.

## What if my server is down for a while?

Just keep weighing yourself. The scale can store readings and send them once the server is back. How many it keeps depends on the model.

## My Wi-Fi changed. What now?

Start the [bridge](Bluetooth-Bridge), connect the scale and enter the new network under **Configure**. Nothing else changes.

## A reading isn't assigned to anyone

The scale wasn't sure who it was. Open **Readings** and use **Assign To**. YOW uses it to recognise the person better next time.

## My scale isn't on the list

Take a look at [Contributing](https://github.com/yourownweigh/YourOwnWeigh/blob/main/CONTRIBUTING.md). Even without programming you can help by telling us which firmware your model uses.

## How can I help?

Test new versions on your scale, answer questions in [Discussions](https://github.com/yourownweigh/YourOwnWeigh/discussions) or send a pull request. If you'd like to test, add your scale to [Testers per model](https://github.com/yourownweigh/YourOwnWeigh/discussions/100).
