"""Per-tablet editable name, usable by authorized HA services and automations."""
from homeassistant.components.text import TextEntity
from .tablet_entities import TabletMixin, setup_tablets


class TabletName(TabletMixin, TextEntity):
    def __init__(self, controller, device_id):
        super().__init__(controller, device_id, "room", "Tabletname")
        self._attr_native_min = 1
        self._attr_native_max = 48
        self._attr_icon = "mdi:tablet"

    @property
    def native_value(self):
        return self.controller.devices.get(self.device_id, {}).get("room", "TAFA Tablet")

    async def async_set_value(self, value):
        await self.controller.set_value(self.device_id, "room", value)


async def async_setup_entry(hass, entry, async_add_entities):
    setup_tablets(hass, entry, async_add_entities,
                  lambda controller, device: [TabletName(controller, device)])
