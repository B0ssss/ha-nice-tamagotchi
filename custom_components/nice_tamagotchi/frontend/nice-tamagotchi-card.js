const STAGES = {
  egg: "Ei", baby: "Baby", child: "Kind", teen: "Teenager",
  adult: "Erwachsen", senior: "Opa", ended: "Lebenszyklus beendet",
};
const ACTIONS = {
  feed: ["mdi:food-apple", "Füttern"],
  snack: ["mdi:cookie", "Snack geben"],
  play: ["mdi:ball", "Spielen"],
  clean: ["mdi:broom", "Aufräumen"],
  medicine: ["mdi:medical-bag", "Medizin geben"],
  learn: ["mdi:book-open-page-variant", "Lernen"],
  light: ["mdi:lightbulb", "Licht aus"],
  new_egg: ["mdi:egg-outline", "Neues Ei"],
};
const STATS = [
  ["energy", "Energie", "#e7a12d"],
  ["hunger", "Hunger", "#cf751c"], ["happiness", "Glück", "#b74782"],
  ["life", "Leben", "#2f9171"], ["discipline", "Disziplin", "#547bd1"],
];
const PALETTES = {
  baby: ["#f3bf80", "#ffe4ab"],
  child: ["#a9d795", "#d0efa8"],
  teen: ["#92b9ef", "#c5e0ff"],
  adult: ["#c2adef", "#e7d5ff"],
  senior: ["#c9b5b2", "#efe1d2"],
};

function weatherForPet(states, entities = {}) {
  const temperature = states[entities.temperature];
  const brightness = states[entities.illuminance];
  const numeric = entity => entity?.state?.trim() ? Number(entity.state) : NaN;
  let degrees = numeric(temperature);
  const unit = temperature?.attributes?.unit_of_measurement;
  if (unit === "°F") degrees = (degrees - 32) * 5 / 9;
  if (unit === "K") degrees -= 273.15;
  const lux = numeric(brightness);
  const dark = lux >= 0 && lux < 50;
  const rainy = ["on", "true", "1"].includes(states[entities.rain]?.state?.toLowerCase());
  return {
    scarf: degrees < 12,
    dark,
    umbrella: rainy ? "rain" : !dark && (degrees >= 26 || lux >= 20000) ? "sun" : "",
  };
}

function paintWeather(canvas, stage, weather) {
  if (stage === "ended") return;
  const ctx = canvas.getContext("2d");
  const pixel = (color, x, y, w, h) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  if (weather.scarf) {
    const y = stage === "egg" ? 14 : 20;
    pixel("#aa344b", 9, y, 14, 2);
    pixel("#ee7783", 9, y, 4, 1);
    pixel("#d95068", 10, y + 2, 3, 3);
  }
  if (weather.umbrella) {
    const rain = weather.umbrella === "rain";
    pixel("#624358", 23, 5, 1, 13);
    pixel(rain ? "#366bba" : "#c35736", 15, 5, 17, 2);
    pixel(rain ? "#65b9ff" : "#ffbc68", 17, 3, 13, 3);
    pixel(rain ? "#8bd5ff" : "#ffda8b", 20, 2, 7, 2);
    pixel("#624358", 23, 1, 1, 1);
  }
  if (weather.dark) {
    ctx.save();
    ctx.globalCompositeOperation = "source-atop";
    pixel("rgba(39,35,90,0.34)", 0, 0, 32, 32);
    ctx.restore();
    pixel("#9b7344", 2, 9, 5, 6);
    pixel("#ffdc83", 3, 10, 3, 4);
    pixel("#fff4b6", 4, 11, 1, 2);
    pixel("#74536a", 3, 8, 3, 1);
  }
}

