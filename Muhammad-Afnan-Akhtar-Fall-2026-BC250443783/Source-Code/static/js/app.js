/* UI behaviour: dropdown menus, auto-submit filters, dismissible messages, confirm / reason dialogs. */
(function () {
  'use strict';
  function closeAll(except) {
    document.querySelectorAll('.dropdown .menu').forEach(function (m) {
      if (m !== except) { m.hidden = true; var b = m.parentNode.querySelector('[data-dropdown]'); if (b) b.setAttribute('aria-expanded', 'false'); }
    });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-dropdown]');
    if (t) {
      var menu = t.parentNode.querySelector('.menu');
      var open = menu.hidden;
      closeAll(open ? menu : null);
      menu.hidden = !open; t.setAttribute('aria-expanded', String(open));
      var input = menu.querySelector('input'); if (open && input) setTimeout(function () { input.focus(); }, 30);
      return;
    }
    if (!e.target.closest('.dropdown .menu')) closeAll(null);
    var d = e.target.closest('[data-dismiss]');
    if (d) { var m = d.closest('.msg'); if (m) m.remove(); }
    var op = e.target.closest('[data-open-dialog]');
    if (op) {
      var dlg = document.getElementById(op.getAttribute('data-open-dialog'));
      if (dlg && dlg.showModal) {
        var f = dlg.querySelector('input[name=action]'); if (f && op.dataset.action) f.value = op.dataset.action;
        var h = dlg.querySelector('[data-dialog-title]'); if (h && op.dataset.title) h.textContent = op.dataset.title;
        var ta = dlg.querySelector('textarea'); if (ta) { ta.required = op.dataset.reason === '1'; ta.placeholder = op.dataset.reason === '1' ? 'Reason (required)' : 'Optional note'; }
        var sel = dlg.querySelector('[data-assignee-wrap]'); if (sel) sel.hidden = op.dataset.action !== 'ASSIGNED';
        var rb = dlg.querySelector('[data-submit-btn]'); if (rb) { rb.textContent = op.dataset.title || 'Confirm'; rb.className = 'btn ' + (op.dataset.style || ''); }
        dlg.showModal();
      }
    }
    var cl = e.target.closest('[data-close-dialog]');
    if (cl) { var dd = cl.closest('dialog'); if (dd) dd.close(); }
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAll(null); });
  document.querySelectorAll('[data-autosubmit]').forEach(function (el) { el.addEventListener('change', function () { el.form.submit(); }); });
  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) { if (!window.confirm(f.getAttribute('data-confirm'))) e.preventDefault(); });
  });
  document.querySelectorAll('[data-fill-login]').forEach(function (b) {
    b.addEventListener('click', function () {
      var u = document.getElementById('id_username'), p = document.getElementById('id_password');
      if (u && p) { u.value = b.getAttribute('data-fill-login'); p.value = b.getAttribute('data-password'); u.form.submit(); }
    });
  });
  document.querySelectorAll('.msg.success').forEach(function (m) { setTimeout(function () { m.style.transition = 'opacity .5s'; m.style.opacity = '0'; setTimeout(function () { m.remove(); }, 600); }, 6000); });
})();
