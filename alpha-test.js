(function () {
  var root = document.getElementById("alpha-test-root");
  if (!root) return;

  function formatNumber(value) {
    return Number(value).toLocaleString("en-US", {
      minimumFractionDigits: Number(value) % 1 ? 2 : 0,
      maximumFractionDigits: 2
    });
  }

  function render(data) {
    var platforms = data.platforms || [];
    root.replaceChildren();

    if (data.scopeNote) {
      var scope = document.createElement("p");
      scope.className = "alpha-scope";
      scope.textContent = data.scopeNote;
      root.appendChild(scope);
    }

    var table = document.createElement("table");
    table.className = "alpha-table";
    var caption = document.createElement("caption");
    caption.textContent = "Views on GameClipForge posts";
    table.appendChild(caption);

    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    var viewsHeader = data.viewsLabel || "Views on posts";
    ["Platform", viewsHeader, "Average views per video", "Clips posted"].forEach(function (label, index) {
      var th = document.createElement("th");
      th.scope = "col";
      th.textContent = label;
      if (index === 1 && data.periodLabel) {
        var period = document.createElement("span");
        period.className = "alpha-period";
        period.textContent = data.periodLabel;
        th.appendChild(period);
      }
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

      var views = document.createElement("td");
      views.setAttribute("data-label", data.periodLabel ? viewsHeader + " · " + data.periodLabel : viewsHeader);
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
