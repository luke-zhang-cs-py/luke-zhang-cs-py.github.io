// theme.js -- loaded from <head>, before the stylesheets, so the right theme is on before first paint. The markup's
// class="theme-dark" themes the page with no JavaScript at all; this puts on the theme the visitor picked before, or
// else the one their system is set to, and marks a picked one (data-picked) so a later system change leaves it alone.
(function () {
  var root = document.documentElement, saved = null;
  try { saved = localStorage.getItem('theme'); } catch (e) { /* storage blocked */ }
  // saved is null on a first visit, and test(null) reads it as the string "null", so check it's there first
  var picked = !!saved && /^[a-z]+$/.test(saved);
  root.classList.replace('theme-dark', 'theme-' + (picked ? saved : matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
  root.toggleAttribute('data-picked', picked);
  root.classList.add('js');
})();
