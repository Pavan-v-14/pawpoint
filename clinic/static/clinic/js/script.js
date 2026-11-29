/* PawPoint - Lab 2: adding interactivity with JavaScript
   One shared file, loaded on every page. Each feature checks that its
   elements exist first, so the same file works on all three pages. */
'use strict';

/* ---------- Shared data ---------- */
/* Service data. Django reads the Service table and sends it in a <script id="services-data"> tag
   (json_script). Each service is keyed by its database id. */
function loadServices() {
  const tag = document.getElementById('services-data');
  if (!tag) return {};
  try {
    const byKey = {};
    JSON.parse(tag.textContent).forEach((s) => { byKey[s.key] = s; });
    return byKey;
  } catch (err) {
    return {};
  }
}
const SERVICES = loadServices();

const rupees = (n) => '\u20B9' + n.toLocaleString('en-IN');
const $ = (id) => document.getElementById(id);

/* ---------- Validation helpers ---------- */
function showError(input, message) {
  const field = input.closest('.field') || input.parentElement;
  let box = field.querySelector('.error-msg');
  if (!box) {
    box = document.createElement('p');      // add an HTML element dynamically
    box.className = 'error-msg';
    box.setAttribute('role', 'alert');
    field.appendChild(box);
  }
  box.textContent = message;
  input.classList.add('invalid');
  input.setAttribute('aria-invalid', 'true');
  return false;
}

function clearError(input) {
  const field = input.closest('.field') || input.parentElement;
  const box = field.querySelector('.error-msg');
  if (box) box.remove();                    // remove an HTML element dynamically
  input.classList.remove('invalid');
  input.removeAttribute('aria-invalid');
  return true;
}

/* ---------- Clinic hours: open/closed badge + highlight today ---------- */
function initClinicStatus() {
  document.querySelectorAll('table').forEach((table) => {
    const caption = table.querySelector('caption');
    if (!caption || caption.textContent.trim() !== 'Opening hours') return;

    const now = new Date();
    const day = now.getDay();                       // 0 = Sunday
    const hour = now.getHours() + now.getMinutes() / 60;
    const closeAt = day === 6 ? 17 : 19;
    const open = day !== 0 && hour >= 9 && hour < closeAt;

    const rows = table.querySelectorAll('tbody tr');
    const todayRow = day === 0 ? rows[2] : day === 6 ? rows[1] : rows[0];
    if (todayRow) todayRow.classList.add('today');

    const badge = document.createElement('p');
    badge.className = 'open-status ' + (open ? 'is-open' : 'is-closed');
    badge.textContent = open
      ? 'Open now, closing at ' + (closeAt === 19 ? '7:00 pm' : '5:00 pm')
      : day === 0
        ? 'Closed today. Emergencies only.'
        : 'Closed right now. Next slot opens at 9:00 am.';
    table.parentElement.insertBefore(badge, table);
  });
}

/* ---------- Home page: newsletter form ---------- */
function initNewsletter() {
  const form = document.querySelector('form input[name="news_email"]');
  if (!form) return;
  const input = form;
  const f = input.closest('form');
  f.noValidate = true;

  f.addEventListener('submit', (e) => {
    e.preventDefault();
    const value = input.value.trim();
    if (value === '') return showError(input, 'Enter your email address.');
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value)) {
      return showError(input, 'Enter a valid email, like you@example.com.');
    }
    clearError(input);
    const thanks = document.createElement('p');
    thanks.className = 'success-msg';
    thanks.setAttribute('role', 'status');
    thanks.textContent = 'Thank you! Tips will be sent to ' + value + '.';
    f.replaceWith(thanks);                          // swap the form for a message
  });
  input.addEventListener('input', () => clearError(input));
}

