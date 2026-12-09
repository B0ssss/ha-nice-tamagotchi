"""Expose care actions as Home Assistant button entities."""

from homeassistant.components.button import ButtonEntity

from . import PetConfigEntry
from .const import DOMAIN
from .game import CARE_ACTIONS

ICONS = {
    "feed": "mdi:food-apple",
    "snack": "mdi:cookie",
    "play": "mdi:soccer",
    "clean": "mdi:broom",
    "medicine": "mdi:medical-bag",
    "learn": "mdi:book-open-page-variant",
    "rope": "mdi:jump-rope",
    "jump": "mdi:run-fast",
    "new_egg": "mdi:egg-outline",
}


async def async_setup_entry(_hass, entry: PetConfigEntry, async_add_entities):
    """Register the care buttons."""
    async_add_entities([CareButton(entry, action) for action in (*CARE_ACTIONS, "rope", "jump") if action != "light"])


class CareButton(ButtonEntity):
    """Run one care action."""

    _attr_has_entity_name = True

    def __init__(self, entry, action):
        self.runtime = entry.runtime_data
        self.action = action
        self._attr_unique_id = f"{entry.entry_id}_{action}"
        self._attr_translation_key = action
        self._attr_icon = ICONS[action]
        self.entity_id = f"button.{DOMAIN}_{action}"
        self._attr_device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}

    async def async_press(self):
        """Handle a press from the dashboard or an automation."""
        await self.runtime.press(self.action)
