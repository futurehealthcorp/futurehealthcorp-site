// Replaces the Hostinger Builder runtime for the static copy:
// scroll-in animations, image fade-in, mobile menu.
(function () {
  // 1. Scroll-in animations: the builder CSS keeps .transition elements at
  //    opacity 0 until data-animation-state="active" is set.
  var targets = document.querySelectorAll('.transition, [data-animation-role]');
  function activate(el) {
    el.setAttribute('data-animation-state', 'active');
    el.querySelectorAll('[data-animation-role]').forEach(function (c) {
      c.setAttribute('data-animation-state', 'active');
    });
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { activate(e.target); io.unobserve(e.target); }
      });
    }, { threshold: 0.05 });
    targets.forEach(function (el) { io.observe(el); });
  } else {
    targets.forEach(activate);
  }
  // safety net: never leave content hidden
  setTimeout(function () { targets.forEach(activate); }, 4000);

  // 2. Images animated with role=image only show once they carry .loaded
  document.querySelectorAll('img').forEach(function (img) {
    function done() {
      img.classList.add('loaded');
      var w = img.closest('[data-animation-role=image]');
      if (w) w.classList.add('loaded');
    }
    if (img.complete) done(); else { img.addEventListener('load', done); img.addEventListener('error', done); }
  });

  // 3. Mobile menu
  document.querySelectorAll('.burger').forEach(function (btn) {
    var header = btn.closest('header') || document;
    var dd = header.querySelector('.block-header-layout-mobile__dropdown');
    btn.addEventListener('click', function () {
      var open = !btn.classList.contains('burger--open');
      btn.classList.toggle('burger--open', open);
      if (dd) dd.classList.toggle('block-header-layout-mobile__dropdown--open', open);
    });
    if (dd) dd.addEventListener('click', function (e) {
      if (e.target.closest('a')) {
        btn.classList.remove('burger--open');
        dd.classList.remove('block-header-layout-mobile__dropdown--open');
      }
    });
  });

  // 4. Forms -> Web3Forms (only when the site sets window.SITE_FORM_KEY).
  //    Builder markup has no name attributes, so fields are named by label.
  var KEY = window.SITE_FORM_KEY;
  document.querySelectorAll('form.form__control').forEach(function (form) {
    var fields = [];
    form.querySelectorAll('.input').forEach(function (wrap) {
      var input = wrap.querySelector('input, textarea');
      var label = wrap.querySelector('label');
      if (!input) return;
      var text = (label ? label.textContent : input.placeholder || 'field').trim();
      var required = /\*$/.test(text);
      var name = text.replace(/\*$/, '').trim();
      var isEmail = /e-?mail/i.test(name);
      input.name = name;
      if (isEmail) { input.type = 'email'; required = true; }
      if (required) input.required = true;
      fields.push(input);
    });
    var status = document.createElement('p');
    status.className = 'site-form-status';
    status.setAttribute('role', 'status');
    // hidden while empty so the builder layout keeps its exact height
    status.style.cssText = 'margin:8px 0 0;font-size:14px;';
    status.hidden = true;
    function setStatus(t) { status.textContent = t; status.hidden = !t; }
    // match the form's own label colour (footer forms sit on a dark background)
    var lbl = form.querySelector('label');
    if (lbl) status.style.color = getComputedStyle(lbl).color;
    form.appendChild(status);

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      if (!KEY) { setStatus('This form is not available right now.'); return; }
      var btn = form.querySelector('button[type=submit]');
      var data = {
        access_key: KEY,
        subject: location.hostname + ': ' + (form.getAttribute('name') || 'form') + ' (' + location.pathname + ')',
        from_name: location.hostname + ' website',
        botcheck: ''
      };
      fields.forEach(function (f) { data[f.name] = f.value; });
      var email = fields.filter(function (f) { return f.type === 'email'; })[0];
      if (email) data.replyto = email.value;
      if (btn) btn.disabled = true;
      setStatus('Sending...');
      fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(data)
      }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.success, j: j }; }); })
        .then(function (res) {
          if (res.ok) {
            setStatus('Thank you! Your message has been sent.');
            fields.forEach(function (f) { f.value = ''; });
          } else {
            setStatus('Sorry, something went wrong. Please try again later.');
          }
        })
        .catch(function () { setStatus('Sorry, something went wrong. Please try again later.'); })
        .then(function () { if (btn) btn.disabled = false; });
    });
  });
})();