/* ---------- Services page: fee search, filter and sort ---------- */
function initFeeFilter() {
  const table = document.querySelector('#fees table');
  if (!table) return;
  const tbody = table.querySelector('tbody');
  const rows = Array.from(tbody.querySelectorAll('tr'));

  // tag each row with its category, based on the service name
  rows.forEach((row) => {
    const name = row.querySelector('th').textContent.toLowerCase();
    row.dataset.group = row.dataset.group || (/bath|groom/.test(name) ? 'grooming' : 'health');
    row.dataset.fee = row.querySelector('.num').textContent.replace(/,/g, '');
  });

  // build the controls with JavaScript so the HTML stays simple
  const bar = document.createElement('div');
  bar.className = 'filter-bar';
  bar.innerHTML =
    '<div class="field"><label for="fee-search">Search services</label>' +
    '<input type="search" id="fee-search" placeholder="e.g. vaccination"></div>' +
    '<div class="field"><label for="fee-group">Show</label>' +
    '<select id="fee-group"><option value="all">All services</option>' +
    '<option value="health">Health care</option><option value="grooming">Grooming</option></select></div>' +
    '<div class="field"><label for="fee-sort">Sort by</label>' +
    '<select id="fee-sort"><option value="default">Default order</option>' +
    '<option value="low">Fee: low to high</option><option value="high">Fee: high to low</option></select></div>' +
    '<p class="filter-count" id="fee-count" aria-live="polite"></p>';
  table.parentElement.insertBefore(bar, table);

  const search = $('fee-search'), group = $('fee-group'), sort = $('fee-sort'), count = $('fee-count');
  const emptyRow = document.createElement('tr');
  emptyRow.className = 'empty-row';
  emptyRow.innerHTML = '<td colspan="4">No service matches your search. Try a different word.</td>';

  function update() {
    const q = search.value.trim().toLowerCase();
    let visible = 0;

    // sort a copy of the rows, then put them back in the table
    const ordered = rows.slice();
    if (sort.value === 'low')  ordered.sort((a, b) => a.dataset.fee - b.dataset.fee);
    if (sort.value === 'high') ordered.sort((a, b) => b.dataset.fee - a.dataset.fee);
    ordered.forEach((row) => tbody.appendChild(row));

    rows.forEach((row) => {
      const matchText = row.textContent.toLowerCase().includes(q);
      const matchGroup = group.value === 'all' || row.dataset.group === group.value;
      row.hidden = !(matchText && matchGroup);       // show/hide rows
      if (!row.hidden) visible++;
    });

    if (visible === 0) tbody.appendChild(emptyRow); else emptyRow.remove();
    count.textContent = 'Showing ' + visible + ' of ' + rows.length + ' services';
  }

  [search, group, sort].forEach((el) => el.addEventListener('input', update));
  update();
}

/* ---------- Services page: visit cost calculator ---------- */
function initCalculator() {
  const box = $('calc-list');
  if (!box) return;
  const totalEl = $('calc-total'), timeEl = $('calc-time'), countEl = $('calc-count');

  Object.keys(SERVICES).forEach((key) => {           // create checkboxes dynamically
    const s = SERVICES[key];
    const label = document.createElement('label');
    label.innerHTML = '<input type="checkbox" value="' + key + '"> ' + s.name +
                      ' <span class="calc-fee">' + rupees(s.fee) + '</span>';
    box.appendChild(label);
  });

  function recalc() {
    let total = 0, minutes = 0, n = 0;
    box.querySelectorAll('input:checked').forEach((cb) => {
      total += SERVICES[cb.value].fee;
      minutes += SERVICES[cb.value].minutes;
      n++;
    });
    totalEl.textContent = rupees(total);
    timeEl.textContent = minutes;
    countEl.textContent = n;
  }
  box.addEventListener('change', recalc);
  $('calc-clear').addEventListener('click', () => {
    box.querySelectorAll('input').forEach((cb) => (cb.checked = false));
    recalc();
  });
  recalc();
}

/* ---------- Services page: show/hide the vaccine guide ---------- */
function initGuideToggle() {
  const section = $('schedule');
  if (!section) return;
  const table = section.querySelector('table');
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.setAttribute('aria-expanded', 'true');
  btn.textContent = 'Hide vaccine guide';
  section.insertBefore(btn, table);

  btn.addEventListener('click', () => {
    const hidden = table.hidden = !table.hidden;
    btn.textContent = hidden ? 'Show vaccine guide' : 'Hide vaccine guide';
    btn.setAttribute('aria-expanded', String(!hidden));
  });
}

