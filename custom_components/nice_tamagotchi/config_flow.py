"""Set up a virtual pet through Home Assistant."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME

from .const import DOMAIN


class NiceTamagotchiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create the config entry."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Ask for the pet's name."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if 1 <= len(name) <= 40:
                return self.async_create_entry(title=name, data={CONF_NAME: name})
            errors[CONF_NAME] = "invalid_name"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default="Tama"): str}
            ),
            errors=errors,
        )
