(function () {
  var root = document.getElementById("alpha-test-root");
  if (!root) return;

  function formatNumber(value) {
    return Number(value).toLocaleString("en-US", {
      maximumFractionDigits: 2
    });
  }

  function addMeta(list, label, value) {
    var item = document.createElement("div");
    item.className = "alpha-meta-item";
    var dt = document.createElement("dt");
    dt.textContent = label;
    var dd = document.createElement("dd");
    dd.textContent = value;
    item.appendChild(dt);
    item.appendChild(dd);
    list.appendChild(item);
  }

  function render(data) {
    var platforms = data.platforms || [];
    root.replaceChildren();

    var meta = document.createElement("dl");
    meta.className = "alpha-meta";
    var sample = data.sampleSize || {};
    if (sample.testers != null) addMeta(meta, "Testers", formatNumber(sample.testers));
    if (data.suggestedClipsKeptShare != null) {
      addMeta(meta, "Suggested clips kept", formatNumber(data.suggestedClipsKeptShare) + "%");
    }
    if (meta.childNodes.length) root.appendChild(meta);

    var table = document.createElement("table");
    table.className = "alpha-table";
    var caption = document.createElement("caption");
    caption.textContent = "Views per platform";
    table.appendChild(caption);
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    ["Platform", "Views", "Average views per video", "Clips posted"].forEach(function (label) {
      var th = document.createElement("th");
      th.scope = "col";
      th.textContent = label;
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);

    var tbody = document.createElement("tbody");
    platforms.forEach(function (platform) {
      var row = document.createElement("tr");
      var name = document.createElement("th");
      name.scope = "row";
      name.textContent = platform.name;
      if (platform.views && platform.views.periodLabel) {
        var period = document.createElement("span");
        period.className = "alpha-period";
        period.textContent = platform.views.periodLabel;
        name.appendChild(period);
      }
      row.appendChild(name);

      var views = document.createElement("td");
      views.setAttribute("data-label", "Views");
      views.textContent = platform.views && platform.views.value != null
        ? formatNumber(platform.views.value)
        : "—";
      row.appendChild(views);

      var average = document.createElement("td");
      average.setAttribute("data-label", "Average views per video");
      average.textContent = platform.averageViewsPerVideo != null
        ? formatNumber(platform.averageViewsPerVideo)
        : "—";
      row.appendChild(average);

      var clips = document.createElement("td");
      clips.setAttribute("data-label", "Clips posted");
      clips.textContent = platform.clipsPosted != null
        ? formatNumber(platform.clipsPosted)
        : "—";
      row.appendChild(clips);

      tbody.appendChild(row);
    });
    table.appendChild(tbody);
    root.appendChild(table);
  }

  fetch("data/alpha-test-view-gains.json", { cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw new Error("Could not load alpha-test data");
      return response.json();
    })
    .then(render)
    .catch(function () {
      if (!root.querySelector(".alpha-table")) {
        var error = document.createElement("p");
        error.className = "sub";
        error.textContent = "Alpha-test results are unavailable right now.";
        root.appendChild(error);
      }
    });
})();
