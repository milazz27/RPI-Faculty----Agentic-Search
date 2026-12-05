// Faculty Finder front end: landing page, search, 3D faculty map, and detail panel.
// The map is drawn on a <canvas> (no Plotly) so dragging uses pointer capture
// and never "sticks" when the mouse is released outside the map.

const body = document.body;
const searchForm = document.getElementById('search-form');
const queryInput = document.getElementById('q');
const searchButton = searchForm.querySelector('button[type="submit"]');
const statusLine = document.getElementById('search-status');
const resultsLayout = document.getElementById('results-layout');
const stage = document.getElementById('faculty-plot');
const canvas = document.getElementById('map-canvas');
const context = canvas.getContext('2d');
const labelLayer = document.getElementById('map-labels');
const miniCard = document.getElementById('mini-card');
const list = document.getElementById('faculty-list');
const legend = document.getElementById('department-legend');
const resetView = document.getElementById('reset-view');
const detailContact = document.getElementById('detail-contact');
const detailResearch = document.getElementById('detail-research');
const detailProfile = document.getElementById('detail-profile');

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const LABELED_MATCHES = 6;        // how many top matches get a name label on the map
const CAMERA_DISTANCE = 450;      // perspective strength (bigger = flatter)
const DEFAULT_VIEW = { yaw: -0.6, pitch: 0.5, zoom: 1.1 };

let matches = [];
let currentQuery = '';
let selectedId = null;
let hoveredId = null;             // faculty id, 'sun', or null
let view = { ...DEFAULT_VIEW };
let projected = [];               // screen positions from the last frame
let stars = [];
let size = { width: 0, height: 0, ratio: 1 };
let lastInteraction = 0;
let velocity = { yaw: 0, pitch: 0 };
let frameRequested = false;
let searchToken = 0;
const pointers = new Map();
let drag = null;

// ---------- small DOM helpers ----------

function node(tag, className, value) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (value !== undefined) element.textContent = value;
  return element;
}

function departmentDot(color) {
  const dot = node('span', 'dot');
  dot.style.setProperty('--dot-color', color);
  dot.setAttribute('aria-hidden', 'true');
  return dot;
}

function setStatus(message, isError = false) {
  statusLine.textContent = message;
  statusLine.classList.toggle('is-error', isError);
}

// ---------- page states (landing <-> results) ----------

function withTransition(update) {
  if (document.startViewTransition && !reducedMotion.matches) {
    document.startViewTransition(update);
  } else {
    update();
  }
}

function showResultsPage() {
  if (body.classList.contains('is-results')) return;
  withTransition(() => {
    body.classList.replace('is-home', 'is-results');
  });
}

function showHomePage() {
  searchToken += 1;
  withTransition(() => {
    body.classList.replace('is-results', 'is-home');
    resultsLayout.hidden = true;
    resetView.hidden = true;
    setStatus('');
  });
  queryInput.focus();
}

// ---------- detail panel ----------

function addCollapsible(label, value) {
  const term = node('dt', '', label);
  const description = node('dd');
  const text = node('p', 'detail-text', value);
  description.append(text);
  if (value.length > 320) {
    text.classList.add('is-clamped');
    const toggle = node('button', 'show-more', 'Show more');
    toggle.type = 'button';
    toggle.setAttribute('aria-expanded', 'false');
    toggle.addEventListener('click', () => {
      const expanded = text.classList.toggle('is-clamped') === false;
      toggle.textContent = expanded ? 'Show less' : 'Show more';
      toggle.setAttribute('aria-expanded', String(expanded));
    });
    description.append(toggle);
  }
  detailResearch.append(term, description);
}

function addContact(icon, label, value, href) {
  const item = node('li');
  item.innerHTML = icon;
  const content = node('span');
  content.append(node('span', 'contact-label', label));
  if (href) {
    const link = node('a', '', value);
    link.href = href;
    content.append(link);
  } else {
    content.append(node('span', '', value));
  }
  item.append(content);
  detailContact.append(item);
}