/* ---------- Appointment page ---------- */
function initBooking() {
  const form = document.querySelector('#booking form');
  if (!form) return;
  form.noValidate = true;            // use our own messages instead of the browser's

  const f = {
    pet: $('pet'), service: $('service'), vet: $('vet'), date: $('visit-date'),
    time: $('visit-time'), phone: $('contact-phone'), reason: $('reason'),
    terms: form.querySelector('[name="terms"]')
  };
  if (!f.pet || !f.service || !f.date || !f.time) return;     // not the appointment form
  const estimate = $('fee-estimate'), counter = $('reason-count');

  /* --- date picker: no past dates --- */
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  f.date.min = iso(new Date());

  /* --- time slots change with the chosen date.
         The option text is "9:00 am", the option value is "09:00:00" (what the database stores). --- */
  const ALL_SLOTS = [9, 10, 11, 12, 14, 15, 16, 17, 18];
  const label = (h) => (h > 12 ? h - 12 : h) + ':00 ' + (h >= 12 ? 'pm' : 'am');
  const value = (h) => pad(h) + ':00:00';

  let taken = new Set();            // times already booked for this pet / vet on the chosen date

  function buildSlots() {
    const previous = f.time.value;
    f.time.innerHTML = '';
    const first = document.createElement('option');
    first.value = '';
    if (!f.date.value) {
      first.textContent = 'Pick a date first';
      f.time.appendChild(first);
      return;
    }
    const d = new Date(f.date.value + 'T00:00:00');
    if (d.getDay() === 0) {
      first.textContent = 'Closed on Sundays';
      f.time.appendChild(first);
      return;
    }
    const isToday = f.date.value === iso(new Date());
    const nowHour = new Date().getHours();
    const slots = ALL_SLOTS.filter((h) =>
      (d.getDay() === 6 ? h <= 16 : true) && (!isToday || h > nowHour) && !taken.has(value(h)));

    first.textContent = slots.length ? 'Choose a time (' + slots.length + ' available)' : 'No slots left on this day';
    f.time.appendChild(first);
    slots.forEach((h) => {
      const o = document.createElement('option');
      o.value = value(h);
      o.textContent = label(h);
      f.time.appendChild(o);
    });
    if (slots.map(value).includes(previous)) f.time.value = previous;
  }

  /* --- AJAX: ask Django which times are already booked, then hide them from the list --- */
  const takenCfg = $('taken-config');
  async function refreshTaken() {
    if (!takenCfg || !f.date.value) { taken = new Set(); buildSlots(); return; }
    const params = new URLSearchParams({ date: f.date.value, pet: f.pet.value, vet: f.vet.value });
    if (takenCfg.dataset.exclude) params.set('exclude', takenCfg.dataset.exclude);
    try {
      const response = await fetch(takenCfg.dataset.url + '?' + params, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
      if (!response.ok) throw new Error('Request failed');
      taken = new Set((await response.json()).taken);
    } catch (err) {
      taken = new Set();                                     // if the request fails, show every slot; the server still checks
    }
    buildSlots();
  }

  /* --- live fee estimate (the fee comes from the Service table) --- */
  function updateEstimate() {
    const s = SERVICES[f.service.value];
    if (!s) { estimate.hidden = true; return; }
    estimate.hidden = false;
    estimate.innerHTML = '<strong>Estimated fee: ' + rupees(s.fee) + '</strong> for about ' +
      s.minutes + ' minutes. Medicines are charged separately.';
  }

  /* --- AJAX (Fetch API): when a service is chosen, ask Django which vets perform it --- */
  const vetNote = $('vet-note');
  async function loadVets() {
    const url = f.vet.closest('.field').dataset.vetsUrl;
    if (!url || !f.service.value) return;
    const keep = f.vet.value;                                // remember the vet that was selected
    if (vetNote) vetNote.textContent = 'Loading vets...';
    try {
      const response = await fetch(url + '?service=' + encodeURIComponent(f.service.value),
                                   { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
      if (!response.ok) throw new Error('Request failed');
      const data = await response.json();                    // {restricted: true/false, vets: [...]}
      f.vet.innerHTML = '';
      const none = document.createElement('option');
      none.value = '';
      none.textContent = 'No preference';
      f.vet.appendChild(none);
      data.vets.forEach((v) => {
        const o = document.createElement('option');
        o.value = v.id;
        o.textContent = v.name + ' (' + v.speciality + ')';
        f.vet.appendChild(o);
      });
      if (data.vets.some((v) => String(v.id) === keep)) f.vet.value = keep;
      if (vetNote) vetNote.textContent = data.restricted ? 'Showing only the vets who perform this service.' : '';
    } catch (err) {
      if (vetNote) vetNote.textContent = '';                 // keep the normal list if the request fails
    }
  }

  /* --- character counter --- */
  const MAX = 300;
  f.reason.maxLength = MAX;
  function updateCounter() {
    const left = MAX - f.reason.value.length;
    counter.textContent = f.reason.value.length + ' / ' + MAX + ' characters';
    counter.classList.toggle('warn', left <= 30);
  }

  /* --- validators: each returns true when valid --- */
  const check = {
    pet() {
      if (!f.pet.value) return showError(f.pet, 'Choose a pet. If it is not listed, add it first.');
      return clearError(f.pet);
    },
    service() {
      if (!f.service.value) return showError(f.service, 'Choose a service.');
      return clearError(f.service);
    },
    date() {
      if (!f.date.value) return showError(f.date, 'Pick a date.');
      const d = new Date(f.date.value + 'T00:00:00');
      const today = new Date(); today.setHours(0, 0, 0, 0);
      if (d < today && f.date.value !== f.date.defaultValue) return showError(f.date, 'Choose today or a future date.');
      if (d.getDay() === 0) return showError(f.date, 'We are closed on Sundays except for emergencies. Choose another day.');
      return clearError(f.date);
    },
    time() {
      if (!f.time.value) return showError(f.time, 'Choose a time.');
      return clearError(f.time);
    },
    phone() {
      const v = f.phone.value.trim();
      if (!v) return showError(f.phone, 'Enter a contact phone number.');
      if (!/^[0-9]{10}$/.test(v)) return showError(f.phone, 'Phone number must be exactly 10 digits.');
      return clearError(f.phone);
    },
    terms() {
      if (!f.terms.checked) return showError(f.terms, 'Accept the cancellation policy to continue.');
      return clearError(f.terms);
    }
  };

  // validate each field as the user leaves it, and clear errors while typing
  Object.keys(check).forEach((k) => {
    f[k].addEventListener('blur', check[k]);
    f[k].addEventListener(f[k].tagName === 'SELECT' || f[k].type === 'checkbox' || f[k].type === 'date' ? 'change' : 'input',
      () => { if (f[k].classList.contains('invalid')) check[k](); });
  });

  f.date.addEventListener('change', () => { buildSlots(); check.date(); refreshTaken(); });
  f.pet.addEventListener('change', refreshTaken);
  f.vet.addEventListener('change', refreshTaken);
  f.service.addEventListener('change', updateEstimate);
  f.service.addEventListener('change', () => loadVets().then(refreshTaken));
  f.reason.addEventListener('input', updateCounter);

  /* --- submit --- */
  const status = document.createElement('p');
  status.className = 'form-status';
  status.setAttribute('role', 'alert');
  form.insertBefore(status, form.lastElementChild);

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const failed = Object.keys(check).filter((k) => !check[k]());
    if (failed.length) {
      status.textContent = 'Please fix ' + failed.length + ' field' + (failed.length > 1 ? 's' : '') + ' marked below.';
      f[failed[0]].focus();
      return;
    }
    status.textContent = '';

    const petName = f.pet.options[f.pet.selectedIndex].text;
    const s = SERVICES[f.service.value];
    const serviceName = s ? s.name : f.service.options[f.service.selectedIndex].text;
    const when = f.date.value + ' at ' + f.time.options[f.time.selectedIndex].text;
    if (!confirm('Confirm booking for ' + petName + ' (' + serviceName + ') on ' + when + '?')) return;

    form.submit();                       // send the validated form to Django, which saves it
  });

  function resetUi() {
    form.querySelectorAll('.error-msg').forEach((m) => m.remove());
    form.querySelectorAll('.invalid').forEach((i) => { i.classList.remove('invalid'); i.removeAttribute('aria-invalid'); });
    status.textContent = '';
    taken = new Set(); buildSlots(); updateEstimate(); updateCounter();
  }
  form.addEventListener('reset', () => setTimeout(resetUi, 0));   // wait for the browser to clear values

  buildSlots(); updateEstimate(); updateCounter(); loadVets().then(refreshTaken);
}

/* ---------- Start everything once the page is ready ---------- */
document.addEventListener('DOMContentLoaded', () => {
  initClinicStatus();
  initNewsletter();
  initFeeFilter();
  initCalculator();
  initGuideToggle();
  initBooking();
});
