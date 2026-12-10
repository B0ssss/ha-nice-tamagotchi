const STAGES = {
  egg: "Ei", baby: "Baby", child: "Kind", teen: "Teenager",
  adult: "Erwachsen", senior: "Opa", ended: "Lebenszyklus beendet",
};
const ACTIONS = {
  feed: ["mdi:food-apple", "Füttern"],
  snack: ["mdi:cookie", "Snack geben"],
  play: ["mdi:soccer", "Spielen"],
  clean: ["mdi:broom", "Aufräumen"],
  medicine: ["mdi:medical-bag", "Medizin geben"],
  learn: ["mdi:book-open-page-variant", "Lernen"],
  light: ["mdi:lightbulb", "Licht aus"],
  new_egg: ["mdi:egg-outline", "Neues Ei"],
};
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
  const hasLux = Number.isFinite(lux) && lux >= 0;
  const dark = hasLux && lux < 50;
  const daylight = hasLux ? Math.min(1, Math.log1p(lux) / Math.log1p(2000)) : null;
  const rainy = ["on", "true", "1"].includes(states[entities.rain]?.state?.toLowerCase());
  return {
    daylight,
    scarf: degrees < 12,
    dark,
    umbrella: rainy ? "rain" : !dark && (degrees >= 26 || lux >= 20000) ? "sun" : "",
  };
}

function paintWeather(canvas, stage, weather, detail, lantern) {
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
  if (lantern && stage !== "egg") {
    pixel("#77566a", 3, 16, 5, 2);
    pixel("#af8052", 2, 18, 7, 7);
    pixel("#ffda78", 3, 19, 5, 5);
    pixel("#fff7be", 5, 20, 2, 3);
    pixel("#77566a", 2, 25, 7, 1);
  }
  if (weather.umbrella && !(detail && weather.umbrella === "rain")) {
    const rain = weather.umbrella === "rain";
    pixel("#624358", 23, 5, 1, 13);
    pixel(rain ? "#366bba" : "#c35736", 15, 5, 17, 2);
    pixel(rain ? "#65b9ff" : "#ffbc68", 17, 3, 13, 3);
    pixel(rain ? "#8bd5ff" : "#ffda8b", 20, 2, 7, 2);
    pixel("#624358", 23, 1, 1, 1);
  }

}

// Coordinates are in the same 240 × 110 grid as the room canvas.
function scenePoints(kind, points) {
  return `<div aria-hidden="true" class="effects ${kind}" hidden>${points.map(([x,y], i) =>
    `<i style="left:${100*x/240}%;top:${100*y/110}%;animation-delay:-${i*.69}s"></i>`
  ).join("")}</div>`;
}

function paintPaperBag(ctx, x, y, scale = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  for (const [color, left, top, width, height] of [
    ["#684129",0,1,11,12], ["#d9aa6d",1,2,9,10], ["#f3cf92",1,0,9,2],
    ["#976f46",2,3,7,1], ["#694125",3,9,6,2], ["#694125",4,7,4,2], ["#694125",5,6,2,1],
  ]) {
    ctx.fillStyle = color;
    ctx.fillRect(left,top,width,height);
  }
  ctx.restore();
}

