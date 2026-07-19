let currentUser = null;

// ---------- DOM refs ----------
const authSection = document.getElementById('auth-section');
const appSection = document.getElementById('app-section');
const authStatus = document.getElementById('auth-status');

const tabBtns = document.querySelectorAll('.tab-btn');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const loginError = document.getElementById('login-error');
const registerError = document.getElementById('register-error');

const eventForm = document.getElementById('event-form');
const eventError = document.getElementById('event-error');
const eventsList = document.getElementById('events-list');

// ---------- API helpers ----------
async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

// ---------- Auth flow ----------
tabBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    tabBtns.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const tab = btn.dataset.tab;
    loginForm.classList.toggle('hidden', tab !== 'login');
    registerForm.classList.toggle('hidden', tab !== 'register');
  });
});

loginForm.addEventListener('submit', async e => {
  e.preventDefault();
  loginError.textContent = '';
  const username = document.getElementById('login-username').value.trim();
  const password = document.getElementById('login-password').value;

  try {
    const user = await api('/api/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    onLoggedIn(user);
  } catch (err) {
    loginError.textContent = err.message;
  }
});

registerForm.addEventListener('submit', async e => {
  e.preventDefault();
  registerError.textContent = '';
  const username = document.getElementById('register-username').value.trim();
  const password = document.getElementById('register-password').value;

  try {
    const user = await api('/api/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    onLoggedIn(user);
  } catch (err) {
    registerError.textContent = err.message;
  }
});

function onLoggedIn(user) {
  currentUser = user;
  authSection.classList.add('hidden');
  appSection.classList.remove('hidden');
  authStatus.innerHTML = '';

  const label = document.createElement('span');
  label.textContent = `Signed in as ${user.username}`;
  const logoutBtn = document.createElement('button');
  logoutBtn.textContent = 'Log out';
  logoutBtn.addEventListener('click', logout);

  authStatus.append(label, logoutBtn);
  loadEvents();
}

async function logout() {
  await api('/api/logout', { method: 'POST' });
  currentUser = null;
  authStatus.innerHTML = '';
  appSection.classList.add('hidden');
  authSection.classList.remove('hidden');
}

// ---------- Events ----------
eventForm.addEventListener('submit', async e => {
  e.preventDefault();
  eventError.textContent = '';

  const payload = {
    title: document.getElementById('event-title').value.trim(),
    date: document.getElementById('event-date').value,
    time: document.getElementById('event-time').value,
    location: document.getElementById('event-location').value.trim(),
    description: document.getElementById('event-description').value.trim(),
  };

  try {
    await api('/api/events', { method: 'POST', body: JSON.stringify(payload) });
    eventForm.reset();
    loadEvents();
  } catch (err) {
    eventError.textContent = err.message;
  }
});

async function loadEvents() {
  const events = await api('/api/events');
  renderEvents(events);
}

function formatDate(dateStr, timeStr) {
  const dt = new Date(`${dateStr}T${timeStr}`);
  return dt.toLocaleString(undefined, {
    weekday: 'short', month: 'short', day: 'numeric',
    hour: 'numeric', minute: '2-digit'
  });
}

function renderEvents(events) {
  eventsList.innerHTML = '';

  if (events.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'empty-note';
    empty.textContent = 'No events yet. Be the first to post one.';
    eventsList.appendChild(empty);
    return;
  }

  events.forEach(event => {
    const card = document.createElement('div');
    card.className = 'event-card';

    const header = document.createElement('div');
    header.className = 'event-header';

    const titleBlock = document.createElement('div');
    const title = document.createElement('h3');
    title.className = 'event-title';
    title.textContent = event.title;
    const meta = document.createElement('div');
    meta.className = 'event-meta';
    meta.textContent = `${formatDate(event.date, event.time)}${event.location ? ' · ' + event.location : ''} · posted by ${event.creator}`;
    titleBlock.append(title, meta);
    header.appendChild(titleBlock);

    card.appendChild(header);

    if (event.description) {
      const desc = document.createElement('p');
      desc.className = 'event-description';
      desc.textContent = event.description;
      card.appendChild(desc);
    }

    const footer = document.createElement('div');
    footer.className = 'event-footer';

    const count = document.createElement('span');
    count.className = 'rsvp-count';
    count.textContent = `${event.rsvp_count} going`;

    const actions = document.createElement('div');
    actions.className = 'event-actions';

    const rsvpBtn = document.createElement('button');
    rsvpBtn.className = 'rsvp-btn' + (event.is_rsvped ? ' going' : '');
    rsvpBtn.textContent = event.is_rsvped ? "I'm going ✓" : 'RSVP';
    rsvpBtn.addEventListener('click', () => toggleRsvp(event.id));
    actions.appendChild(rsvpBtn);

    if (event.created_by === currentUser.id) {
      const delBtn = document.createElement('button');
      delBtn.className = 'delete-btn';
      delBtn.textContent = 'Delete';
      delBtn.addEventListener('click', () => deleteEvent(event.id));
      actions.appendChild(delBtn);
    }

    footer.append(count, actions);
    card.appendChild(footer);
    eventsList.appendChild(card);
  });
}

async function toggleRsvp(eventId) {
  await api(`/api/events/${eventId}/rsvp`, { method: 'POST' });
  loadEvents();
}

async function deleteEvent(eventId) {
  await api(`/api/events/${eventId}`, { method: 'DELETE' });
  loadEvents();
}

// ---------- Bootstrap: check if already logged in ----------
(async function init() {
  try {
    const user = await api('/api/me');
    onLoggedIn(user);
  } catch {
    // not logged in, show auth screen (default state)
  }
})();
