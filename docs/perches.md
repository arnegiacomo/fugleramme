# Perches

Bare branches drawn when no birds have been heard in the lookback window. Missing
a plant native to where you live? Open an [issue](https://github.com/arnegiacomo/fugleramme/issues/new/choose)
or [cut one yourself](adding-artwork.md).

The map shows how many perches are native to each region. Click one to list them.

<style>
#perches-filters { display: flex; flex-direction: column; gap: .5rem; margin: 1.2rem 0; padding: .8rem; border: 1px solid var(--md-default-fg-color--lightest); border-radius: .2rem; background: var(--md-code-bg-color); }
#perches-filters .row { display: flex; flex-wrap: wrap; gap: .5rem .8rem; align-items: center; }
#perches-filters input[type="search"], #perches-filters select { font: inherit; padding: .4rem .5rem; color: var(--md-default-fg-color); background: var(--md-default-bg-color); border: 1px solid var(--md-default-fg-color--lighter); border-radius: .2rem; }
#perches-filters input[type="search"] { width: 100%; }
#perches-filters select { flex: 1 1 12rem; min-width: 0; }
#perches-clear { margin-left: auto; font: inherit; font-size: .7rem; padding: .3rem .7rem; cursor: pointer; color: var(--md-typeset-a-color); background: var(--md-default-bg-color); border: 1px solid var(--md-default-fg-color--lighter); border-radius: .2rem; }
#perches-clear:hover { color: var(--md-accent-fg-color); border-color: var(--md-accent-fg-color); }
#perches-bar { display: flex; align-items: center; justify-content: space-between; gap: .5rem; margin: 1em 0; }
#perches-status { margin: 0; font-size: .75rem; color: var(--md-default-fg-color--light); }
#perches-map { --bin-0: #86b6ef; --bin-1: #5598e7; --bin-2: #2a78d6; --bin-3: #1c5cab; --bin-4: #0d366b; --no-data: #e4e3df; position: relative; display: block; width: 100%; margin: 1.2rem 0 0; }
[data-md-color-scheme="slate"] #perches-map { --bin-0: #1c5cab; --bin-1: #2a78d6; --bin-2: #5598e7; --bin-3: #86b6ef; --bin-4: #cde2fb; --no-data: #383835; }
#perches-map-shapes svg { display: block; width: 100%; height: auto; }
#perches-map-shapes [data-iso] { fill: var(--no-data); fill-rule: evenodd; stroke: var(--md-default-bg-color); stroke-width: .4px; vector-effect: non-scaling-stroke; }
#perches-map-shapes [data-bin] { cursor: pointer; }
#perches-map-shapes [data-bin="0"] { fill: var(--bin-0); }
#perches-map-shapes [data-bin="1"] { fill: var(--bin-1); }
#perches-map-shapes [data-bin="2"] { fill: var(--bin-2); }
#perches-map-shapes [data-bin="3"] { fill: var(--bin-3); }
#perches-map-shapes [data-bin="4"] { fill: var(--bin-4); }
#perches-map-shapes .dot { stroke-width: 1px; }
#perches-map-shapes .hover, #perches-map-shapes .picked { stroke: var(--md-default-fg-color); stroke-width: 1.5px; }
#perches-map-tip { position: absolute; z-index: 1; pointer-events: none; padding: .4rem .6rem; font-size: .7rem; line-height: 1.4; white-space: nowrap; color: var(--md-default-fg-color--light); background: var(--md-default-bg-color); border: 1px solid var(--md-default-fg-color--lightest); border-radius: .2rem; box-shadow: var(--md-shadow-z1); }
#perches-map-tip strong { display: block; color: var(--md-default-fg-color); }
#perches-map figcaption { max-width: none; margin: .5rem 0 0; font-size: .7rem; font-style: normal; color: var(--md-default-fg-color--light); }
#perches-map ol { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .2rem .8rem; margin: 0; padding: 0; list-style: none; }
#perches-map li { display: flex; align-items: center; gap: .3rem; margin: 0; }
#perches-map li::before { content: ""; width: .8rem; height: .8rem; border-radius: 2px; background: var(--swatch); }
</style>

<figure id="perches-map" hidden>
  <div id="perches-map-shapes"></div>
  <div id="perches-map-tip" hidden></div>
  <figcaption>
    <ol id="perches-map-legend" aria-label="Perches in region"></ol>
  </figcaption>
</figure>

<div id="perches-filters">
  <input id="perches-search" type="search" placeholder="Plant or source" autocomplete="off">
  <div class="row">
    <select id="perches-region" aria-label="Region"><option value="">Any region</option></select>
    <select id="perches-style" aria-label="Style" hidden><option value="">Any style</option></select>
    <button id="perches-clear" type="button">Clear filters</button>
  </div>
</div>

<div id="perches-bar">
  <p id="perches-status" aria-live="polite">Loading.</p>
</div>

<table>
  <thead><tr><th>Plant</th><th>Region</th><th>Source</th><th>Art</th></tr></thead>
  <tbody id="perches-rows"></tbody>
</table>

<script src="../assets/fuse.min.js"></script>
<script src="../assets/perches.js"></script>
