"""Cache the official artwork from the newest published Steam Gold section."""

import asyncio
from html.parser import HTMLParser
import logging
from pathlib import Path
import re
from time import time
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .const import DOMAIN

CHART = "https://store.steampowered.com/charts/topnewreleases"
MONTHS = "january february march april may june july august september october november december".split()
WEEK = 7 * 86400
_LOG = logging.getLogger(__name__)


def latest_month(page):
    months = re.findall(r'href="(?:https://store\.steampowered\.com)?/charts/topnewreleases/([a-z]+)_(\d{4})', page)
    year, index = max((int(y), MONTHS.index(m)) for m, y in months if m in MONTHS)
    return f"{MONTHS[index]}_{year}"


class GoldArt(HTMLParser):
    def __init__(self):
        super().__init__()
        self.header = self.gold = False
        self.images = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "SaleSectionHeader" in attrs.get("class", "").split():
            self.header = True
            self.gold = False
        if tag == "img" and self.gold:
            src = attrs.get("src", "")
            url = urlsplit(src)
            match = re.fullmatch(r"/store_item_assets/steam/apps/(\d+)/[\w/.-]+\.jpg", url.path)
            if match and url.scheme == "https" and (url.hostname or "").endswith(".steamstatic.com"):
                self.images[match[1]] = src

    def handle_data(self, data):
        if self.header and data.strip():
            self.gold = data.strip() == "Gold"
            self.header = False


def art_dir(hass):
    return Path(hass.config.path(".storage", DOMAIN + "_art"))


class SteamLibrary:
    def __init__(self, hass):
        self.hass = hass
        self.store = Store(hass, 1, DOMAIN + ".steam")
        self.cache = {}
        self.lock = asyncio.Lock()

    async def load(self):
        self.cache = await self.store.async_load() or {}

    async def fetch(self, url):
        session = async_get_clientsession(self.hass)
        async with session.get(url, timeout=ClientTimeout(total=20)) as response:
            response.raise_for_status()
            return await response.read()

    async def cache_image(self, app, url):
        path = art_dir(self.hass) / (app + ".jpg")
        if await self.hass.async_add_executor_job(path.is_file):
            return
        data = await self.fetch(url)
        if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
            raise ValueError("Incomplete Steam JPEG")

        def save():
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(data)
            temporary.replace(path)

        await self.hass.async_add_executor_job(save)

    async def refresh(self, _now=None):
        async with self.lock:
            if time() - self.cache.get("updated", 0) < WEEK:
                return
            try:
                index = await self.fetch(CHART + "?l=english")
                month = latest_month(index.decode())
                page = await self.fetch(f"{CHART}/{month}?l=english")
                parser = GoldArt()
                parser.feed(page.decode())
                if not parser.images:
                    raise ValueError("Steam Gold section is empty")
                apps = []
                for app, url in parser.images.items():
                    try:
                        await self.cache_image(app, url)
                    except (ClientError, TimeoutError, ValueError, OSError) as exc:
                        _LOG.debug("Steam artwork for %s unavailable: %s", app, exc)
                    else:
                        apps.append(app)
                if not apps:
                    raise ValueError("No Gold artwork available")
                fresh = {"updated": time(), "apps": apps, "month": month}
                await self.store.async_save(fresh)
                self.cache = fresh
            except (ClientError, TimeoutError, ValueError, OSError) as exc:
                _LOG.warning("Steam artwork refresh failed: %s", exc)
