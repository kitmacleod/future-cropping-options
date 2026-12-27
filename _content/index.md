```{=html}
<form id="your-land" hidden>
  <div class="yl-field">
    <label for="yl-county">Select county</label>
    <select id="yl-county" name="county"><option value="">Choose…</option></select>
  </div>
  <div class="yl-field">
    <label for="yl-soil">Select soil</label>
    <select id="yl-soil" name="soil">
      <option value="">Choose…</option>
      <option value="light">Light (loamy sand)</option>
      <option value="medium">Medium (clay loam)</option>
      <option value="heavy">Heavy (clay)</option>
    </select>
  </div>
  <div class="yl-field">
    <label for="yl-irrigation">Select irrigation</label>
    <select id="yl-irrigation" name="irrigation">
      <option value="none">None</option>
      <option value="some">Some (about 50 mm a year)</option>
      <option value="plenty">Plenty (all the crop needs)</option>
    </select>
  </div>
</form>
<p class="yl-help">We cover 12 counties so far, with one point in each. If yours is not listed, the nearest one is only a rough guide. “Some” is about two passes of 25 mm, or 500 m³ a hectare. Your choices stay on your device.</p>
<div id="your-land-answer" aria-live="polite"></div>
<noscript><p>The chooser needs JavaScript. Without it, see <a href="results.html">all the results</a> as tables.</p></noscript>
```

{{< include _tables/your-land-data.html >}}

## How to read the ratings

| Rating | What it means |
| --- | --- |
| [Suits]{.r-suits} | The weather, soil and water meet the rule for that crop |
| [Possible]{.r-possible} | It could work, but with lower yields or more risk of a poor year. Tap the crop to see what holds it back |
| [Unsuitable]{.r-unsuitable} | It fails the rule too often to rely on |
| [Too close to call]{.r-close} | The 8 climate futures we tested disagree |

**Same rating on two soils?** That does not mean soil makes no difference. The ratings test how much water the soil holds, how wet the ground stays and whether the texture suits the crop. They miss stones, slope, depth, drains and yield. [More on what is missing](limitations.qmd)

"7 of 8 futures" means 7 of the 8 climate futures we tested gave that rating.

## Where to go next

::: {.next-steps}
- [**See every county**<br>All crops and counties side by side](results.qmd)
- [**Check your water**<br>How dry summers get, and what irrigation could need](water.qmd)
- [**Know the limits**<br>What these ratings leave out](limitations.qmd)
- [**Check our working**<br>Every step, rule and source](methodology.qmd)
:::
