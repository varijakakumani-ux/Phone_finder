"""Live Bluetooth signal meter for finding YOUR OWN lost device."""
import asyncio
import time

from bleak import BleakScanner

seen = {}  


def heard(device, adv):
    name = adv.local_name or device.name or "(no name)"
    seen[device.address] = (name, adv.rssi, time.time())


async def main():
    async with BleakScanner(detection_callback=heard):
        while True:
            print("\nScanning for 10 seconds...")
            await asyncio.sleep(10)
            found = sorted(seen.items(), key=lambda d: d[1][1], reverse=True)[:20]
            for i, (address, (name, rssi, _)) in enumerate(found, 1):
                print(f"{i:2}. {name:30} {rssi} dBm  [{address[-8:]}]")
            choice = input("\nType your device's number, or press Enter to rescan: ")
            if choice.isdigit() and 1 <= int(choice) <= len(found):
                target = found[int(choice) - 1][0]
                break

        print("\nWalk around slowly. Longer bar = closer. Ctrl+C to stop.\n")
        recent = []
        last_heard = 0
        while True:
            await asyncio.sleep(1)
            name, rssi, when = seen[target]
            if time.time() - when > 8:
                print("No signal. Go back to where it was stronger.")
                recent = []
                continue
            if when != last_heard:
                last_heard = when
                recent = (recent + [rssi])[-4:]
            average = sum(recent) / len(recent)
            strength = max(0, min(40, int((average + 100) * 40 / 60)))
            print(f"{average:5.0f} dBm  {'#' * strength}")


try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("\nStopped.")