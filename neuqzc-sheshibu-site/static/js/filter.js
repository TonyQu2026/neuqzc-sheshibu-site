/* 纯前端筛选：仅在静态导出（body[data-static="1"]）时启用。
   Flask 运行时由服务端处理筛选，本脚本直接返回，不影响原有行为。 */
(function () {
  var body = document.body;
  if (!body || body.dataset.static !== '1') return;

  function norm(s) { return String(s || '').toLowerCase().trim(); }

  /* ---------------- 活动风采 ---------------- */
  var grid = document.querySelector('.act-grid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.act-card'));
    var chips = Array.prototype.slice.call(document.querySelectorAll('.filters .chip'));
    var countEl = document.getElementById('act-count');
    var emptyEl = document.getElementById('act-empty');
    var form = document.querySelector('.filters');

    var st = { cat: '', year: '', q: '' };

    var apply = function () {
      var n = 0;
      cards.forEach(function (c) {
        var ok = (!st.cat || c.dataset.cat === st.cat) &&
                 (!st.year || c.dataset.year === st.year) &&
                 (!st.q || norm(c.dataset.text).indexOf(st.q) !== -1);
        c.style.display = ok ? '' : 'none';
        if (ok) n++;
      });
      if (countEl) countEl.textContent = n;
      if (emptyEl) emptyEl.style.display = n === 0 ? '' : 'none';
    };

    chips.forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        if (a.hasAttribute('data-cat')) st.cat = a.getAttribute('data-cat');
        if (a.hasAttribute('data-year')) st.year = a.getAttribute('data-year');
        chips.forEach(function (c) { c.classList.toggle('on', c === a); });
        apply();
      });
    });

    if (form) {
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        var input = form.querySelector('input[name="q"]');
        st.q = norm(input ? input.value : '');
        apply();
      });
    }

    /* 支持带参数直达（?cat=三下乡），便于分享筛选结果 */
    var sp = new URLSearchParams(location.search);
    if (sp.get('cat')) st.cat = sp.get('cat');
    if (sp.get('year')) st.year = sp.get('year');
    if (sp.get('q')) {
      st.q = norm(sp.get('q'));
      var qbox = form && form.querySelector('input[name="q"]');
      if (qbox) qbox.value = sp.get('q');
    }
    if (st.cat || st.year || st.q) {
      chips.forEach(function (c) {
        var hit = (c.getAttribute('data-cat') || '') === st.cat &&
                  (c.getAttribute('data-year') || '') === st.year;
        c.classList.toggle('on', hit);
      });
    }
    apply();
  }

  /* ---------------- 材料归档 ---------------- */
  var table = document.querySelector('.table-wrap');
  if (table) {
    var rows = Array.prototype.slice.call(table.querySelectorAll('.frow[data-type]'));
    var achips = Array.prototype.slice.call(document.querySelectorAll('.filters .chip'));
    var aempty = document.getElementById('arch-empty');
    var ast = { type: '', year: '' };

    var applyArch = function () {
      var n = 0;
      rows.forEach(function (r) {
        var ok = (!ast.type || r.dataset.type === ast.type) &&
                 (!ast.year || r.dataset.year === ast.year);
        r.style.display = ok ? '' : 'none';
        if (ok) n++;
      });
      if (aempty) aempty.style.display = n === 0 ? '' : 'none';
    };

    achips.forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        if (a.hasAttribute('data-type')) ast.type = a.getAttribute('data-type');
        if (a.hasAttribute('data-year')) ast.year = a.getAttribute('data-year');
        achips.forEach(function (c) { c.classList.toggle('on', c === a); });
        applyArch();
      });
    });
    applyArch();
  }

  /* ---------------- 新闻动态 ---------------- */
  var list = document.querySelector('.news-list');
  if (list) {
    var news = Array.prototype.slice.call(list.querySelectorAll('.news-row'));
    var nempty = document.getElementById('news-empty');
    var nform = document.querySelector('.filters');

    if (nform) {
      nform.addEventListener('submit', function (e) {
        e.preventDefault();
        var input = nform.querySelector('input[name="q"]');
        var q = norm(input ? input.value : '');
        var n = 0;
        news.forEach(function (r) {
          var ok = !q || norm(r.dataset.text).indexOf(q) !== -1;
          r.style.display = ok ? '' : 'none';
          if (ok) n++;
        });
        if (nempty) nempty.style.display = n === 0 ? '' : 'none';
      });
    }
  }
})();