const CONTACT_ICONS = {
  phone: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>',
  email: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/></svg>',
  office: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/></svg>',
};

function selectFaculty(id) {
  const faculty = matches.find(member => member.id === id);
  if (!faculty) return;
  selectedId = id;

  document.getElementById('detail-name').textContent = faculty.name;
  document.getElementById('detail-department').textContent = faculty.department;
  document.getElementById('detail-color').style.setProperty('--dot-color', faculty.color);
  const title = document.getElementById('detail-title');
  title.textContent = faculty.title;
  title.hidden = !faculty.title;

  detailContact.replaceChildren();
  if (faculty.phone) addContact(CONTACT_ICONS.phone, 'Phone', faculty.phone, 'tel:' + faculty.phone.replace(/[^\d+]/g, ''));
  if (faculty.email) addContact(CONTACT_ICONS.email, 'Email', faculty.email, 'mailto:' + faculty.email);
  if (faculty.office) addContact(CONTACT_ICONS.office, 'Office', faculty.office);
  detailContact.hidden = !detailContact.children.length;

  detailResearch.replaceChildren();
  const focus = faculty.primary_focus || faculty.other_focus || faculty.research_areas;
  for (const [label, value] of [
    ['Bio', faculty.bio],
    ['Research focus', focus],
    ['Research summary', faculty.summary],
  ]) {
    if (value) addCollapsible(label, value);
  }

  detailProfile.hidden = !faculty.profile_url;
  if (faculty.profile_url) detailProfile.href = faculty.profile_url;
  else detailProfile.removeAttribute('href');
  document.getElementById('faculty-detail').scrollTop = 0;

  for (const button of list.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.facultyId === id));
  }
  requestFrame();
}

// ---------- list + legend ----------

function renderMatches() {
  list.replaceChildren();
  legend.replaceChildren();
  matches.forEach((faculty, index) => {
    const button = node('button', 'match-row');
    button.type = 'button';
    button.dataset.facultyId = faculty.id;
    const label = node('span');
    label.append(node('span', 'match-name', faculty.name), node('span', 'match-department muted', faculty.department));
    button.append(node('span', 'match-rank', String(index + 1)), departmentDot(faculty.color), label);
    button.addEventListener('click', () => selectFaculty(faculty.id));
    button.addEventListener('mouseenter', () => { hoveredId = faculty.id; requestFrame(); });
    button.addEventListener('mouseleave', () => { hoveredId = null; requestFrame(); });
    const item = node('li');
    item.append(button);
    list.append(item);
  });

  const departments = new Map(matches.map(faculty => [faculty.department, faculty.color]));
  for (const [department, color] of departments) {
    const item = node('li', '', department);
    item.prepend(departmentDot(color));
    legend.append(item);
  }

  labelLayer.replaceChildren();
  for (const faculty of matches) {
    const label = node('span', 'map-label', faculty.name);
    label.dataset.facultyId = faculty.id;
    faculty.labelElement = label;
    labelLayer.append(label);
  }
}

// ---------- 3D map ----------

function resizeCanvas() {
  const rect = stage.getBoundingClientRect();
  const ratio = Math.min(window.devicePixelRatio || 1, 2);
  size = { width: rect.width, height: rect.height, ratio };
  canvas.width = Math.round(rect.width * ratio);
  canvas.height = Math.round(rect.height * ratio);
  canvas.style.width = rect.width + 'px';
  canvas.style.height = rect.height + 'px';
  // A fixed pseudo-random star field so it doesn't flicker between frames.
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  stars = Array.from({ length: Math.round(rect.width * rect.height / 2600) }, () => ({
    x: random() * rect.width, y: random() * rect.height, r: random() * 1.1 + 0.2, a: random() * 0.5 + 0.15,
  }));
  requestFrame();
}

