/**
 * Site feature flags for gameclipforge.com.
 *
 * Flip a value to true, commit, and deploy to enable the feature on the public site.
 * Leave a value false to keep the feature in the page source but hidden from visitors.
 *
 * SHOW_ALPHA_TEST
 *   Default: false
 *   Controls the homepage "Alpha-test results" section (#alpha-test) and the
 *   matching header navigation link ("Alpha test").
 *   The section HTML, CSS, data/ files, and alpha-test.js stay in the repo so
 *   turning the section back on is a one-line change: set SHOW_ALPHA_TEST to true.
 *
 *   Preview without changing the default:
 *     https://gameclipforge.com/?alpha_test=1
 *   Accepted preview values: 1, true, yes (case-insensitive). Any other value,
 *   or omitting the parameter, leaves the default flag in effect.
 */
(function () {
  var FLAGS = {
    SHOW_ALPHA_TEST: false
  };

  window.GCF_FLAGS = FLAGS;

  function previewRequested() {
    try {
      var value = new URLSearchParams(window.location.search).get("alpha_test");
      if (value == null) return false;
      value = String(value).trim().toLowerCase();
      return value === "1" || value === "true" || value === "yes";
    } catch (error) {
      return false;
    }
  }

  function alphaTestEnabled() {
    return FLAGS.SHOW_ALPHA_TEST === true || previewRequested();
  }

  function applyAlphaTestVisibility() {
    if (!alphaTestEnabled()) return;
    var nodes = document.querySelectorAll("[data-flag='SHOW_ALPHA_TEST']");
    for (var i = 0; i < nodes.length; i++) {
      nodes[i].hidden = false;
    }
  }

  // flags.js is loaded at the end of the body, after the nav link and section exist.
  applyAlphaTestVisibility();
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyAlphaTestVisibility);
  }
})();
