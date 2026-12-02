const searchForm = document.getElementById('search-form');
const queryInput = document.getElementById('q');
const searchButton = searchForm.querySelector('button');
const statusLine = document.getElementById('search-status');
const resultsLayout = document.getElementById('results-layout');
const plot = document.getElementById('faculty-plot');
const mapFrame = plot.closest('.map-frame');
const list = document.getElementById('faculty-list');
const legend = document.getElementById('department-legend');
const resetView = document.getElementById('reset-view');
const detailResearch = document.getElementById('detail-research');
const detailProfile = document.getElementById('detail-profile');

let matches = [];
let camera;
let plotReady = false;
let clickHandlerAttached = false;

function node(tag, className, value) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = value;
  return element;
}

function departmentDot(color) {
  const dot = node('span', 'dot', '');
  dot.style.setProperty('--dot-color', color);
  dot.setAttribute('aria-hidden', 'true');
  return dot;
}

function selectFaculty(id) {
  const faculty = matches.find(member => member.id === id);
  if (!faculty) return;

  document.getElementById('detail-name').textContent = faculty.name;
  document.getElementById('detail-department').textContent = faculty.department;
  document.getElementById('detail-color').style.setProperty('--dot-color', faculty.color);
  const title = document.getElementById('detail-title');
  title.textContent = faculty.title;
  title.hidden = !faculty.title;
  document.getElementById('detail-score').textContent = 'Cosine similarity ' + faculty.similarity.toFixed(3);

  detailResearch.replaceChildren();
  for (const [label, value] of [
    ['Research focus', faculty.primary_focus],
    ['Other focus areas', faculty.other_focus],
    ['Research areas', faculty.research_areas],
    ['Research summary', faculty.summary],
    ['Research centers', faculty.research_centers],
  ]) {
    if (value) detailResearch.append(node('dt', '', label), node('dd', '', value));
  }
  detailProfile.hidden = !faculty.profile_url;
  if (faculty.profile_url) detailProfile.href = faculty.profile_url;
  else detailProfile.removeAttribute('href');

  for (const button of list.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.facultyId === id));
  }
  if (plotReady) {
    const facultyTrace = plot.data.findIndex(trace => trace.meta === 'faculty');
    const sizes = matches.map(member => member.id === id ? 11 : 7);
    Plotly.restyle(plot, { 'marker.size': [sizes] }, [facultyTrace]);
  }
}

function renderMatches() {
  list.replaceChildren();
  legend.replaceChildren();
  for (const faculty of matches) {
    const button = node('button', 'match-row', '');
    button.type = 'button';
    button.dataset.facultyId = faculty.id;
    const label = document.createElement('span');
    label.append(node('span', 'match-name', faculty.name), node('span', 'match-department muted', faculty.department));
    button.append(departmentDot(faculty.color), label, node('span', 'match-score', faculty.similarity.toFixed(3)));
    button.addEventListener('click', () => selectFaculty(faculty.id));

    const item = document.createElement('li');
    item.append(button);
    list.append(item);
  }

  const departments = new Map(matches.map(faculty => [faculty.department, faculty.color]));
  for (const [department, color] of departments) {
    const item = node('li', '', department);
    item.prepend(departmentDot(color));
    legend.append(item);
  }
}

async function renderPlot(figure) {
  camera = structuredClone(figure.layout.scene.camera);
  await Plotly.react(plot, figure.data, figure.layout, {
    responsive: true,
    scrollZoom: true,
    displayModeBar: false,
  });
  if (!clickHandlerAttached) {
    plot.on('plotly_click', event => {
      const point = event.points.find(candidate => candidate.data.meta === 'faculty');
      if (point) selectFaculty(point.customdata[0]);
    });
    clickHandlerAttached = true;
  }
  plotReady = true;
  resetView.hidden = false;
}

function setStatus(message, isError = false) {
  statusLine.textContent = message;
  statusLine.classList.toggle('is-error', isError);
}

async function search() {
  const query = queryInput.value.trim();
  if (!query) {
    setStatus('Enter a research topic to search.', true);
    queryInput.focus();
    return;
  }
  if (window.location.protocol === 'file:') {
    setStatus('Open the mockup through the local faculty search server to run a query.', true);
    return;
  }
  if (searchButton.disabled) return;

  searchButton.disabled = true;
  resetView.hidden = true;
  plotReady = false;
  resultsLayout.hidden = true;
  setStatus('Finding faculty matches…');

  try {
    const params = new URLSearchParams({ q: query });
    const response = await fetch('/api/search?' + params);
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Faculty search is unavailable.');

    matches = result.faculty;
    if (!matches.length) {
      setStatus('No faculty matches for “' + result.query + '”. Try another research topic.');
      return;
    }

    renderMatches();
    mapFrame.hidden = false;
    resultsLayout.hidden = false;
    const count = matches.length;
    const message = count + (count === 1 ? ' match' : ' matches') + ' for “' + result.query + '”';
    try {
      await renderPlot(result.figure);
      setStatus(message);
    } catch (error) {
      console.error('Faculty map could not render', error);
      mapFrame.hidden = true;
      setStatus(message + '. The 3D map is unavailable in this browser.', true);
    }
    selectFaculty(matches[0].id);
  } catch (error) {
    setStatus(error.message || 'Faculty search is unavailable.', true);
  } finally {
    searchButton.disabled = false;
  }
}

searchForm.addEventListener('submit', event => {
  event.preventDefault();
  search();
});
resetView.addEventListener('click', () => Plotly.relayout(plot, { 'scene.camera': structuredClone(camera) }));
search();