function paintPet(canvas, stage, sleeping, peeking, weight) {
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, 32, 32);
  const rect = (color, x, y, w, h) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  const outline = "#30243d";
  if (stage === "ended") {
    rect("#9a7fae", 8, 24, 16, 2);
    rect("#beabc9", 10, 11, 12, 13);
    rect("#beabc9", 12, 9, 8, 2);
    rect("#e7d5ed", 14, 14, 4, 5);
    rect("#e7d5ed", 13, 15, 6, 2);
    return;
  }
  if (stage === "egg") {
    rect(outline, 8, 12, 16, 13);
    rect(outline, 10, 8, 12, 19);
    rect(outline, 13, 6, 6, 2);
    rect("#ffdfa7", 9, 13, 14, 11);
    rect("#ffdfa7", 11, 9, 10, 17);
    rect("#fff2d6", 13, 8, 6, 7);
    rect("#dc83a1", 11, 15, 3, 3);
    rect("#e593aa", 17, 19, 4, 3);
    return;
  }
  const [body, face] = PALETTES[stage] ?? PALETTES.baby;
  const top = stage === "baby" ? 11 : 9;
  const ear = stage === "baby" ? 9 : 5;
  // Scale around the centre and snap edges to the pixel grid.
  const scale = 0.68 + (Math.max(1, Math.min(10, weight)) - 1) * 0.08;
  const edge = x => Math.round(16 + (x - 16) * scale);
  rect(outline, edge(7), top, edge(25) - edge(7), 15);
  rect(outline, 9, top - 2, 14, 2);
  rect(outline, 9, ear, 5, top - ear);
  rect(outline, 18, ear, 5, top - ear);
  rect(body, 10, ear + 1, 3, top - ear);
  rect(body, 19, ear + 1, 3, top - ear);
  rect(body, edge(7) + 1, top + 1, edge(25) - edge(7) - 2, 13);
  rect(face, 10, 13, 12, 8);
  rect(outline, 9, top + 15, 5, 2);
  rect(outline, 18, top + 15, 5, 2);
  rect(outline, 11, 15, sleeping ? 3 : 2, sleeping ? 1 : 3);
  rect(outline, 19, 15, sleeping ? 3 : 2, sleeping ? 1 : 3);
  rect(outline, 15, 19, 2, 1);
  rect("#d9798d", 9, 19, 2, 1);
  rect("#d9798d", 21, 19, 2, 1);
  if (stage === "senior") {
    rect("#faf1ea", 13, 20, 6, 2);
    rect("#faf1ea", 14, 22, 4, 2);
  }
  if (peeking) {
    ctx.clearRect(0, 22, 32, 10);
    for (const x of [6, 21]) {
      rect(outline, x, 20, 6, 3);
      rect(face, x + 1, 20, 4, 2);
      rect("#d9798d", x + 2, 21, 2, 1);
    }
  }

}

function paintCareItems(ctx, stage, sick, book, peeking) {
  if (stage === "egg" || stage === "ended") return;
  if (sick) {
    // Glass stem, red column and bulb at the right corner of the mouth.
    ctx.fillStyle = "#493747";
    ctx.fillRect(16, 18, 9, 3);
    ctx.fillStyle = "#fff3de";
    ctx.fillRect(17, 19, 7, 1);
    ctx.fillStyle = "#d43447";
    ctx.fillRect(21, 19, 4, 1);
    ctx.fillRect(24, 18, 2, 3);
  }
  if (book) {
    const y = peeking ? 19 : 21;
    ctx.fillStyle = "#443251";
    ctx.fillRect(3, y, 10, 5);
    ctx.fillStyle = "#fff1bd";
    ctx.fillRect(4, y, 3, 3);
    ctx.fillRect(8, y, 4, 3);
    ctx.fillStyle = PALETTES[stage][1];
    ctx.fillRect(11, y + 2, 3, 2);
  }
}

class NiceTamagotchiCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.busy = new Set();
  }

  static getConfigElement() {
    return document.createElement("nice-tamagotchi-editor");
  }

  static getStubConfig() {
    return { entity: "sensor.nice_tamagotchi", mode: "compact", tap_action: { action: "navigate", navigation_path: "#tamagotchi" } };
  }

  setConfig(config) {
    if (!["compact", "minimal", "detail"].includes(config.mode ?? "compact")) {
      throw new Error("mode muss compact, minimal oder detail sein.");
    }
    this.config = { entity: "sensor.nice_tamagotchi", mode: "compact", ...config };
    this.detail = this.config.mode === "detail";
    this.minimal = this.config.mode === "minimal";
    this.lastHistory = null;
    this.spriteKey = null;
    this.build();
    this.update();
  }

  getGridOptions() {
    return this.detail
      ? { columns: 12, rows: "auto", min_columns: 6 }
      : { columns: 6, rows: 1, min_columns: 4, min_rows: 1 };
  }

  getCardSize() {
    return this.detail ? 7 : 1;
  }

  set hass(hass) {
    this.homeAssistant = hass;
    this.update();
  }

  build() {
    const pet = '<div class="sprite" aria-hidden="true"><canvas width="32" height="32"></canvas><i class="dream"><b>Z</b><b>Z</b><b>Z</b></i></div>';
    this.shadowRoot.innerHTML = `
      <style>
        [hidden] { display: none !important; }
        ha-card { height: 100%; overflow: hidden; }
        .compact { display: flex; align-items: center; gap: 8px; width: 100%; height: 100%;
          min-height: 48px; padding: 0 10px 0 6px; border: 0; background: none;
          cursor: pointer; color: var(--primary-text-color); font: inherit; text-align: left; }
        .compact:focus-visible { outline: 2px solid var(--primary-color); outline-offset: -3px; }
        .compact .sprite { width: 36px; height: 36px; flex: 0 0 36px; }
        .minimal { position:relative; overflow:hidden; }
        .minimal .sprite { position:absolute; left:50%; margin-left:-32px; width:64px; height:64px; bottom:-18px; }
        .minimal .sprite[data-stage="egg"] { bottom:-32px; }
        .compact .arrow { margin-left:auto; }
        .compact strong, .compact small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .compact span { min-width: 0; flex: 1; }
        small, .secondary { color: var(--secondary-text-color); }
        .sprite { position:relative; }
        canvas { width:100%; height:100%; image-rendering:pixelated; }
        .dream { display:none; position:absolute; inset:0; pointer-events:none; }
        .sprite.asleep .dream { display:block; }
        .dream b { position:absolute; left:3%; top:21%; color:#ac91e0; font: bold 9px monospace;
          text-shadow:0 1px 1px #392d51; animation: drift 2.4s ease-in-out infinite alternate; }
        .dream b:nth-child(2) { left:12%; top:9%; animation-delay:-.8s; }
        .dream b:nth-child(3) { left:23%; top:0; animation-delay:-1.6s; }
        .detail .dream b { font-size:16px; }
        @keyframes drift { to { transform:translate(1px,-2px); } }
        @media (prefers-reduced-motion: reduce) { .dream b { animation:none; } }
        canvas.awake { animation: bob 2.4s ease-in-out infinite; }
        @keyframes bob { 50% { transform: translateY(-3px); } }
        @media (prefers-reduced-motion: reduce) { canvas.awake { animation: none; } }
        .debug { margin-top: 12px; }
        .debug summary { cursor:pointer; padding:6px; }
        .debug li { margin:5px 0; }
        .detail { padding: 16px; }
        .habitat { display: grid; place-items: center; padding: 12px; border-radius: 16px;
          background: linear-gradient(160deg, #f8e6d0, #e6d9f6); }
        .habitat.sleeping { background: linear-gradient(160deg, #2d2748, #474169); }
        .habitat .sprite { width: 128px; height: 128px; }
        h2 { margin: 14px 0 4px; font-size: 1.3rem; overflow-wrap: anywhere; }
        .secondary { margin: 0 0 8px; }
        .stats, .actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(126px, 100%), 1fr)); gap: 10px; }
        .stats { margin: 12px 0 16px; }
        .stat { display: grid; grid-template-columns: 1fr auto; align-items: baseline; gap: 3px; }
        .stat output { font-variant-numeric: tabular-nums; }
        meter { grid-column: 1 / -1; width: 100%; height: 9px; appearance: none; }
        meter::-webkit-meter-bar { background: var(--divider-color); border: 0; border-radius: 8px; }
        meter::-webkit-meter-optimum-value { background: var(--stat); border-radius: 8px; }
        meter::-moz-meter-bar { background: var(--stat); }
        .actions button { display: flex; align-items: center; gap: 6px; min-height: 44px;
          padding: 6px 8px; color: var(--primary-text-color); background: var(--secondary-background-color);
          border: 1px solid var(--divider-color); border-radius: 10px; font: inherit; cursor: pointer; }
        .actions button:disabled { opacity: .48; cursor: default; }
        .actions ha-icon { --mdc-icon-size: 19px; flex: 0 0 19px; }
        .error { color: var(--error-color); overflow-wrap: anywhere; margin-bottom: 0; }
      </style>
      <ha-card>
        ${this.detail ? `
          <div class="detail">
            <div class="habitat">${pet}</div>
            <h2 class="name"></h2>
            <p class="status secondary"></p>
            <p class="weight secondary"></p>
            <div class="stats">
              ${STATS.map(([key, label, color]) => `
                <div class="stat" data-stat="${key}">
                  <span>${label}</span><output></output>
                  <meter min="0" max="10" aria-label="${label}" style="--stat:${color}"></meter>
                </div>`).join("")}
            </div>
            <div class="actions">
              ${Object.entries(ACTIONS).map(([key, [icon, label]]) => `
                <button type="button" data-action="${key}"><ha-icon icon="${icon}"></ha-icon><span>${label}</span></button>
              `).join("")}
            </div>
            ${this.config.debug ? '<details class="debug"><summary>Debug · Letzte Ereignisse</summary><ol></ol></details>' : ""}
            <p class="error" role="status" hidden></p>
          </div>` : `
          <button type="button" class="compact">${pet}
            <span><strong class="name"></strong><small class="status"></small></span>
            <ha-icon class="arrow" icon="mdi:chevron-right"></ha-icon>
          </button>`}
      </ha-card>`;
    this.elements = {};
    for (const selector of ["canvas", ".compact", ".name", ".status", ".habitat", ".weight", ".error"]) {
      this.elements[selector] = this.shadowRoot.querySelector(selector);
    }
    const card = this.shadowRoot.querySelector("ha-card");
    if (this.config.show_border === false) card.style.border = "none";
    const background = this.config.background;
    if (background === "transparent" || background === "color") {
      card.style.background = background === "transparent"
        ? "transparent" : this.config.background_color || "#282828";
      if (background === "transparent") card.style.boxShadow = "none";
      if (this.detail) this.elements[".habitat"].style.background = "transparent";
    }
    if (!this.detail) {
      const button = this.elements[".compact"];
      button.classList.toggle("minimal", this.minimal);
      this.elements[".name"].hidden = this.config.show_name === false;
      this.elements[".status"].hidden = this.config.show_state === false;
      button.querySelector("span").hidden = this.minimal ||
        (this.elements[".name"].hidden && this.elements[".status"].hidden);
      button.querySelector(".arrow").hidden = this.minimal || this.config.show_arrow === false;
    }
    this.elements[".compact"]?.addEventListener("click", () => {
      const currentDashboard = location.pathname.split("/")[1] || "lovelace";
      if (this.config.tap_action?.action === "none") return;
      const path = this.config.tap_action?.navigation_path ?? this.config.detail_path ?? `/${currentDashboard}/tamagotchi`;
      if (typeof path !== "string") return;
      if (path.startsWith("#") && path.length > 1) {
        location.hash = path;
        return;
      }
      if (!path.startsWith("/") || path.startsWith("//")) return;
      const destination = new URL(path, location.origin);
      if (destination.origin !== location.origin) return;
      history.pushState(null, "", destination.href);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    });
    this.buttons = [...this.shadowRoot.querySelectorAll("[data-action]")];
    this.statRows = [...this.shadowRoot.querySelectorAll("[data-stat]")];
    for (const button of this.buttons) {
      button.addEventListener("click", () => this.press(button.dataset.action));
    }
  }

  update() {
    if (!this.config) return;
    const entity = this.homeAssistant?.states[this.config.entity];
    const attributes = entity?.attributes ?? {};
    const available = Boolean(entity && entity.state in STAGES);
    const stage = available ? entity.state : "egg";
    const sleep = Boolean(attributes.sleeping);
    const status = [
      !this.detail && STAGES[stage], sleep && "Schläft", attributes.lesson_warning && "Weitere Lektion macht krank", attributes.sick && "Krank", attributes.dirty && "Haufen", attributes.bag && "Mülltüte",
    ].filter(Boolean);
    this.elements[".name"].textContent = attributes.pet_name ?? "Tamagotchi";
    this.elements[".status"].textContent = available ? status.join(" · ") : "Haustier nicht verfügbar";
    this.elements[".compact"]?.setAttribute("aria-label",
      [this.elements[".name"].textContent, this.elements[".status"].textContent].join(" · "));
    const canvas = this.elements.canvas;
    const weather = weatherForPet(this.homeAssistant?.states ?? {}, attributes.environment_entities);
    const spriteKey = [stage, sleep, attributes.weight, attributes.sick, attributes.lesson_warning, weather.scarf, weather.dark, weather.umbrella, attributes.dirty, attributes.bag].join(":");
    if (this.spriteKey !== spriteKey) {
      this.spriteKey = spriteKey;
      canvas.parentElement.dataset.stage = stage;
      canvas.parentElement.classList.toggle("asleep", sleep);
      paintPet(canvas, stage, sleep, this.minimal, attributes.weight ?? 1);
      paintWeather(canvas, stage, weather);
      if (attributes.dirty || attributes.bag) {
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = attributes.bag ? "#3d6261" : "#805437";
        ctx.fillRect(25, 18, 6, 3);
        ctx.fillRect(26, 16, 4, 2);
        ctx.fillRect(27, 14, 2, 2);
        if (attributes.bag) {
          ctx.fillStyle = "#e7c56e";
          ctx.fillRect(26, 15, 4, 1);
        }
      }
      paintCareItems(canvas.getContext("2d"), stage, attributes.sick, attributes.lesson_warning, this.minimal);
    }
    if (this.lastTrick != null && attributes.trick_at && this.lastTrick !== attributes.trick_at &&
        !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      canvas.animate([{transform:"translateY(0)"}, {transform:"translateY(-8px) rotate(8deg)"},
        {transform:"translateY(0)"}], {duration:550});
    }
    if (available) this.lastTrick = attributes.trick_at || 0;
    canvas.classList.toggle("awake", available && !sleep && stage !== "ended");
    if (!this.detail) return;
    const log = this.shadowRoot.querySelector(".debug ol");
    if (log && this.lastHistory !== attributes.history) {
      this.lastHistory = attributes.history;
      const rows = [...(attributes.history ?? [])].reverse().map(entry => {
        const row = document.createElement("li");
        const time = new Date(entry.at * 1000).toLocaleString("de-DE");
        const deltas = Object.entries(entry.changes).map(([key, value]) =>
          key + " " + value.toLocaleString("de-DE", {signDisplay:"always", maximumFractionDigits:2}));
        row.textContent = [time, entry.event, ...deltas].join(" · ");
        return row;
      });
      log.replaceChildren(...rows);
    }
    this.elements[".habitat"].classList.toggle("sleeping", sleep);
    this.elements[".weight"].textContent = available
      ? `Gewicht ${Number(attributes.weight).toLocaleString("de-DE")} kg` : "";
    for (const row of this.statRows) {
      const value = Number(attributes[row.dataset.stat]);
      row.querySelector("meter").value = Number.isFinite(value) ? value : 0;
      row.querySelector("output").textContent = Number.isFinite(value)
        ? value.toLocaleString("de-DE") : "–";
    }
    for (const button of this.buttons) {
      const action = button.dataset.action;
      button.hidden = action === "new_egg" && stage !== "ended";
      button.disabled = !available || this.busy.size > 0
        || !attributes.available_actions?.includes(action)
        || !this.homeAssistant.states[this.buttonEntity(action)];
      if (action === "light") {
        button.querySelector("span").textContent = (attributes.light_on ?? !sleep) ? "Licht aus" : "Licht an";
      }
      const label = button.querySelector("span");
      label.hidden = this.config.button_labels === false;
      button.title = label.textContent;
      button.setAttribute("aria-label", label.textContent);
    }
  }

  buttonEntity(action) {
    return this.config.buttons?.[action] ?? `button.nice_tamagotchi_${action}`;
  }

  async press(action) {
    if (this.busy.size) return;
    const feedback = this.elements[".error"];
    this.busy.add(action);
    feedback.hidden = true;
    this.update();
    try {
      await this.homeAssistant.callService("button", "press", { entity_id: this.buttonEntity(action) });
    } catch (error) {
      feedback.textContent = error.message || "Die Aktion konnte nicht ausgeführt werden.";
      feedback.hidden = false;
    } finally {
      this.busy.delete(action);
      this.update();
    }
  }
}

