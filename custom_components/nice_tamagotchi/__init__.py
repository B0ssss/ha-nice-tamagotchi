"""A virtual pet with local persistence and a dashboard card."""

import asyncio
from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from time import time

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, FRONTEND_URL
from .game import Pet

PLATFORMS = (Platform.SENSOR, Platform.BUTTON)


class PetRuntime:
    """Serialize time advances and care actions, then publish their snapshots."""

    def __init__(self, hass, entry, pet, store):
        self.hass = hass
        self.pet = pet
        self.store = store
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self.lock = asyncio.Lock()

    async def tick(self, _now):
        """Advance the clock during normal operation."""
        async with self.lock:
            updated = replace(self.pet)
            updated.advance(time())
            # Other time progresses from the last saved snapshot on restart.
            if updated.stage != self.pet.stage or updated.history != self.pet.history:
                await self.store.async_save(asdict(updated))
            self.pet = updated
            async_dispatcher_send(self.hass, self.signal)

    async def press(self, action):
        """Apply a care action against the latest state and persist it."""
        async with self.lock:
            now = time()
            updated = replace(self.pet)
            updated.advance(now)
            if action not in updated.available_actions:
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="action_unavailable"
                )
            if action == "new_egg" or (action == "clean" and updated.deadline is None):
                updated = Pet.hatch_egg(now)
            else:
                updated.care(action, dt_util.now().date().isoformat())
            await self.store.async_save(asdict(updated))
            self.pet = updated
            async_dispatcher_send(self.hass, self.signal)


type PetConfigEntry = ConfigEntry[PetRuntime]


def _store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")


async def async_setup(hass: HomeAssistant, _config: dict) -> bool:
    """Make the dashboard module available at a stable URL."""
    path = Path(__file__).parent / "frontend" / "nice-tamagotchi-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(path), cache_headers=False)]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PetConfigEntry) -> bool:
    """Restore a pet and start its clock."""
    store = _store(hass, entry)
    saved = await store.async_load()
    now = time()
    pet = Pet(**saved) if saved is not None else Pet.hatch_egg(now)
    pet.advance(now)
    await store.async_save(asdict(pet))
    runtime = entry.runtime_data = PetRuntime(hass, entry, pet, store)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(
        async_track_time_interval(hass, runtime.tick, timedelta(minutes=1))
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PetConfigEntry) -> bool:
    """Unload the entities so the entry can be reloaded."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: PetConfigEntry) -> None:
    """Remove the saved pet when its config entry is deleted."""
    await _store(hass, entry).async_remove()
