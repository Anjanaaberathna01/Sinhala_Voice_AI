
import asyncio

from winsdk.windows.devices.radios import (
    Radio,
    RadioKind,
    RadioState
)


async def control_bluetooth():
    radios = await Radio.get_radios_async()

    for radio in radios:
        if radio.kind == RadioKind.BLUETOOTH:
            print("BEFORE:", radio.state)

            result = await radio.set_state_async(
                RadioState.OFF
            )

            print("SET RESULT:", result)
            print("AFTER:", radio.state)
            return

    print("Bluetooth radio not found.")


if __name__ == "__main__":
    asyncio.run(control_bluetooth())
