"""Expose the room light for dashboards and automations."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN


async def async_setup_entry(_hass, entry, async_add_entities):
    async_add_entities([RoomLight(entry)])


class RoomLight(SwitchEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "light"
    _attr_should_poll = False
    _attr_icon = "mdi:lightbulb"

    def __init__(self, entry):
        self.runtime = entry.runtime_data
        self.entity_id = f"switch.{DOMAIN}_light"
        self._attr_unique_id = f"{entry.entry_id}_light"
        self._attr_device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(
            self.hass, self.runtime.signal, self.async_write_ha_state
        ))

    @property
    def is_on(self):
        return self.runtime.pet.light_on

    async def async_turn_on(self, **kwargs):
        await self.runtime.press("light", light_on=True)

    async def async_turn_off(self, **kwargs):
        await self.runtime.press("light", light_on=False)