class NiceTamagotchiEditor extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        label { display:grid; gap:5px; margin:12px 0; color:var(--primary-text-color); }
        [hidden] { display:none; }
        label:has(input[type="checkbox"]) { display:flex; align-items:center; gap:8px; }
        input[type="color"] { min-width:64px; height:38px; }
        input,select { font:inherit; padding:9px; color:inherit; background:var(--card-background-color);
          border:1px solid var(--divider-color); border-radius:6px; }
      </style>
      <label>Widget<select id="mode"><option value="compact">Kompakt</option><option value="minimal">Minimal</option><option value="detail">Detail</option></select></label>
      <div id="appearance">
        <label><input data-setting="show_border" type="checkbox">Rahmen anzeigen</label>
        <label>Hintergrund<select data-setting="background">
          <option value="theme">Theme-Farbe</option><option value="transparent">Transparent</option><option value="color">Eigene Farbe</option>
        </select></label>
        <label>Hintergrundfarbe<input data-setting="background_color" type="color"></label>
        <div id="compact-fields">
          <label><input data-setting="show_arrow" type="checkbox">Pfeil anzeigen</label>
          <label><input data-setting="show_name" type="checkbox">Name anzeigen</label>
          <label><input data-setting="show_state" type="checkbox">Zustand anzeigen</label>
        </div>
      </div>
      <label id="labels-field"><input data-setting="button_labels" type="checkbox">Namen neben den Pflege-Symbolen anzeigen</label>
      <label id="debug-field"><input data-setting="debug" type="checkbox">Debug-Protokoll anzeigen</label>
      <label>Klickaktion<select id="action"><option value="navigate">Link oder Bubble-Popup öffnen</option><option value="none">Keine Aktion</option></select></label>
      <label>Ziel (Popup-Hash oder Dashboard-Pfad)<input id="path" placeholder="#tamagotchi"></label>`;
    this.settings = [...root.querySelectorAll("[data-setting]")];
    for (const control of this.settings) {
      control.onchange = () => this.change({
        [control.dataset.setting]: control.type === "checkbox" ? control.checked : control.value,
      });
    }
    this.mode = root.querySelector("#mode");
    this.action = root.querySelector("#action");
    this.path = root.querySelector("#path");
    this.mode.onchange = () => this.change({ mode: this.mode.value });
    this.action.onchange = () => this.change({
      tap_action: this.action.value === "none" ? { action: "none" }
        : { action: "navigate", navigation_path: this.path.value || "#tamagotchi" },
    });
    this.path.oninput = () => this.change({
      tap_action: { action: "navigate", navigation_path: this.path.value },
    });
  }

  setConfig(config) {
    this.config = config;
    this.mode.value = config.mode ?? "compact";
    this.shadowRoot.querySelector("#labels-field").hidden = this.mode.value !== "detail";
    this.shadowRoot.querySelector("#debug-field").hidden = this.mode.value !== "detail";
    this.shadowRoot.querySelector("#compact-fields").hidden = this.mode.value !== "compact";
    for (const control of this.settings) {
      const key = control.dataset.setting;
      if (control.type === "checkbox") control.checked = key === "debug" ? config.debug === true : config[key] !== false;
      else control.value = config[key] ?? (key === "background" ? "theme" : "#282828");
      if (key === "background_color") control.parentElement.hidden = config.background !== "color";
    }
    this.action.value = config.tap_action?.action ?? "navigate";
    const dashboard = location.pathname.split("/")[1] || "lovelace";
    this.path.value = config.tap_action?.navigation_path ?? config.detail_path ?? `/${dashboard}/tamagotchi`;
    this.action.parentElement.hidden = this.mode.value === "detail";
    this.path.parentElement.hidden = this.action.parentElement.hidden || this.action.value === "none";
  }

  change(properties) {
    this.setConfig({ ...this.config, ...properties });
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config: this.config }, bubbles: true, composed: true,
    }));
  }
}

if (!customElements.get("nice-tamagotchi-editor")) {
  customElements.define("nice-tamagotchi-editor", NiceTamagotchiEditor);
}

if (!customElements.get("nice-tamagotchi-card")) {
  customElements.define("nice-tamagotchi-card", NiceTamagotchiCard);
  (window.customCards ??= []).push({
    type: "nice-tamagotchi-card",
    name: "Nice Tamagotchi",
    description: "Kompaktkarte und Pflegeansicht für dein virtuelles Haustier",
  });
}