function project([x, y, z]) {
  const scale = Math.min(size.width, size.height) / 230 * view.zoom;
  const cosYaw = Math.cos(view.yaw), sinYaw = Math.sin(view.yaw);
  const cosPitch = Math.cos(view.pitch), sinPitch = Math.sin(view.pitch);
  const x1 = x * cosYaw - y * sinYaw;
  const y1 = x * sinYaw + y * cosYaw;
  const depth = y1 * cosPitch - z * sinPitch;
  const up = z * cosPitch + y1 * sinPitch;
  const perspective = CAMERA_DISTANCE / (CAMERA_DISTANCE + depth);
  return {
    x: size.width / 2 + x1 * scale * perspective,
    y: size.height / 2 - up * scale * perspective,
    depth,
    perspective,
  };
}

function orbRadius(faculty, perspective) {
  const base = faculty.id === selectedId ? 13 : faculty.id === hoveredId ? 12 : 9;
  return Math.max(5, base * perspective * Math.min(1.25, Math.max(0.85, view.zoom)));
}

function drawRings() {
  context.lineWidth = 1.2;
  for (const fraction of [0.25, 0.5, 0.75, 1]) {
    const radius = 100 * fraction;
    context.beginPath();
    for (let step = 0; step <= 96; step += 1) {
      const angle = Math.PI * 2 * step / 96;
      const point = project([radius * Math.cos(angle), radius * Math.sin(angle), 0]);
      if (step === 0) context.moveTo(point.x, point.y);
      else context.lineTo(point.x, point.y);
    }
    context.strokeStyle = fraction === 1 ? 'rgba(150, 170, 210, 0.38)' : 'rgba(150, 170, 210, 0.2)';
    context.stroke();
  }
}

function drawSun(point) {
  const glow = context.createRadialGradient(point.x, point.y, 0, point.x, point.y, 52 * point.perspective);
  glow.addColorStop(0, 'rgba(255, 231, 163, 0.9)');
  glow.addColorStop(0.35, 'rgba(255, 214, 120, 0.45)');
  glow.addColorStop(1, 'rgba(255, 214, 120, 0)');
  context.fillStyle = glow;
  context.beginPath();
  context.arc(point.x, point.y, 52 * point.perspective, 0, Math.PI * 2);
  context.fill();
  context.beginPath();
  context.arc(point.x, point.y, (hoveredId === 'sun' ? 21 : 19) * point.perspective, 0, Math.PI * 2);
  context.fillStyle = '#ffd678';
  context.fill();
  context.lineWidth = 3;
  context.strokeStyle = '#fff0c7';
  context.stroke();
}

function drawOrb(faculty, point, radius) {
  const active = faculty.id === selectedId || faculty.id === hoveredId;
  context.save();
  if (active) {
    context.shadowColor = faculty.color;
    context.shadowBlur = 22;
  }
  const fill = context.createRadialGradient(point.x - radius * 0.35, point.y - radius * 0.35, radius * 0.1, point.x, point.y, radius);
  fill.addColorStop(0, '#ffffff');
  fill.addColorStop(0.25, faculty.color);
  fill.addColorStop(1, faculty.color);
  context.globalAlpha = Math.min(1, 0.55 + point.perspective * 0.45);
  context.fillStyle = fill;
  context.beginPath();
  context.arc(point.x, point.y, radius, 0, Math.PI * 2);
  context.fill();
  context.restore();
  context.lineWidth = faculty.id === selectedId ? 2.5 : 1;
  context.strokeStyle = faculty.id === selectedId ? '#ffffff' : 'rgba(10, 16, 32, 0.8)';
  context.stroke();
}

