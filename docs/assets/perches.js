// The perches page's map, search, and region filter over perches.json.
(function () {
  const box = document.getElementById("perches-search");
  if (!box) return;
  const region = document.getElementById("perches-region");
  const style = document.getElementById("perches-style");
  const clear = document.getElementById("perches-clear");
  const status = document.getElementById("perches-status");
  const body = document.getElementById("perches-rows");
  const mapFigure = document.getElementById("perches-map");
  const shapes = document.getElementById("perches-map-shapes");
  const tip = document.getElementById("perches-map-tip");
  const legend = document.getElementById("perches-map-legend");
  const FILES = "https://github.com/arnegiacomo/fugleramme/blob/main/assets/artwork/";

  const cell = (...content) => {
    const td = document.createElement("td");
    td.append(...content);
    return td;
  };
  const link = (href, text) => Object.assign(document.createElement("a"), { href, textContent: text });

  const source = (row) => {
    const label = row.source || (row.origin ? "source" : "");
    if (!label) return [];
    return [row.origin ? link(row.origin, label) : label];
  };

  const render = (rows) => {
    body.replaceChildren(
      ...rows.map((row) => {
        const tr = document.createElement("tr");
        tr.append(
          cell(row.name),
          cell(row.region_label || row.region || ""),
          cell(...source(row)),
          cell(link(FILES + row.file, "plate")),
        );
        return tr;
      }),
    );
    return `${rows.length} ${rows.length === 1 ? "match" : "matches"}.`;
  };

  const binFor = (count, max) => Math.min(4, Math.floor((5 * count) / max));

  const buildLegend = (max) => {
    if (!max) return;
    const bins = Array.from({ length: 5 }, () => []);
    for (let c = 1; c <= max; c++) bins[binFor(c, max)].push(c);
    const items = bins
      .map((counts, i) => {
        if (!counts.length) return null;
        const lo = counts[0];
        const hi = counts[counts.length - 1];
        const text = lo === hi ? `${lo}` : `${lo}-${hi}`;
        const li = document.createElement("li");
        li.style.setProperty("--swatch", `var(--bin-${i})`);
        li.textContent = `${text} ${hi === 1 ? "perch" : "perches"}`;
        return li;
      })
      .filter(Boolean);
    const none = document.createElement("li");
    none.style.setProperty("--swatch", "var(--no-data)");
    none.textContent = "No perches";
    items.push(none);
    legend.replaceChildren(...items);
  };

  const markClass = (isos, name) => {
    shapes.querySelectorAll(`.${name}`).forEach((shape) => shape.classList.remove(name));
    isos.forEach((iso) => {
      shapes.querySelectorAll(`[data-iso="${iso}"]`).forEach((shape) => {
        shape.classList.add(name);
        shape.parentNode.append(shape);
      });
    });
  };

  Promise.all([
    fetch("../perches.json").then((response) => response.json()),
    fetch("../assets/world.svg")
      .then((response) => (response.ok ? response.text() : ""))
      .catch(() => ""),
  ])
    .then(([data, svg]) => {
      const all = data.perches || [];
      const countries = data.countries || {};
      const regionLabels = new Map((data.regions || []).map(({ id, label }) => [id, label]));
      const fuse = new Fuse(all, {
        keys: ["name", "region_label", "source"],
        threshold: 0.3,
        ignoreLocation: true,
        minMatchCharLength: 2,
      });

      const regionCounts = new Map();
      const styles = new Set();
      all.forEach((row) => {
        if (row.region) regionCounts.set(row.region, (regionCounts.get(row.region) || 0) + 1);
        if (row.style) styles.add(row.style);
      });

      (data.regions || []).forEach(({ id, label }) => {
        const count = regionCounts.get(id) || 0;
        if (!count) return;
        const opt = document.createElement("option");
        opt.value = id;
        opt.textContent = `${label} (${count})`;
        region.append(opt);
      });

      if (styles.size > 1) {
        [...styles].sort().forEach((name) => {
          const opt = document.createElement("option");
          opt.value = name;
          opt.textContent = name;
          style.append(opt);
        });
        style.hidden = false;
      }

      const regionIsos = new Map();
      Object.entries(countries).forEach(([iso, info]) => {
        const list = regionIsos.get(info.region) || [];
        list.push(iso);
        regionIsos.set(info.region, list);
      });

      const syncPicked = () => {
        if (!svg) return;
        markClass(region.value ? regionIsos.get(region.value) || [] : [], "picked");
      };

      if (svg) {
        shapes.innerHTML = svg;
        const countsFor = () => {
          const filtered = style.value ? all.filter((row) => row.style === style.value) : all;
          const counts = new Map();
          filtered.forEach((row) => {
            if (row.region) counts.set(row.region, (counts.get(row.region) || 0) + 1);
          });
          return counts;
        };

        let currentCounts = countsFor();
        const shade = () => {
          currentCounts = countsFor();
          const max = Math.max(0, ...currentCounts.values());
          shapes.querySelectorAll("[data-iso]").forEach((shape) => {
            const info = countries[shape.dataset.iso];
            const count = info ? currentCounts.get(info.region) || 0 : 0;
            if (!count || !max) {
              delete shape.dataset.bin;
              return;
            }
            shape.dataset.bin = binFor(count, max);
          });
          buildLegend(max);
        };

        shade();
        style.addEventListener("change", shade);
        mapFigure.hidden = false;

        let hovered = "";
        const leave = () => {
          hovered = "";
          markClass([], "hover");
          syncPicked();
          tip.hidden = true;
        };
        shapes.addEventListener("pointermove", (event) => {
          const iso = event.target.dataset?.iso;
          const info = iso && countries[iso];
          if (!info) return leave();
          if (iso !== hovered) {
            hovered = iso;
            markClass([iso], "hover");
            const count = currentCounts.get(info.region) || 0;
            const label = regionLabels.get(info.region) || info.region;
            tip.replaceChildren(
              Object.assign(document.createElement("strong"), { textContent: info.name }),
              Object.assign(document.createElement("span"), {
                textContent: `${label} · ${count} ${count === 1 ? "perch" : "perches"}`,
              }),
            );
            tip.hidden = false;
          }
          const rect = shapes.getBoundingClientRect();
          const x = event.clientX - rect.left;
          tip.style.left = x < rect.width / 2 ? `${x + 14}px` : "";
          tip.style.right = x < rect.width / 2 ? "" : `${rect.width - x + 14}px`;
          tip.style.top = `${event.clientY - rect.top + 14}px`;
        });
        shapes.addEventListener("pointerleave", leave);
        shapes.addEventListener("click", (event) => {
          const iso = event.target.dataset?.iso;
          const info = iso && countries[iso];
          if (!info || !(currentCounts.get(info.region) || 0)) return;
          region.value = region.value === info.region ? "" : info.region;
          region.dispatchEvent(new Event("change"));
        });
      }

      const update = () => {
        const query = box.value.trim();
        let rows = query ? fuse.search(query).map((hit) => hit.item) : all;
        if (region.value) rows = rows.filter((row) => row.region === region.value);
        if (style.value) rows = rows.filter((row) => row.style === style.value);
        syncPicked();
        const counted = render(rows);
        if (!query && !region.value && !style.value) {
          const n = regionCounts.size;
          status.textContent = `${all.length} ${all.length === 1 ? "perch" : "perches"} across ${n} ${n === 1 ? "region" : "regions"}.`;
        } else {
          status.textContent = counted;
        }
      };

      box.addEventListener("input", update);
      region.addEventListener("change", update);
      style.addEventListener("change", update);
      clear.addEventListener("click", () => {
        box.value = "";
        region.value = "";
        style.value = "";
        update();
      });
      update();
    })
    .catch(() => {
      status.textContent = "The perch list could not be loaded.";
    });
})();
