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
  const SOILS = { light: "light land", medium: "medium land", heavy: "heavy land" };
  const IRRIGATION = { none: "no irrigation", some: "some irrigation", plenty: "plenty of irrigation" };
  const CHOICES = ["county", "soil", "irrigation"];
  const STYLES = {
    "Suits": "r-suits",
    "Possible": "r-possible",
    "Unsuitable": "r-unsuitable",
    "Too close to call": "r-close",
  };
  const ORDER = ["Suits", "Possible", "Too close to call", "Unsuitable"];

  // What a rating leaves out, in the words a farmer would want to hear.
  const CAUTIONS = {
    "winter-wheat": "Assumes working drains. Published figures put the value of water on cereals below its cost.",
    "potatoes": "Stones, slope, blight and wet harvests are not checked. Assumes working drains.",
    "forage-maize": "Assumes no film. A wet harvest can still damage the soil, and that is not checked.",
    "soya": "Wet harvests and markets are not checked.",
    "sunflower": "Dry summers, wet harvests, disease and birds are not checked.",
    "wine-grapes": "Dry summers, slope and spring frost are not checked. The wet ground test was not written for vines.",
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
  }

  function countyLabel(value) {
    return Object.values(data.counties).map((places) => places[value]).find(Boolean);
  }

  function listInWords(names) {
    if (names.length < 2) return names.join("");
    return `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
  }

  function cropNames(test) {
    return data.crops.filter((crop) => test(crop.slug)).map((crop) => crop.name.toLowerCase());
  }

  /** What suits today, in one sentence. */
  function headline(ratings) {
    const suits = cropNames((slug) => ratings[slug][0].rating === "Suits");
    return suits.length ? `Suits now: ${listInWords(suits)}.` : "None of our six crops fully suits this land now.";
  }

  /** What water changes today: the gain from irrigating, or the loss without it. */
  function irrigationSentence(byIrrigation, irrigation) {
    const scoreNow = (choice, slug) => byIrrigation[choice][slug][0].score;
    const compare = irrigation === "none" ? "plenty" : irrigation;
    const helped = cropNames((slug) => scoreNow(compare, slug) > scoreNow("none", slug));
    if (!helped.length) return "Irrigation does not change any of today’s ratings on this land.";
    return irrigation === "none"
      ? `Irrigation would raise today’s rating for ${listInWords(helped)}.`
      : `Without irrigation, today’s rating would be lower for ${listInWords(helped)}.`;
  }

  /** Warn when another soil rates the same, so nobody reads it as "soil makes no difference". */
  function sameRatingSentence(bySoil, soil, irrigation) {
    const today = (name) => data.crops.map((crop) => bySoil[name][irrigation][crop.slug][0].rating).join();
    const same = Object.keys(SOILS).filter((other) => other !== soil && today(other) === today(soil));
    if (!same.length) return "";
    return `Today’s ratings here are the same on ${listInWords(same.map((name) => SOILS[name]))}. `
      + "Our checks found no difference, but soil still affects yield, workability and cost, which we do not test.";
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

  /** What holds the crop back, then the figures behind it. */
  function reasonInWords(cell) {
    const problem = cell.heldBackBy ? `held back by ${cell.heldBackBy}. ` : "";
    return `${problem}${cell.figure[0].toUpperCase()}${cell.figure.slice(1)}.`;
  }

  /** One crop: ratings in view, the reasons one tap away. */
  function cropRow(crop, cells) {
    const summary = make("summary", {}, [
      make("span", { class: "yl-crop", text: crop.name }),
      ...cells.map((cell, i) => ratingCell(cell, PERIODS[i])),
      make("span", { class: "yl-why", text: "Why?" }),
    ]);
    const figures = make("ul", {}, cells.map((cell, i) =>
      make("li", { text: `${PERIODS[i]}: ${reasonInWords(cell)}` })));
    const reasons = make("div", { class: "yl-reasons" }, [
      make("p", {}, [make("strong", { text: "The rule: " }), `${crop.rule}. Every crop is also marked down where the ground stays too wet.`]),
      make("p", {}, [make("strong", { text: "What we found here" })]),
      figures,
      make("p", {}, [make("strong", { text: "Watch out: " }), CAUTIONS[crop.slug]]),
      make("p", {}, [make("strong", { text: "Evidence: " }), `${crop.evidence}. `,
        make("a", { href: `evidence.html#${crop.slug}`, text: `Sources and farm reports` })]),
    ]);
    return make("details", { class: "yl-row" }, [summary, reasons]);
  }

  function waterLines({ dryness, wetDays }) {
    return [
      make("p", { class: "yl-water" }, [
        make("strong", { text: "Summer dryness: " }),
        `by its driest point, grass would be ${dryness[0][0]} mm short of water now, and ${dryness[2][0]} to ${dryness[2][1]} mm around 2046. `,
        make("a", { href: "water.html", text: "What that means for irrigation" }),
      ]),
      make("p", { class: "yl-water" }, [
        make("strong", { text: "Wet ground: " }),
        `the soil is full of water about ${wetDays[0][0]} days a year now, ${wetDays[2][0]} to ${wetDays[2][1]} around 2046.`,
      ]),
    ];
  }

  function show() {
    const [county, soil, irrigation] = CHOICES.map((name) => form.elements[name].value);
    answer.replaceChildren();
    if (!county || !soil) {
      const missing = [!county && "county", !soil && "soil"].filter(Boolean).join(" and ");
      answer.append(make("p", { class: "yl-prompt", text: `Choose your ${missing} to see the answer.` }));
      return;
    }

    const place = data.answers[county];
    const ratings = place.ratings[soil][irrigation];
    const rank = (crop) =>
      ORDER.indexOf(ratings[crop.slug][0].rating) * 10 + ORDER.indexOf(ratings[crop.slug][2].rating);
    const crops = [...data.crops].sort((a, b) => rank(a) - rank(b));

    answer.append(
      make("h2", { class: "yl-title", text: `${countyLabel(county)}, ${SOILS[soil]}, ${IRRIGATION[irrigation]}` }),
      make("p", { class: "yl-headline", text: headline(ratings) }),
      make("p", { text: irrigationSentence(place.ratings[soil], irrigation) }),
    );
    const { up, down } = changes(ratings);
    if (up.length) answer.append(make("p", { text: `Better by 2046: ${listInWords(up)}.` }));
    if (down.length) answer.append(make("p", { text: `Harder or less certain by 2046: ${listInWords(down)}.` }));

    const sameRating = sameRatingSentence(place.ratings, soil, irrigation);
    if (sameRating) answer.append(make("p", { text: sameRating }));

    answer.append(
      make("div", { class: "yl-rows" }, crops.map((crop) => cropRow(crop, ratings[crop.slug]))),
      ...waterLines(place),
      make("p", { class: "yl-note", text: "Based on one point in the county and an example soil, so it is a guide to the area, not to your field." }),
    );
  }

  function readAddress() {
    const saved = new URLSearchParams(location.hash.slice(1));
    for (const name of CHOICES) {
      const value = saved.get(name);
      if (value === null) continue;
      form.elements[name].value = value;
      // An unknown value from an old or mistyped link leaves the choice empty.
      if (form.elements[name].selectedIndex === -1) form.elements[name].selectedIndex = 0;
    }
  }

  function saveAddress() {
    const chosen = new URLSearchParams();
    for (const name of CHOICES) {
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