function drawFrame(time) {
  frameRequested = false;
  if (body.classList.contains('is-home') || resultsLayout.hidden || !matches.length || !size.width) return;

  const idle = time - lastInteraction > 3500;
  const interacting = drag || pointers.size;
  if (!interacting) {
    // Glide after a drag, then fall back to a slow orbit when idle.
    view.yaw += velocity.yaw;
    view.pitch = clampPitch(view.pitch + velocity.pitch);
    velocity.yaw *= 0.92;
    velocity.pitch *= 0.92;
    if (Math.abs(velocity.yaw) < 0.0001) velocity.yaw = 0;
    if (Math.abs(velocity.pitch) < 0.0001) velocity.pitch = 0;
    if (idle && !hoveredId && !reducedMotion.matches) view.yaw += 0.0018;
  }

  context.setTransform(size.ratio, 0, 0, size.ratio, 0, 0);
  context.clearRect(0, 0, size.width, size.height);
  for (const star of stars) {
    context.fillStyle = `rgba(255, 255, 255, ${star.a})`;
    context.fillRect(star.x, star.y, star.r, star.r);
  }
  drawRings();

  const sun = { id: 'sun', point: project([0, 0, 0]) };
  const items = matches.map(faculty => ({ id: faculty.id, faculty, point: project(faculty.position) }));
  items.push(sun);
  items.sort((a, b) => b.point.depth - a.point.depth);

  const selected = items.find(item => item.id === selectedId);
  if (selected) {
    context.setLineDash([4, 5]);
    context.lineWidth = 1.2;
    context.strokeStyle = 'rgba(255, 255, 255, 0.45)';
    context.beginPath();
    context.moveTo(sun.point.x, sun.point.y);
    context.lineTo(selected.point.x, selected.point.y);
    context.stroke();
    context.setLineDash([]);
  }

  projected = [];
  for (const item of items) {
    if (item.id === 'sun') {
      drawSun(item.point);
      projected.push({ id: 'sun', x: item.point.x, y: item.point.y, r: 19 * item.point.perspective, depth: item.point.depth });
    } else {
      const radius = orbRadius(item.faculty, item.point.perspective);
      drawOrb(item.faculty, item.point, radius);
      projected.push({ id: item.id, x: item.point.x, y: item.point.y, r: radius, depth: item.point.depth });
    }
  }
  placeOverlays();

  if (!reducedMotion.matches || velocity.yaw || velocity.pitch) requestFrame();
}

function placeOverlays() {
  const cardId = hoveredId || selectedId;
  const byId = new Map(projected.map(item => [item.id, item]));
  const taken = [];   // boxes already used, so labels never overlap
  const overlaps = box => taken.some(other =>
    box.left < other.right && box.right > other.left && box.top < other.bottom && box.bottom > other.top);

  const sun = byId.get('sun');
  if (sun) taken.push({ left: sun.x - sun.r - 6, top: sun.y - sun.r - 6, right: sun.x + sun.r + 6, bottom: sun.y + sun.r + 6 });

  const point = cardId && byId.get(cardId);
  if (point) {
    if (miniCard.dataset.for !== cardId) fillMiniCard(cardId);
    miniCard.hidden = false;
    const width = miniCard.offsetWidth;
    const height = miniCard.offsetHeight;
    let left = point.x + point.r + 10;
    let top = point.y - height - 6;
    if (left + width > size.width - 8) left = point.x - point.r - 10 - width;
    if (top < 8) top = point.y + point.r + 8;
    left = Math.max(8, Math.min(left, size.width - width - 8));
    top = Math.max(8, Math.min(top, size.height - height - 8));
    miniCard.style.transform = `translate(${left}px, ${top}px)`;
    taken.push({ left, top, right: left + width, bottom: top + height });
  } else {
    miniCard.hidden = true;
  }

  // Labels go to the strongest matches first; one that would collide is skipped.
  matches.forEach((faculty, index) => {
    const label = faculty.labelElement;
    const orb = byId.get(faculty.id);
    let show = orb && faculty.id !== cardId && index < LABELED_MATCHES;
    if (show) {
      label.hidden = false;
      faculty.labelWidth ||= label.offsetWidth;
      const box = { left: orb.x + orb.r + 4, top: orb.y - 11, right: orb.x + orb.r + 10 + faculty.labelWidth, bottom: orb.y + 11 };
      show = !overlaps(box) && box.right < size.width;
      if (show) taken.push(box);
    }
    label.hidden = !show;
    if (show) {
      label.style.transform = `translate(${orb.x + orb.r + 6}px, ${orb.y}px) translateY(-50%)`;
      label.style.opacity = String(Math.max(0.5, Math.min(1, 1 - orb.depth / 220)));
    }
  });
}

