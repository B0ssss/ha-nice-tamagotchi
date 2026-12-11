"""Expose the pet and its current status to dashboards and automations."""

from datetime import UTC, datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import callback
from homeassistant.util import dt as dt_util
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from . import PetConfigEntry
from .const import DOMAIN
from .game import STAGES


async def async_setup_entry(_hass, entry: PetConfigEntry, async_add_entities):
    """Register the pet's status sensor."""
    async_add_entities([PetSensor(entry), RopeRecord(entry)])


class PetSensor(SensorEntity):
    """Display the current stage with care data as attributes."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_translation_key = "pet"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(STAGES)
    _attr_icon = "mdi:paw"

    def __init__(self, entry):
        self.entry = entry
        self.runtime = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_status"
        self.entity_id = f"sensor.{DOMAIN}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "model": "Nice Tamagotchi",
        }
        self.pet_name = entry.title

    async def async_added_to_hass(self):
        """Push state changes."""
        await super().async_added_to_hass()
        self.async_on_remove(self.entry.add_update_listener(self._options_changed))
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self.runtime.signal, self._changed)
        )

    async def _options_changed(self, hass, entry):
        self.async_write_ha_state()

    @callback
    def _changed(self):
        self.async_write_ha_state()

    @property
    def native_value(self):
        return STAGES[self.runtime.pet.stage]

    @property
    def extra_state_attributes(self):
        pet = self.runtime.pet
        return {
            "greeting": pet.greeting(
                dt_util.as_local(datetime.fromtimestamp(pet.updated_at, UTC)),
                dt_util.as_local(datetime.fromtimestamp(pet.last_care_at, UTC))
                if pet.last_care_at is not None else None,
            ),
            "exhaustion_minutes": pet.exhaustion_minutes,
            "environment_entities": dict(self.entry.options),
            "rope_target": pet.rope_target,
            "rope_score": pet.rope_score,
            "rope_best": pet.rope_best,
            "learning": pet.learning,
            "learned_at": pet.learned_at,
            "playing_until": pet.playing_until,
            "game_id": pet.game_id,
            "history": pet.history,
            "pet_name": self.pet_name,
            "hunger": round(pet.hunger, 1),
            "happiness": round(pet.happiness, 1),
            "life": round(pet.life, 1),
            "discipline": pet.discipline,
            "weight": round(pet.weight, 2),
            "sleeping": pet.sleeping,
            "sick": pet.sick,
            "lesson_warning": pet.lesson_warning,
            "stat_maximum": pet.rules.stats.maximum,
            "tired": pet.energy < pet.rules.awake.tired_below_energy,
            "energy": round(pet.energy, 1),
            "light_on": pet.light_on,
            "bag": pet.bag,
            "trick_at": pet.trick_at,
            "dirty": pet.dirty,
            "stage_ends_at": (
                datetime.fromtimestamp(pet.deadline, UTC).isoformat()
                if pet.deadline is not None
                else None
            ),
            "available_actions": pet.available_actions,
        }

class RopeRecord(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "rope_record"
    _attr_icon = "mdi:trophy"

    def __init__(self, entry):
        self.runtime = entry.runtime_data
        self._attr_unique_id = f"{entry.entry_id}_rope_record"
        self._attr_device_info = {"identifiers": {(DOMAIN, entry.entry_id)}}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(
            self.hass, self.runtime.signal, self.async_write_ha_state
        ))

    @property
    def native_value(self):
        return self.runtime.pet.rope_best
