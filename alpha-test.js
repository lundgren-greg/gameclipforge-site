(function () {
  var root = document.getElementById("alpha-test-root");
  if (!root) return;

  function formatNumber(value) {
    return Number(value).toLocaleString("en-US");
  }

  function sumPlatform(platforms, key) {
    var total = 0;
    var found = false;
    platforms.forEach(function (platform) {
      var metric = platform[key];
      if (metric && metric.value != null) {
        total += Number(metric.value);
        found = true;
      }
    });
    return found ? total : null;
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

    var overallGain = data.overall && data.overall.viewGains != null
      ? data.overall.viewGains
      : sumPlatform(platforms, "viewGains");
    var overallViews = data.overall && data.overall.views != null
      ? data.overall.views
      : sumPlatform(platforms, "views");

    if (overallGain != null) {
      var lead = document.createElement("p");
      lead.className = "alpha-lead";
      var leadValue = document.createElement("strong");
      leadValue.textContent = formatNumber(overallGain);
      var leadLabel = document.createElement("span");
      leadLabel.textContent = "Overall view gain";
      lead.appendChild(leadValue);
      lead.appendChild(leadLabel);
      root.appendChild(lead);
    }

    var meta = document.createElement("dl");
    meta.className = "alpha-meta";
    var sample = data.sampleSize || {};
    if (sample.testers != null) addMeta(meta, "Testers", formatNumber(sample.testers));
    if (sample.clips != null) addMeta(meta, "Clips", formatNumber(sample.clips));
    if (overallViews != null) addMeta(meta, "Views", formatNumber(overallViews));
    if (data.clipsPosted != null) addMeta(meta, "Clips posted", formatNumber(data.clipsPosted));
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
    ["Platform", "View gain", "Views"].forEach(function (label) {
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
      row.appendChild(name);
      var gain = document.createElement("td");
      gain.textContent = platform.viewGains && platform.viewGains.value != null
        ? formatNumber(platform.viewGains.value)
        : "—";
      row.appendChild(gain);
      var views = document.createElement("td");
      views.textContent = platform.views && platform.views.value != null
        ? formatNumber(platform.views.value)
        : "—";
      row.appendChild(views);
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
      if (!root.querySelector(".alpha-lead")) {
        var error = document.createElement("p");
        error.className = "sub";
        error.textContent = "Alpha-test results are unavailable right now.";
        root.appendChild(error);
      }
    });
})();