function fillMiniCard(id) {
  miniCard.dataset.for = id;
  const color = document.getElementById('mini-color');
  const department = document.getElementById('mini-department');
  const name = document.getElementById('mini-name');
  const title = document.getElementById('mini-title');
  if (id === 'sun') {
    color.style.setProperty('--dot-color', '#ffd678');
    department.textContent = 'Search query';
    name.textContent = currentQuery;
    title.textContent = matches.length + (matches.length === 1 ? ' faculty match' : ' faculty matches');
    title.hidden = false;
    return;
  }
  const faculty = matches.find(member => member.id === id);
  color.style.setProperty('--dot-color', faculty.color);
  department.textContent = faculty.department;
  name.textContent = faculty.name;
  title.textContent = faculty.title;
  title.hidden = !faculty.title;
}

function requestFrame() {
  if (!frameRequested) {
    frameRequested = true;
    requestAnimationFrame(drawFrame);
  }
}

function clampPitch(pitch) {
  return Math.max(-1.35, Math.min(1.35, pitch));
}

function hitTest(clientX, clientY) {
  const rect = stage.getBoundingClientRect();
  const x = clientX - rect.left;
  const y = clientY - rect.top;
  // Front-most first so overlapping orbs pick the one you can see.
  const ordered = [...projected].sort((a, b) => a.depth - b.depth);
  return ordered.find(item => Math.hypot(item.x - x, item.y - y) <= item.r + 5)?.id ?? null;
}

function pinchDistance() {
  const [a, b] = [...pointers.values()];
  return Math.hypot(a.x - b.x, a.y - b.y);
}

stage.addEventListener('pointerdown', event => {
  if (event.button !== 0 && event.pointerType === 'mouse') return;
  stage.setPointerCapture(event.pointerId);
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  velocity = { yaw: 0, pitch: 0 };
  lastInteraction = performance.now();
  if (pointers.size === 1) {
    drag = { startX: event.clientX, startY: event.clientY, lastX: event.clientX, lastY: event.clientY, moved: false };
  } else if (pointers.size === 2) {
    drag = { pinch: pinchDistance(), zoom: view.zoom, moved: true };
  }
});

stage.addEventListener('pointermove', event => {
  if (!pointers.has(event.pointerId)) {
    if (event.pointerType === 'mouse') {
      const hit = hitTest(event.clientX, event.clientY);
      if (hit !== hoveredId) {
        hoveredId = hit;
        requestFrame();
      }
      stage.style.cursor = hit ? 'pointer' : 'grab';
    }
    return;
  }
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  lastInteraction = performance.now();
  if (pointers.size === 2 && drag?.pinch) {
    view.zoom = Math.max(0.5, Math.min(3, drag.zoom * pinchDistance() / drag.pinch));
  } else if (drag && !drag.pinch) {
    const dx = event.clientX - drag.lastX;
    const dy = event.clientY - drag.lastY;
    if (!drag.moved && Math.hypot(event.clientX - drag.startX, event.clientY - drag.startY) > 4) {
      drag.moved = true;
      hoveredId = null;
      stage.style.cursor = 'grabbing';
    }
    if (drag.moved) {
      view.yaw += dx * 0.008;
      view.pitch = clampPitch(view.pitch + dy * 0.006);
      velocity = { yaw: dx * 0.008, pitch: dy * 0.006 };
    }
    drag.lastX = event.clientX;
    drag.lastY = event.clientY;
  }
  requestFrame();
});

function endPointer(event) {
  if (!pointers.has(event.pointerId)) return;
  pointers.delete(event.pointerId);
  if (event.type === 'pointerup' && drag && !drag.moved && !drag.pinch) {
    const hit = hitTest(event.clientX, event.clientY);
    if (hit && hit !== 'sun') selectFaculty(hit);
  }
  if (!pointers.size) {
    drag = null;
    stage.style.cursor = 'grab';
  }
  lastInteraction = performance.now();
  requestFrame();
}