function paintRoom(canvas, foreground, daylight, lamp, night, rain, christmas, values) {
  let c = canvas.getContext("2d");
  const rect = (x, y, w, h, color) => {
    c.fillStyle = color;
    c.fillRect(x, y, w, h);
  };
  const oval = (x, y, rx, ry, color) => {
    c.fillStyle = color;
    c.beginPath();
    c.ellipse(x, y, rx, ry, 0, 0, 2 * Math.PI);
    c.fill();
  };
  const gradient = (y, height, top, bottom) => {
    const g = c.createLinearGradient(0, y, 0, y + height);
    g.addColorStop(0, top);
    g.addColorStop(1, bottom);
    return g;
  };
  const glow = (x, y, radius, color) => {
    const g = c.createRadialGradient(x, y, 0, x, y, radius);
    g.addColorStop(0, color);
    g.addColorStop(1, "transparent");
    rect(x-radius, y-radius, radius*2, radius*2, g);
  };
  const wood = "#653e54", edge = "#261c37", trim = "#aa6b68";
  rect(0, 0, 240, 110, gradient(0, 90, "#322641", "#61435b"));
  rect(0, 83, 240, 27, gradient(83, 27, "#69425c", "#37283f"));
  rect(0, 81, 240, 3, edge);
  for (let y = 88; y < 110; y += 7) {
    rect(0, y, 240, 1, "#54354d");
    for (let x = (y % 3)*21; x < 240; x += 53) rect(x, y, 1, 7, "#54354d");
  }
  // The window blends a moonlit skyline into a bright sky as lux rises.
  rect(8, 2, 61, 58, edge);
  rect(10, 4, 57, 54, gradient(4, 54, "#141b46", "#54528b"));
  c.globalAlpha = daylight;
  rect(10, 4, 57, 54, gradient(4, 54, "#77cafa", "#ffe4aa"));
  c.globalAlpha = 1;
  if (rain) {
    const cloud = night ? "#55526c" : "#8996a9";
    for (const [x,y] of [[21,14],[32,17],[46,14],[54,18]]) {
      oval(x,y,10,5,cloud);
      oval(x+3,y-3,6,5,cloud);
    }
  } else if (night) {
    oval(48,18,5,6,"#ffe9a7");
    oval(46,16,5,5,"#23264d");
  } else {
    oval(49,18,5,5,"#fff3c1");
  }
  for (let i=0; i<10; i++) {
    const h = 4+(i*7)%13;
    rect(11+i*5.5, 57-h, 6, h, "#40466d");
  }
  c = foreground.getContext("2d");
  c.clearRect(0, 0, 240, 110);
  rect(37, 3, 3, 56, wood); rect(10, 32, 57, 2, wood);
  rect(6, 58, 65, 3, trim); rect(7, 61, 63, 2, wood);
  glow(40, 45, 80, `rgba(255,225,164,${daylight*.32})`);
  // Books accumulate on the shelf above the computer.
  rect(190, 8, 47, 19, edge);
  rect(192, 10, 43, 15, "#423044");
  rect(188, 25, 50, 3, trim);
  const books = ["#718c88","#b39373","#b55767","#7973ab","#af795b"];
  for (let i=0; i<Math.ceil(values.discipline); i++) {
    const h=10+i*3%5, x=193+i*4;
    rect(x,25-h,3,h,books[i%5]);
    rect(x,26-h,3,1,"#e4c7a6");
  }
  // Monitor, desk, keyboard and upholstered chair.
  rect(184,40,49,32,edge); rect(186,42,45,27,"#222938");
  rect(206,72,5,4,edge); rect(198,75,21,2,"#958298");
  rect(175,80,62,4,wood); rect(175,79,62,2,trim);
  rect(178,84,4,14,wood); rect(231,84,4,14,wood);
  rect(180,77,18,2,"#a495a9"); rect(200,78,4,1,"#bca8ba");
  rect(160,68,4,19,"#684764"); rect(162,84,17,4,"#9d7487");
  rect(165,88,3,8,wood); rect(175,88,3,8,wood);

  // Ten slices of one four-leaf silhouette, with a visible empty outline.
  c.save(); c.translate(-5, 0);
  rect(161,5,28,30,wood); rect(163,7,24,26,"#bca98f");
  rect(174,22,1,7,"#655c48"); rect(175,28,3,1,"#655c48");
  const clover = new Path2D();
  for (const [x,y,angle] of [[171,16,-.7],[179,16,.7],[171,23,.7],[179,23,-.7]]) {
    clover.moveTo(x+5*Math.cos(angle),y+5*Math.sin(angle));
    clover.ellipse(x,y,5,4,angle,0,Math.PI*2);
  }
  c.fillStyle="#8d826c"; c.fill(clover);
  c.save(); c.clip(clover);
  for (let i=0; i<10; i++) {
    const fraction=Math.min(1,Math.max(0,values.happiness-i));
    if (fraction) rect(165+i*2,10,1.85*fraction,20,i%2 ? "#469456" : "#35824c");
  }
  c.restore();

  c.restore();
  function vine(x, y, length) {
    for(let i=0; i<length; i++) {
      const a=x+(i%2 ? 2 : -1);
      rect(x,y+i*4,1,5,"#5d783e");
      rect(a-1,y+i*4,4,3,i%2 ? "#688647" : "#486746");
      rect(a,y+i*4+2,2,2,"#77944c");
    }
  }
  for(const [x,n] of [[5,10],[13,5],[21,2],[70,6],[75,3],[212,1],[222,2],[232,1]]) vine(x,0,n);
  rect(6,80,33,4,edge); rect(7,80,31,2,trim);
  rect(11,84,3,13,wood); rect(34,84,3,13,wood);
  oval(117,96,59,9,"#49314e"); oval(117,95,57,8,"#c67b8b");
  oval(117,95,49,6,"#efab87"); oval(117,94,41,4,"#bf7889");
  if (values.bag) {
    paintPaperBag(c, 88, 85);
  } else if (values.dirty) {
    rect(90,95,8,3,"#805437"); rect(92,93,5,2,"#805437"); rect(93,91,2,2,"#805437");
  }
  if (values.warnBook) {
    rect(129,98,15,5,"#5e3d65"); rect(130,97,6,4,"#ffe7b0");
    rect(137,97,6,4,"#fff1c8"); rect(136,98,1,4,"#ab865c");
  }
  c.save(); c.translate(0,5);
  // A low bowl in the foreground. Each point adds one piece to the pile.
  oval(166,99,13,3,"#473345");
  rect(155,93,22,5,"#af5b47"); rect(157,98,18,2,"#824840");
  oval(166,93,12,4,"#e9ac79"); oval(166,93,10,2.7,"#5b3735");
  const kibble=[[159,93],[163,94],[168,94],[173,93],[161,91],
    [166,91],[171,91],[164,89],[169,89],[167,87]];
  kibble.forEach(([x,y],i) => {
    const portion=Math.min(1,Math.max(0,values.hunger-i));
    if (portion) {
      oval(x,y,2.4*portion,1.8*portion,"#b9824b");
      rect(x-portion,y-portion,portion,portion,"#f3c383");
    }
  });

  c.restore();
  // Clip the fill to the heart, so fractional life also shows accurately.
  const heart = new Path2D("M 6 94 L 8 92 L 11 92 L 14 95 L 17 92 L 20 92 L 22 94 L 22 98 L 14 106 L 6 98 Z");
  c.fillStyle="#492c47"; c.fill(heart);
  c.save(); c.clip(heart);
  const fillHeight=14*values.life/10;
  rect(6,106-fillHeight,16,fillHeight,"#f16a85");
  c.restore();
  c.strokeStyle="#ffb6bf"; c.lineWidth=1; c.stroke(heart);
  if (christmas) {
    rect(55,77,6,16,"#885d48");
    for (const [top,width,height] of [[24,18,26],[37,25,30],[52,34,32]]) {
      for (let y=0; y<height; y+=2) {
        const half=1+Math.floor(y*width/(2*height));
        rect(58-half,top+y,half*2,2, y%6 ? "#317354" : "#39825b");
      }
    }
  }
  // A fixed cat-shaped lamp on the shelf.
  c.save(); c.translate(-65, 0);
  if (lamp) glow(214,45,20,"rgba(255,184,76,.72)");
  const shell=lamp ? "#ffc56c" : "#816e84";
  rect(208,40,12,9,shell); rect(208,38,3,4,shell); rect(217,38,3,4,shell);
  rect(210,44,2,1,wood); rect(216,44,2,1,wood); rect(213,46,2,1,wood);
  rect(207,49,14,2,trim);
  c.restore();
}

