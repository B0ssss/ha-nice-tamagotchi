"""A virtual pet with local persistence and a dashboard card."""

import asyncio
from dataclasses import asdict, replace
from datetime import timedelta
from pathlib import Path
from time import time
from random import choice, random, uniform
from urllib.parse import urlsplit

from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.loader import async_get_integration

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, FRONTEND_URL
from .game import Pet
from .steam import SteamLibrary, art_dir

PLATFORMS = (Platform.SENSOR, Platform.BUTTON, Platform.SWITCH)


class PetRuntime:
    """Serialize time advances and care actions, then publish their snapshots."""

    def __init__(self, hass, entry, pet, store):
        self.hass = hass
        self.pet = pet
        self.store = store
        self.steam = SteamLibrary(hass)
        self.signal = f"{DOMAIN}_{entry.entry_id}"
        self.lock = asyncio.Lock()
        self.cancel_timer = None

    def cancel(self):
        if self.cancel_timer:
            self.cancel_timer()
            self.cancel_timer = None

    def schedule(self):
        self.cancel()
        p = self.pet
        deadlines = [p.idle_until, p.playing_until, p.rested_at, p.dirty_due]
        if p.active and p.play_gain:
            deadlines.append(p.updated_at + p.energy / 1.5 * 3600)
        if p.rope_target is not None:
            deadlines.append(p.rope_target + .35)
        future = [t for t in deadlines if t is not None and t > p.updated_at]
        if future:
            self.cancel_timer = async_call_later(self.hass, max(.01, min(future) - time()), self.tick)


    async def tick(self, _now):
        """Advance the clock during normal operation."""
        async with self.lock:
            updated = replace(self.pet)
            updated.advance(time())
            if (updated.active and not updated.sick and not updated.idle
                    and updated.playing_until is None and updated.rope_target is None
                    and updated.updated_at - (updated.last_care_at or 0) > 60 and random() < .08):
                updated.idle = choice(("Spaziergang", "Spaziergang", "Regal ansehen",
                                       "Computer ansehen", "Blumengießen", "Staubsaugen"))
                duration = uniform(20, 30) if updated.idle == "Staubsaugen" else uniform(5, 10)
                updated.idle_until = updated.updated_at + duration
                updated.record(updated.idle + " begonnen")
            # Other time progresses from the last saved snapshot on restart.
            if updated.stage != self.pet.stage or updated.history != self.pet.history:
                await self.store.async_save(asdict(updated))
            self.pet = updated
            self.schedule()
            async_dispatcher_send(self.hass, self.signal)

    async def press(self, action, light_on=None):
        """Apply a care action against the latest state and persist it."""
        async with self.lock:
            now = time()
            updated = replace(self.pet)
            updated.advance(now)
            if action == "light" and updated.light_on == light_on:
                return
            if action not in updated.available_actions and not (action == "light" and light_on is not None):
                raise HomeAssistantError(
                    translation_domain=DOMAIN, translation_key="action_unavailable"
                )
            if action == "new_egg" or (action == "clean" and updated.deadline is None):
                updated = Pet.hatch_egg(now)
                updated.rope_best = self.pet.rope_best
            else:
                apps = self.steam.cache.get("apps", [])
                game_id = choice(apps) if action == "play" and apps else None
                if action == "light" and action not in updated.available_actions:
                    updated.light_on = light_on
                else:
                    updated.care(action, dt_util.now().date().isoformat(), game_id)
            await self.store.async_save(asdict(updated))
            self.pet = updated
            self.schedule()
            async_dispatcher_send(self.hass, self.signal)


type PetConfigEntry = ConfigEntry[PetRuntime]


def _store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")


async def async_setup(hass: HomeAssistant, _config: dict) -> bool:
    """Make the dashboard module available at a stable URL."""
    path = Path(__file__).parent / "frontend" / "nice-tamagotchi-card.js"
    artwork = art_dir(hass)
    await hass.async_add_executor_job(lambda: artwork.mkdir(parents=True, exist_ok=True))
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(path), cache_headers=False),
         StaticPathConfig("/nice_tamagotchi/art", str(artwork), cache_headers=True)]
    )
    resources = hass.data[LOVELACE_DATA].resources
    if isinstance(resources, ResourceStorageCollection):
        await resources.async_get_info()
        version = (await async_get_integration(hass, DOMAIN)).version
        url = f"{FRONTEND_URL}?v={version}"
        matches = [item for item in resources.async_items()
                   if item["url"].startswith("/") and urlsplit(item["url"]).path == FRONTEND_URL]
        data = {"url": url, "res_type": "module"}
        if not matches:
            await resources.async_create_item(data)
        else:
            first, *duplicates = matches
            if first["url"] != url or first["type"] != "module":
                await resources.async_update_item(first["id"], data)
            for item in duplicates:
                await resources.async_delete_item(item["id"])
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
    registry = er.async_get(hass)
    legacy = registry.async_get_entity_id("button", DOMAIN, f"{entry.entry_id}_light")
    if legacy:
        registry.async_remove(legacy)
    entry.async_on_unload(runtime.cancel)
    runtime.schedule()
    await runtime.steam.load()
    entry.async_create_background_task(hass, runtime.steam.refresh(), "Steam artwork")
    entry.async_on_unload(async_track_time_interval(hass, runtime.steam.refresh, timedelta(hours=1)))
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