stage.addEventListener('pointerup', endPointer);
stage.addEventListener('pointercancel', endPointer);
stage.addEventListener('lostpointercapture', endPointer);
stage.addEventListener('pointerleave', event => {
  if (event.pointerType === 'mouse' && !pointers.size && hoveredId) {
    hoveredId = null;
    requestFrame();
  }
});
window.addEventListener('blur', () => {
  pointers.clear();
  drag = null;
});

stage.addEventListener('wheel', event => {
  event.preventDefault();
  view.zoom = Math.max(0.5, Math.min(3, view.zoom * Math.exp(-event.deltaY * 0.0015)));
  lastInteraction = performance.now();
  requestFrame();
}, { passive: false });

new ResizeObserver(resizeCanvas).observe(stage);
// Label widths change once the web font loads, so measure again.
document.fonts?.ready.then(() => { for (const faculty of matches) faculty.labelWidth = 0; requestFrame(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) requestFrame(); });

resetView.addEventListener('click', () => {
  view = { ...DEFAULT_VIEW };
  velocity = { yaw: 0, pitch: 0 };
  requestFrame();
});

// ---------- search ----------

async function search(query, { updateHistory = true } = {}) {
  query = query.trim();
  if (!query) {
    setStatus('Enter a research topic to search.', true);
    queryInput.focus();
    return;
  }
  if (window.location.protocol === 'file:') {
    showResultsPage();
    setStatus('Open the page through the local faculty search server (serve.py) to run a query.', true);
    return;
  }

  const token = ++searchToken;
  queryInput.value = query;
  if (updateHistory) history.pushState({ q: query }, '', '?q=' + encodeURIComponent(query));
  showResultsPage();
  searchButton.disabled = true;
  resetView.hidden = true;
  resultsLayout.hidden = true;
  setStatus('Finding faculty matches…');

  try {
    const response = await fetch('/api/search?' + new URLSearchParams({ q: query }));
    const result = await response.json();
    if (token !== searchToken) return;
    if (!response.ok) throw new Error(result.error || 'Faculty search is unavailable.');

    matches = result.faculty;
    currentQuery = result.query;
    if (!matches.length) {
      setStatus('No faculty matches for “' + result.query + '”. Try another research topic.');
      return;
    }

    hoveredId = null;
    miniCard.dataset.for = '';
    view = { ...DEFAULT_VIEW };
    renderMatches();
    resultsLayout.hidden = false;
    resetView.hidden = false;
    setStatus(matches.length + (matches.length === 1 ? ' match' : ' matches') + ' for “' + result.query + '”');
    lastInteraction = performance.now();
    resizeCanvas();
    selectFaculty(matches[0].id);
  } catch (error) {
    if (token === searchToken) setStatus(error.message || 'Faculty search is unavailable.', true);
  } finally {
    if (token === searchToken) searchButton.disabled = false;
  }
}

searchForm.addEventListener('submit', event => {
  event.preventDefault();
  search(queryInput.value);
});

for (const button of document.querySelectorAll('.suggestions button')) {
  button.addEventListener('click', () => search(button.dataset.query));
}

document.getElementById('home-link').addEventListener('click', event => {
  event.preventDefault();
  if (body.classList.contains('is-home')) return;
  history.pushState({}, '', window.location.pathname);
  showHomePage();
});

window.addEventListener('popstate', () => {
  const query = new URLSearchParams(window.location.search).get('q');
  if (query) search(query, { updateHistory: false });
  else if (body.classList.contains('is-results')) showHomePage();
});

const solarSystem = document.querySelector('.solar-system svg');
function syncSolarSystemMotion() {
  if (reducedMotion.matches) solarSystem.pauseAnimations();
  else solarSystem.unpauseAnimations();
}
reducedMotion.addEventListener('change', syncSolarSystemMotion);
syncSolarSystemMotion();

const initialQuery =new URLSearchParams(window.location.search).get('q');
if (initialQuery) search(initialQuery, { updateHistory: false });