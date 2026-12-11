const PALETTES = {
  baby: ["#f3bf80", "#ffe4ab"],
  child: ["#a9d795", "#d0efa8"],
  teen: ["#92b9ef", "#c5e0ff"],
  adult: ["#c2adef", "#e7d5ff"],
  senior: ["#c9b5b2", "#efe1d2"],
};

export function paintWeather(canvas, stage, weather, detail, lantern) {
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
export function scenePoints(kind, points) {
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

export function paintRoom(canvas, foreground, daylight, lamp, night, rain, christmas, values) {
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

export function paintPlant(canvas) {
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

export function paintPet(canvas, stage, sleeping, peeking, weight, tired, seated) {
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

export function paintCareItems(ctx, stage, sick) {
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

export function paintWaste(canvas, bag, dirty) {
  if (bag) {
    paintPaperBag(canvas.getContext("2d"), 23, 12, .75);
  } else if (dirty) {
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#805437";
    ctx.fillRect(25, 18, 6, 3);
    ctx.fillRect(26, 16, 4, 2);
    ctx.fillRect(27, 14, 2, 2);
  }
}
