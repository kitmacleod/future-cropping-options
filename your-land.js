// The "Your land" chooser on the first page.
//
// Every answer is worked out in advance by src/cropping_options/your_land.py.
// This script picks out the one that matches the visitor's choices and shows it.
//
// Privacy: choices are kept after the "#" in the page address, so a visitor can
// bookmark or share an answer. Browsers never send that part to any website, and
// the visitor counter does not record it.

(function () {
  "use strict";

  const PERIODS = ["Now", "Next 10 years", "Around 2046"];
  const SOILS = { medium: "heavier land", light: "light land" };
  const STYLES = {
    "Suits": "r-suits",
    "Possible": "r-possible",
    "Unsuitable": "r-unsuitable",
    "Too close to call": "r-close",
  };
  const ORDER = ["Suits", "Possible", "Too close to call", "Unsuitable"];

  // What a rating leaves out, in the words a farmer would want to hear.
  const CAUTIONS = {
    "winter-wheat": "Waterlogging is not tested, so wet ground looks better than it should.",
    "potatoes": "“Possible” means it would need irrigation. Waterlogging is not tested.",
    "forage-maize": "Judged on warmth only, without film. Soil is not checked.",
    "soya": "Judged on warmth only. Soil, wet harvests and markets are not checked.",
    "sunflower": "Judged on warmth only. Soil, wet harvests, disease and birds are not checked.",
    "wine-grapes": "Judged on warmth only. Soil, slope and spring frost are not checked.",
  };

  const form = document.getElementById("your-land");
  const answer = document.getElementById("your-land-answer");
  const dataBlock = document.getElementById("your-land-data");
  if (!form || !answer || !dataBlock) return;
  const data = JSON.parse(dataBlock.textContent);

  /** Make an element. Text is always set as text, never as HTML. */
  function make(tag, options = {}, children = []) {
    const { text, ...attributes } = options;
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
    element.append(...children);
    return element;
  }

  function fillChoices() {
    for (const [nation, places] of Object.entries(data.counties)) {
      const group = make("optgroup", { label: nation });
      for (const [value, label] of Object.entries(places)) {
        group.append(make("option", { value, text: label }));
      }
      form.elements.county.append(group);
    }
    const otherCrop = form.elements.crop.querySelector("[value=other]");
    for (const crop of data.crops) {
      otherCrop.before(make("option", { value: crop.slug, text: crop.name }));
    }
  }

  function countyLabel(value) {
    return Object.values(data.counties).map((places) => places[value]).find(Boolean);
  }

  function listInWords(names) {
    if (names.length < 2) return names.join("");
    return `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
  }

  /** The visitor's own crop in one sentence. */
  function ownCropSentence(crop, cells) {
    const [now, soon, later] = cells.map((cell) => cell.rating.toLowerCase());
    if (now === soon && soon === later) return `${crop.name}: ${now} now, with no change by 2046.`;
    if (soon === later) return `${crop.name}: ${now} now, then ${later} from the next 10 years on.`;
    if (now === soon) return `${crop.name}: ${now} now and over the next 10 years, then ${later} around 2046.`;
    return `${crop.name}: ${now} now, ${soon} over the next 10 years, ${later} around 2046.`;
  }

  /** Crops that move up or down between now and around 2046. */
  function changes(ratings) {
    const moved = { up: [], down: [] };
    for (const crop of data.crops) {
      const [now, , later] = ratings[crop.slug];
      if (later.rating === now.rating) continue;
      (later.score > now.score ? moved.up : moved.down).push(crop.name.toLowerCase());
    }
    return moved;
  }

  function ratingCell(cell, period) {
    return make("span", { class: "yl-cell" }, [
      make("span", { class: "yl-period", text: period }),
      make("span", { class: STYLES[cell.rating], text: cell.rating }),
      make("span", { class: "yl-vote", text: cell.vote }),
    ]);
  }

  /** One crop: ratings in view, the reasons one tap away. */
  function cropRow(crop, cells, isOwnCrop) {
    const name = make("span", { class: "yl-crop", text: crop.name });
    if (isOwnCrop) name.append(make("span", { class: "yl-own", text: "your crop" }));
    const summary = make("summary", {}, [
      name,
      ...cells.map((cell, i) => ratingCell(cell, PERIODS[i])),
      make("span", { class: "yl-why", text: "Why?" }),
    ]);
    const figures = make("ul", {}, cells.map((cell, i) =>
      make("li", { text: `${PERIODS[i]}: ${cell.figure}` })));
    const reasons = make("div", { class: "yl-reasons" }, [
      make("p", {}, [make("strong", { text: "The rule: " }), `${crop.rule}.`]),
      make("p", {}, [make("strong", { text: "What we found here" })]),
      figures,
      make("p", {}, [make("strong", { text: "Watch out: " }), CAUTIONS[crop.slug]]),
      make("p", {}, [make("strong", { text: "Evidence: " }), `${crop.evidence}. `,
        make("a", { href: `evidence.html#${crop.slug}`, text: `Sources and farm reports` })]),
    ]);
    return make("details", { class: "yl-row" }, [summary, reasons]);
  }

  function drynessLine(ranges) {
    const [now, , later] = ranges;
    return make("p", { class: "yl-water" }, [
      make("strong", { text: "Summer dryness: " }),
      `${now[0]} mm short of water now, ${later[0]} to ${later[1]} mm around 2046. `,
      make("a", { href: "water.html", text: "What that means for irrigation" }),
    ]);
  }

  function show() {
    const county = form.elements.county.value;
    const soil = form.elements.soil.value;
    const cropChoice = form.elements.crop.value;
    answer.replaceChildren();
    if (!county || !soil) {
      const missing = [!county && "county", !soil && "soil"].filter(Boolean).join(" and ");
      answer.append(make("p", { class: "yl-prompt", text: `Choose your ${missing} to see the answer.` }));
      return;
    }

    const { ratings: bySoil, dryness } = data.answers[county];
    const ratings = bySoil[soil];
    const own = data.crops.find((crop) => crop.slug === cropChoice);
    const rank = (crop) =>
      ORDER.indexOf(ratings[crop.slug][0].rating) * 10 + ORDER.indexOf(ratings[crop.slug][2].rating);
    const others = data.crops.filter((crop) => crop !== own).sort((a, b) => rank(a) - rank(b));

    answer.append(make("h2", { class: "yl-title", text: `${countyLabel(county)}, ${SOILS[soil]}` }));
    if (own) {
      answer.append(make("p", { class: "yl-headline", text: ownCropSentence(own, ratings[own.slug]) }));
    } else if (cropChoice === "other") {
      answer.append(make("p", { text: "We cover six crops so far, and yours is not one of them yet. Here is how those six compare." }));
    }
    const { up, down } = changes(ratings);
    if (up.length) answer.append(make("p", { text: `Better by 2046: ${listInWords(up)}.` }));
    if (down.length) answer.append(make("p", { text: `Harder or less certain by 2046: ${listInWords(down)}.` }));

    const rows = [...(own ? [own] : []), ...others];
    answer.append(
      make("div", { class: "yl-rows" }, rows.map((crop) => cropRow(crop, ratings[crop.slug], crop === own))),
      drynessLine(dryness),
      make("p", { class: "yl-note", text: "Based on one point in the county and an example soil, so it is a guide to the area, not to your field." }),
    );
  }

  function readAddress() {
    const saved = new URLSearchParams(location.hash.slice(1));
    for (const name of ["county", "soil", "crop"]) {
      const value = saved.get(name);
      if (value === null) continue;
      form.elements[name].value = value;
      // An unknown value from an old or mistyped link leaves the choice empty.
      if (form.elements[name].selectedIndex === -1) form.elements[name].selectedIndex = 0;
    }
  }

  function saveAddress() {
    const chosen = new URLSearchParams();
    for (const name of ["county", "soil", "crop"]) {
      if (form.elements[name].value) chosen.set(name, form.elements[name].value);
    }
    history.replaceState(null, "", `#${chosen}`);
  }

  fillChoices();
  readAddress();
  show();
  form.hidden = false;
  form.addEventListener("change", () => { saveAddress(); show(); });
  form.addEventListener("submit", (event) => event.preventDefault());
  window.addEventListener("hashchange", () => { readAddress(); show(); });
})();