function paintPlant(canvas) {
  const c = canvas.getContext("2d");
  c.clearRect(0,0,24,24);
  c.save(); c.translate(-10,-57);
  const rect = (x,y,w,h,color) => { c.fillStyle=color; c.fillRect(x,y,w,h); };
  const oval = (x,y,rx,ry,color) => {
    c.fillStyle=color; c.beginPath(); c.ellipse(x,y,rx,ry,0,0,2*Math.PI); c.fill();
  };
  for(const [x,y] of [[14,64],[18,60],[22,62],[26,61],[30,65]]) {
    oval(x,y,4,3,"#73934c"); c.beginPath(); c.moveTo(x,y+1); c.lineTo(24,73); c.strokeStyle="#527249"; c.lineWidth=1.5; c.stroke();
  }
  rect(19,72,10,8,"#a58cac"); rect(17,70,14,3,"#c6aec4");
  c.restore();
}

function paintPet(canvas, stage, sleeping, peeking, weight, tired, seated) {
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
  if (seated) {
    rect(outline, 12, top + 14, 7, 3);
    rect(outline, 19, top + 13, 7, 3);
    rect(body, 19, top + 13, 6, 1);
    rect(outline, 21, 19, 7, 3);
    rect(face, 22, 19, 5, 2);
  } else {
    rect(outline, 9, top + 15, 5, 2);
    rect(outline, 18, top + 15, 5, 2);
  }
  const eyeHeight = sleeping ? 1 : tired ? 2 : 3;
  rect(outline, 11, 15, sleeping ? 3 : 2, eyeHeight);
  rect(outline, 19, 15, sleeping ? 3 : 2, eyeHeight);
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

function paintCareItems(ctx, stage, sick) {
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

}

const ART = {
  feed:["🍲","#f4b24f"], snack:["🍪","#eb71bc"], play:["⚽","#659df2"],
  clean:["🧹","#48c9b0"], medicine:["🩹","#eb758f"], learn:["📖","#b284e8"],
  light:["🌙","#8d86ea"], new_egg:["🥚","#e0af81"],
};
function iconsOnly(config) {
  return config.icons_only ?? (config.button_labels === false);
}


class NiceTamagotchiCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.busy = new Set();
    this.onVisibility = () => this.syncIdle();
    this.observer = new IntersectionObserver(entries => {
      this.inView = entries.at(-1).isIntersecting;
      this.syncIdle();
    });
  }

  connectedCallback() {
    this.observeRoom();
    document.addEventListener("visibilitychange", this.onVisibility);
  }

  disconnectedCallback() {
    this.observer.disconnect();
    document.removeEventListener("visibilitychange", this.onVisibility);
    this.inView = false;
    this.syncIdle();
  }

  observeRoom() {
    this.inView = false;
    this.observer.disconnect();
    this.syncIdle();
    if (this.isConnected && this.detail) this.observer.observe(this.elements[".habitat"]);
  }

  syncIdle() {
    const room = this.elements?.[".habitat"];
    if (!room || !this.inView || document.hidden || !this.canIdle || !this.isConnected) {
      this.walkAnimation?.cancel();
      clearInterval(this.idleInterval);
      clearTimeout(this.idleEnd);
      this.idleInterval = null;
      if (room) delete room.dataset.idle;
      return;
    }
    if (this.idleInterval) return;
    this.idleInterval = setInterval(() => {
      const events = ["Spaziergang","Regal ansehen","Computer ansehen","Blumengießen","Staubsaugen","Ausflug"];
      const event = events[Math.floor(Math.random() * events.length)];
      room.dataset.idle = event;
      let duration = 5000 + Math.random() * 5000;
      const sprite = room.querySelector(".sprite");
      const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (event === "Spaziergang" || event === "Staubsaugen") {
        duration = event === "Staubsaugen" ? 24000 : 18000;
        if (!reduced) this.walkAnimation = sprite.animate([
          {translate:"0 0"}, {translate:"-40% 8%"}, {translate:"0 4%"},
          {translate:"40% 0"}, {translate:"0 0"}
        ], {duration, easing:"ease-in-out"});
      } else if (event === "Ausflug") {
        const outside = 6000 + Math.random() * 2000;
        duration = 12000 + outside;
        if (!reduced) this.walkAnimation = sprite.animate([
          {translate:"0 0",offset:0}, {translate:"-6% 8%",offset:1500/duration},
          {translate:"-220% 8%",offset:6000/duration},
          {translate:"-220% 8%",offset:(6000+outside)/duration},
          {translate:"-6% 8%",offset:1-1500/duration}, {translate:"0 0",offset:1}
        ], {duration});
      }
      this.idleEnd = setTimeout(() => delete room.dataset.idle, duration);
    }, 30000);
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
    this.roomKey = null;
    this.spriteKey = null;
    this.build();
    this.observeRoom();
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
    const pet = '<div class="sprite" aria-hidden="true"><canvas width="32" height="32"></canvas><i class="dream"><b>Z</b><b>Z</b><b>Z</b></i><strong class="bubble" hidden></strong><i class="alarm" hidden><i></i></i></div>';
    this.shadowRoot.innerHTML = `
      <style>
        .debug ol {list-style:none;padding-inline-start:0}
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
        .actions { display:grid; margin-top:12px; }
        .actions button { display: flex; align-items: center; gap: 6px; min-height: 44px;
          padding: 6px 8px; color: var(--primary-text-color); background: var(--secondary-background-color);
          border: 1px solid var(--divider-color); border-radius: 10px; font: inherit; cursor: pointer; }
        .actions button:disabled { opacity: .48; cursor: default; }
        .actions ha-icon { --mdc-icon-size: 19px; flex: 0 0 19px; }
        .error { color: var(--error-color); overflow-wrap: anywhere; margin-bottom: 0; }
        ha-card:has(.detail) { background:#141320; color:#f6efff; border-radius:20px; }
        .detail { padding:clamp(10px,3%,20px); }
        .pet-head { display:flex; align-items:center; gap:9px; margin-bottom:12px; }
        .pet-head ha-icon { color:#cea5ff; background:#322449; padding:6px; border-radius:10px; }
        .pet-head h2 { margin:0; flex:1; }
        .pet-head .weight { font-size:.8rem; color:#c8b9cf; margin:0; }
        .habitat { position:relative; isolation:isolate; display:grid; place-items:end center;
          aspect-ratio:24/11; padding:0; overflow:hidden; border:1px solid #62506c; }
        .room { position:absolute; inset:0; width:100%; height:100%; z-index:-1; }
        .habitat .sprite { z-index:1; pointer-events:none; width:auto; height:80%; aspect-ratio:1; }
        .foreground, .monitor { position:absolute; pointer-events:none; }
        .foreground { inset:0; }
        .monitor { left:77.5%; top:38.18%; width:18.75%; height:24.55%; object-fit:contain; background:#161924; }
        .habitat.playing .sprite { position:absolute; left:60%; bottom:13%; height:56%; }
        .habitat.playing canvas.awake { animation:none; }
        .habitat.dim { filter:brightness(.48) saturate(.8); }
        .actions { grid-template-columns:repeat(3,minmax(0,1fr)); gap:7px; }
        .actions button { flex-direction:column; justify-content:center; text-align:center;
          font-weight:650; font-size:clamp(.72rem,2.4vw,.95rem); padding:9px 3px; border-radius:15px;
          color:#fcf5ff; border:1px solid color-mix(in srgb,var(--accent) 72%,#504051);
          background:linear-gradient(145deg,color-mix(in srgb,var(--accent) 28%,#171522),#201d30);
          box-shadow:inset 0 1px 3px #ffffff18; }
        .actions button:disabled { opacity:.48; }
        .actions button:enabled:hover { filter:brightness(1.2); }
        .actions button:focus-visible { outline:2px solid white; }
        .art { font:normal 1.65rem/1.1 system-ui; }
        .actions [data-action=light], .actions [data-action=new_egg] { grid-column:1/-1; flex-direction:row; }
        .actions.icons { display:flex; flex-wrap:wrap; gap:5px; }
        .actions.icons button { flex:1 1 32px; min-width:0; min-height:38px; height:38px; padding:3px; border-radius:10px; }
        .actions.icons .art { font-size:1.25rem; }
        .sprite .dream b:first-child { left:56%; top:53%; font-size:.52em; }
        .sprite .dream b:nth-child(2) { left:65%; top:40%; font-size:.76em; }
        .sprite .dream b:nth-child(3) { left:75%; top:25%; font-size:1em; }
        .dream { font-size:10px; }
        .detail .dream { font-size:clamp(12px,2.8vw,22px); }
        .bubble { position:absolute; bottom:78%; left:6%; font:bold 9px/1.2 system-ui; color:#352639;
          background:#fff4df; border:1px solid #382c42; border-radius:6px 6px 1px 6px; padding:1px 3px; }
        .detail .bubble { font-size:clamp(12px,3vw,20px); padding:3px 8px; }
        .alarm { position:absolute; left:0; bottom:19%; width:24%; aspect-ratio:1;
          border-radius:50%; border:2px solid #975970; box-sizing:border-box;
          background:linear-gradient(#624352 0 0) center top/8% 18%,linear-gradient(#624352 0 0) right center/18% 8%,
            linear-gradient(#624352 0 0) center bottom/8% 18%,linear-gradient(#624352 0 0) left center/18% 8%,#ffe4b2;
          background-repeat:no-repeat; box-shadow:-.15em .22em 0 -.12em #975970,.15em .22em 0 -.12em #975970; }
        .alarm::before,.alarm::after { content:""; position:absolute; top:-22%; width:43%; height:24%;
          background:#d68993; border-radius:80% 80% 20% 20%; }
        .alarm::before {left:-9%;transform:rotate(-35deg)} .alarm::after {right:-9%;transform:rotate(35deg)}
        .plant {position:absolute;left:4.167%;top:51.82%;width:10%;height:21.82%;transform-origin:50% 92%}
        [data-idle="Blumengießen"] .plant {animation:sway .65s alternate infinite}
        @keyframes sway {to {transform:rotate(5deg)}}
        .habitat[data-idle="Blumengießen"] .sprite {translate:-65% 0}
        .habitat[data-idle="Blumengießen"] .sprite::after {content:"";position:absolute;left:8%;bottom:32%;width:17%;height:13%;background:#78a397;border-radius:20% 20% 35% 35%;box-shadow:-.22em -.12em 0 -.03em #78a397,.22em -.08em 0 -.04em #456d67;rotate:-18deg}
        .habitat[data-idle="Staubsaugen"] .sprite::after {content:"";position:absolute;left:14%;bottom:18%;width:18%;height:5%;background:#726c93;box-shadow:4px -3px #8f899a;transform:rotate(-12deg)}
        .habitat[data-idle$="ansehen"] .sprite {translate:25% 0;rotate:4deg}
        .habitat.learning .sprite::after {content:"📖";position:absolute;left:40%;bottom:18%;animation:sway .55s infinite alternate}
        .target {position:absolute;z-index:2;background:transparent;border:0;padding:0;cursor:pointer}
        .target:disabled {pointer-events:none}
        .target:focus-visible {outline:2px solid #ffe4a8}
        .target[data-action=play] {left:76%;top:35%;width:22%;height:36%}
        .target[data-action=feed] {left:63%;top:82.55%;width:13%;height:17%}
        .target[data-action=clean] {left:35%;top:76%;width:8%;height:19%}
        .target[data-action=medicine]:enabled {pointer-events:auto}
        .target[data-action=medicine] {inset:17% 18% 13%}
        .target[data-action=rope] {z-index:0;left:30%;top:26%;width:10%;height:22%;color:#e1ad72}
        .coil {display:block;width:48%;height:60%;margin:auto;border:2px solid currentColor;border-radius:48%;box-shadow:2px 0 #997453,-2px 0 #997453}
        .coil::after {content:"";position:absolute;bottom:5%;left:58%;height:30%;border-left:3px solid #bd7054;rotate:-18deg}
        .record {position:absolute;left:45%;top:6%;color:#ffdc91;background:#3c3246;border:2px solid #906850;padding:0 3px;font:bold .7rem monospace}
        .target[data-action=jump] {left:32%;top:28%;width:37%;height:64%;border-radius:50%;border:3px solid #e8ba81;color:#fff4da;font-weight:bold;text-shadow:0 1px 3px #211}
        .target[data-action=jump] span {position:absolute;top:-1.6em;left:0;width:100%;background:#372d46;border-radius:6px}
        @media(prefers-reduced-motion:reduce){.habitat[data-idle] .sprite,.habitat .plant {animation:none}}
        .alarm i { position:absolute; left:45%; bottom:50%; width:10%; height:43%; background:#4d3345;
          transform-origin:50% 100%; transform:rotate(var(--hand)); }
        .effects { position:absolute; inset:0; pointer-events:none; }
        .effects i { position:absolute; width:.8%; aspect-ratio:1; background:#fff3ce;
          box-shadow:0 0 3px #ffe4ae; animation:shimmer 3.1s ease-in-out infinite alternate; }
        .lights { transform:translateX(-2.5%); }
        .lights i { border-radius:50%; background:#fff2ca; box-shadow:0 0 4px 1px #ffdb8d; }
        .drops { clip-path:inset(3.7% 72.1% 48.1% 4.2%); }
        .drops i { width:.52%; height:3%; background:#c5e0f9; border-radius:80%;
          box-shadow:none; animation:slide 2.8s linear infinite; }
        @keyframes shimmer { from {opacity:.38} to {opacity:1} }
        @keyframes slide { from {transform:translateY(-120%)} to {transform:translateY(1650%)} }
        @media (prefers-reduced-motion:reduce) {
          .effects i {animation:none} .drops i:nth-child(odd) {transform:translateY(540%)}
          .drops i:nth-child(even) {transform:translateY(950%)}
        }
      </style>
      <ha-card>
        ${this.detail ? `
          <div class="detail">
            <div class="pet-head"><ha-icon icon="mdi:paw"></ha-icon><h2 class="name"></h2><p class="weight secondary" title="Gewicht"><ha-icon icon="mdi:weight-kilogram" aria-label="Gewicht"></ha-icon> <span></span></p></div>
            <div class="habitat"><canvas class="room" width="240" height="110" aria-hidden="true"></canvas>
              ${scenePoints("stars", [[15,18],[31,8],[54,25],[62,11],[23,31]])}
              ${scenePoints("drops", [[14,5],[21,5],[29,5],[35,5],[44,5],[52,5],[63,5]])}
              <canvas class="foreground" width="240" height="110" aria-hidden="true"></canvas>
              <img class="monitor" hidden alt="Steam-Spiel auf Pauls Monitor">
              ${scenePoints("lights", [[64,30],[61,40],[67,46],[58,55],[69,60],[62,67],[54,76],[73,79]])}
              <canvas class="plant" width="24" height="24" aria-hidden="true"></canvas>
              <span class="record" title="Seilsprungrekord"></span>
              ${pet}
              ${["play","clean","feed","rope","jump"].map(key => {
                const name = ACTIONS[key]?.[1] ?? (key === "rope" ? "Seilspringen" : "Springen");
                return `<button class="target" data-action="${key}" aria-label="${name}" title="${name}">${key === "rope" ? '<i class="coil"></i>' : key === "jump" ? '<span></span>' : ''}</button>`;
              }).join("")}</div>
            <div class="actions ${iconsOnly(this.config) ? "icons" : ""}">
              ${Object.entries(ACTIONS).map(([key, [icon, label]]) => `
                <button type="button" data-action="${key}" style="--accent:${ART[key][1]}"><i class="art" aria-hidden="true">${ART[key][0]}</i><span>${label}</span></button>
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
    for (const selector of [".sprite canvas", ".room", ".bubble", ".alarm", ".compact", ".name", ".status", ".habitat", ".weight span", ".error"]) {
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
    if (this.detail) {
      paintPlant(this.shadowRoot.querySelector(".plant"));
      const sprite = this.shadowRoot.querySelector(".sprite");
      sprite.removeAttribute("aria-hidden");
      sprite.insertAdjacentHTML("beforeend", '<button class="target" data-action="medicine" aria-label="Medizin geben" title="Medizin geben"></button>');
    }
    this.buttons = [...this.shadowRoot.querySelectorAll("[data-action]")];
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
      !this.detail && STAGES[stage], sleep && "Schläft", attributes.lesson_warning && "Weitere Lektion macht krank", attributes.sick && "Krank", attributes.exhaustion_minutes > 0 && `Noch ${attributes.exhaustion_minutes} Min. Schlaf`, attributes.dirty && "Haufen", attributes.bag && "Papiertüte",
    ].filter(Boolean);
    this.elements[".name"].textContent = [attributes.pet_name ?? "Tamagotchi",
      this.detail && available && STAGES[stage]].filter(Boolean).join(" · ");
    const description = available ? status.join(" · ") : "Haustier nicht verfügbar";
    if (this.detail) {
      this.elements[".habitat"].setAttribute("role","group");
      this.elements[".habitat"].setAttribute("aria-label", [
        this.elements[".name"].textContent, description,
        ...[["energy","Energie"],["hunger","Hunger"],["happiness","Glücklich"],
            ["life","Leben"],["discipline","Disziplin"]]
          .filter(([key]) => attributes[key] != null)
          .map(([key,label]) => label + " " + attributes[key]),
      ].filter(Boolean).join(" · "));
    } else {
      this.elements[".status"].textContent = description;
      this.elements[".compact"].setAttribute("aria-label", [this.elements[".name"].textContent,description].join(" · "));
    }
    const canvas = this.elements[".sprite canvas"];
    const bubble = this.elements[".bubble"];
    bubble.textContent = attributes.greeting || "";
    bubble.hidden = !bubble.textContent;
    const minutes = Number(attributes.exhaustion_minutes) || 0;
    const alarm = this.elements[".alarm"];
    alarm.hidden = !sleep || minutes <= 0;
    alarm.style.setProperty("--hand", (minutes * 3) + "deg");
    alarm.title = minutes + " Minuten bis zur Erholung";
    const weather = weatherForPet(this.homeAssistant?.states ?? {}, attributes.environment_entities);
    const localParts = new Intl.DateTimeFormat("en-GB", {
      timeZone:this.homeAssistant?.config?.time_zone, month:"numeric", day:"numeric",
      hour:"numeric", hourCycle:"h23",
    }).formatToParts(new Date());
    const local = Object.fromEntries(localParts.map(({type,value}) => [type,Number(value)]));
    const sun = this.homeAssistant?.states?.["sun.sun"]?.state;
    const night = sun === "below_horizon" || (sun !== "above_horizon" && (local.hour < 7 || local.hour >= 20));
    if (this.detail) {
      const rain = weather.umbrella === "rain";
      const christmas = this.config.celebrate === true && local.month === 12 && local.day <= 26;
      const day = weather.daylight ?? (night ? .05 : .85);
      const lamp = attributes.light_on !== false && (weather.daylight === null ? day < .5 : weather.dark);
      this.elements[".habitat"].classList.toggle("dim", attributes.light_on === false &&
        (weather.daylight === null ? night : weather.dark));
      const values = {};
      for (const key of ["discipline","happiness","life","hunger"]) {
        values[key] = Math.max(0, Math.min(10, Number(attributes[key]) || 0));
      }
      const habitat = this.elements[".habitat"];
      const learning = Boolean(attributes.learning);
      habitat.classList.toggle("learning", learning);
      values.warnBook = Boolean(attributes.lesson_warning && !learning);
      this.canIdle = available && stage !== "ended" && stage !== "egg" && !sleep &&
        !learning && !attributes.sick && !attributes.playing_until && !attributes.rope_target && !this.busy.size;
      this.syncIdle();
      this.shadowRoot.querySelector(".record").textContent = "🏆 " + (attributes.rope_best || 0);
      const jump = this.shadowRoot.querySelector(".target[data-action=jump]");
      if (attributes.rope_target && jump.dataset.target !== String(attributes.rope_target)) {
        const left = Math.max(0, attributes.rope_target * 1000 - Date.now());
        jump.dataset.target = attributes.rope_target;
        if (attributes.rope_score && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
          this.elements[".sprite canvas"].animate([{translate:"0 0"},{translate:"0 -15%"},{translate:"0 0"}],350);
        }
        jump.getAnimations().forEach(animation => animation.cancel());
        jump.animate([{transform:"scaleY(.4)",borderColor:"#dda975"},{transform:"scaleY(1)",borderColor:"#7cff93"}],
          {duration:left,fill:"forwards"});
        jump.querySelector("span").textContent = "Springen · " + (attributes.rope_score || 0);
      }
      const playing = Boolean(attributes.playing_until);
      this.elements[".habitat"].classList.toggle("playing", playing);
      const screen = this.shadowRoot.querySelector(".monitor");
      const art = playing && /^\d+$/.test(attributes.game_id) ? "/nice_tamagotchi/art/" + attributes.game_id + ".jpg" : "";
      screen.hidden = !art;
      if (art && screen.getAttribute("src") !== art) screen.src = art;
      values.dirty = attributes.dirty;
      values.bag = attributes.bag;
      const roomKey = [day, lamp, night, rain, christmas, ...Object.values(values)].join(":");
      if (this.roomKey !== roomKey) {
        paintRoom(this.elements[".room"], this.shadowRoot.querySelector(".foreground"), day, lamp, night, rain, christmas, values);
        this.shadowRoot.querySelector(".drops").hidden = !rain;
        this.shadowRoot.querySelector(".stars").hidden = !night || rain;
        this.shadowRoot.querySelector(".lights").hidden = !christmas;
        this.roomKey = roomKey;
      }
    }
    const tired = attributes.tired ?? (attributes.energy != null && attributes.energy < 3);
    const seated = this.detail && Boolean(attributes.playing_until);
    const spriteKey = [seated, stage, sleep, tired, night, attributes.weight, attributes.sick, attributes.lesson_warning, weather.scarf, weather.dark, weather.umbrella, attributes.dirty, attributes.bag].join(":");
    if (this.spriteKey !== spriteKey) {
      this.spriteKey = spriteKey;
      canvas.parentElement.dataset.stage = stage;
      canvas.parentElement.classList.toggle("asleep", sleep);
      paintPet(canvas, stage, sleep, this.minimal, attributes.weight ?? 1, tired, seated);
      paintWeather(canvas, stage, weather, this.detail, !this.detail && night && !sleep);
      if (!this.detail && attributes.bag) {
        paintPaperBag(canvas.getContext("2d"), 23, 12, .75);
      } else if (!this.detail && attributes.dirty) {
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#805437";
        ctx.fillRect(25, 18, 6, 3);
        ctx.fillRect(26, 16, 4, 2);
        ctx.fillRect(27, 14, 2, 2);

      }
      paintCareItems(canvas.getContext("2d"), stage, attributes.sick);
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
        const time = new Date(entry.at * 1000).toLocaleTimeString("de-DE", {hour:"2-digit", minute:"2-digit", timeZone:this.homeAssistant?.config?.time_zone});
        const deltas = Object.entries(entry.changes).map(([key, value]) => {
          const unit = key === "Gewicht" ? " kg" : "";
          return key + " " + value.toLocaleString("de-DE", {signDisplay:"always", maximumFractionDigits:2}) + unit +
          (entry.totals?.[key] == null ? "" : " (" + entry.totals[key].toLocaleString("de-DE", {maximumFractionDigits:2}) + unit + ")");
        });
        const named = ["fängt an, am Computer zu spielen.", "hat am Computer gespielt."].includes(entry.event);
        const event = named ? (attributes.pet_name || "Tamagotchi") + " " + entry.event : entry.event;
        row.textContent = [time, event, ...deltas].join(" · ");
        return row;
      });
      log.replaceChildren(...rows);
    }
    this.elements[".habitat"].classList.toggle("sleeping", sleep);
    this.elements[".weight span"].textContent = available
      ? `${Number(attributes.weight).toLocaleString("de-DE")} kg` : "";
    for (const button of this.buttons) {
      const action = button.dataset.action;
      button.hidden = action === "new_egg";
      button.disabled = !available || this.busy.size > 0
        || !attributes.available_actions?.includes(action)
        || !this.homeAssistant.states[this.buttonEntity(action)];
      if (button.classList.contains("target")) {
        button.hidden = action === "jump" ? !attributes.rope_target :
          action === "rope" ? Boolean(attributes.rope_target) : button.disabled;
        continue;
      }
      if (action === "light") {
        button.querySelector(".art").textContent = (attributes.light_on ?? !sleep) ? "🌙" : "☀️";
        button.querySelector("span").textContent = (attributes.light_on ?? !sleep) ? "Licht aus" : "Licht an";
      }
      const label = button.querySelector("span");
      label.hidden = iconsOnly(this.config);
      button.title = label.textContent;
      button.setAttribute("aria-label", label.textContent);
    }
  }

  buttonEntity(action) {
    if (action === "light") return this.config.light_switch ?? "switch.nice_tamagotchi_light";
    return this.config.buttons?.[action] ?? `button.nice_tamagotchi_${action}`;
  }

  async press(action) {
    if (this.busy.size) return;
    const feedback = this.elements[".error"];
    this.busy.add(action);
    feedback.hidden = true;
    this.update();
    try {
      const entity_id = this.buttonEntity(action);
      if (action === "light") {
        const service = this.homeAssistant.states[entity_id]?.state === "on" ? "turn_off" : "turn_on";
        await this.homeAssistant.callService("switch", service, {entity_id});
      } else {
        await this.homeAssistant.callService("button", "press", {entity_id});
      }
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
        [hidden] { display:none !important; }
        label:has(input[type="checkbox"]) { display:flex; align-items:center; gap:8px; }
        input[role="switch"] { appearance:none; padding:0; position:relative; cursor:pointer;
          width:34px; height:20px; border-radius:12px; background:#777; }
        input[role="switch"]::after { content:""; position:absolute; top:2px; left:2px; width:14px; height:14px; border-radius:50%; background:white; }
        input[role="switch"]:checked { background:var(--primary-color,#7462bf); }
        input[role="switch"]:checked::after { left:16px; }
        input[type="color"] { min-width:64px; height:38px; }
        input,select { font:inherit; padding:9px; color:inherit; background:var(--card-background-color);
          border:1px solid var(--divider-color); border-radius:6px; }
      </style>
      <label>Widget<select id="mode"><option value="compact">Kompakt</option><option value="minimal">Minimal</option><option value="detail">Detail</option></select></label>
      <div id="appearance">
        <label><input data-setting="show_border" role="switch" type="checkbox">Rahmen anzeigen</label>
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
      <div id="detail-fields">
      <label><input data-setting="celebrate" role="switch" type="checkbox">Feste feiern</label>
      <label id="labels-field"><input data-setting="icons_only" role="switch" type="checkbox">Nur Symbole</label>
      <label id="debug-field"><input data-setting="debug" role="switch" type="checkbox">Debug-Protokoll anzeigen</label>
      </div>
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
    this.shadowRoot.querySelector("#detail-fields").hidden = this.mode.value !== "detail";
    this.shadowRoot.querySelector("#compact-fields").hidden = this.mode.value !== "compact";
    for (const control of this.settings) {
      const key = control.dataset.setting;
      if (key === "icons_only") control.checked = iconsOnly(config);
      else if (control.type === "checkbox") control.checked = ["debug","celebrate"].includes(key) ? config[key] === true : config[key] !== false;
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
