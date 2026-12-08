"""Set up a virtual pet through Home Assistant."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME

from homeassistant.core import callback
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import DOMAIN


class NiceTamagotchiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create the config entry."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EnvironmentOptions()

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


class EnvironmentOptions(config_entries.OptionsFlow):
    """Select optional environment entities shared by every widget."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data={
                key: value for key, value in user_input.items() if value
            })
        schema = vol.Schema({
            vol.Optional("temperature"): EntitySelector(EntitySelectorConfig(domain="sensor")),
            vol.Optional("illuminance"): EntitySelector(EntitySelectorConfig(domain="sensor")),
            vol.Optional("rain"): EntitySelector(EntitySelectorConfig(
                domain=["binary_sensor", "input_boolean", "switch", "sensor"]
            )),
        })
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, self.config_entry.options),
        )
