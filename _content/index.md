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
      <option value="medium">Heavier (clay loam)</option>
    </select>
  </div>
  <div class="yl-field">
    <label for="yl-crop">Select current crop <span class="yl-optional">(optional)</span></label>
    <select id="yl-crop" name="crop">
      <option value="">Show all crops</option>
      <option value="other">Another crop</option>
    </select>
  </div>
</form>
<p class="yl-help">We cover 12 counties so far, with one point in each. If yours is not listed, the nearest one is only a rough guide. Your choices stay on your device.</p>
<div id="your-land-answer" aria-live="polite"></div>
<noscript><p>The chooser needs JavaScript. Without it, see <a href="results.html">all the results</a> as tables.</p></noscript>
```

{{< include _tables/your-land-data.html >}}

## How to read the ratings

| Rating | What it means |
| --- | --- |
| [Suits]{.r-suits} | The weather meets the rule for that crop. For wheat and potatoes, the soil does too |
| [Possible]{.r-possible} | It could work with irrigation, a very early variety, or more risk of a poor year |
| [Unsuitable]{.r-unsuitable} | It fails the rule too often to rely on |
| [Too close to call]{.r-close} | The 8 climate futures we tested disagree |

"7 of 8 futures" means 7 of the 8 climate futures we tested gave that rating.

## Where to go next

::: {.next-steps}
- [**See every county**<br>All crops and counties side by side](results.qmd)
- [**Check your water**<br>How dry summers get, and what irrigation could need](water.qmd)
- [**Know the limits**<br>What these ratings leave out](limitations.qmd)
- [**Check our working**<br>Every step, rule and source](methodology.qmd)
:::
