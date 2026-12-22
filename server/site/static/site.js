// Everything here is an extra: without JavaScript the page still reads from top to bottom.
document.documentElement.classList.add('js');
{
  const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
  const make = (tag, props) => Object.assign(document.createElement(tag), props);
  const calm = matchMedia('(prefers-reduced-motion:reduce)'), small = matchMedia('(max-width:1240px)');

  // ---- the town: choosing a project opens its card and turns everything else white
  const town = $('#town'), card = $('#card'), fade = $('.fade', town);
  const layer = (name, cls) => {      // a picture on top of the town, in the wide or the tall version
    const kind = small.matches ? 'tall' : 'wide', [a, b] = small.matches ? [800, 1290] : [1440, 2560], img = make('img', {className: cls, alt: ''});
    img.sizes = '100vw'; img.srcset = `static/img/${kind}-${name}-${a}.webp ${a}w, static/img/${kind}-${name}-${b}.webp ${b}w`;
    fade.before(img); return img;
  };
  let layers = {}, open = null;
  const pale = () => layers.pale ??= layer('white', 'pale');
  const cut = name => layers[name] ??= layer('cut-' + name, 'cut cut-' + name);
  const paint = async name => {       // name: the project that keeps its colour, or null for the whole town in colour
    if (name) await Promise.all([pale(), cut(name)].map(i => i.decode().catch(() => {})));
    if ((open?.dataset.pick ?? null) !== name) return;             // another choice was made while the pictures loaded
    const white = town.classList.contains('picked');
    for (const [key, img] of Object.entries(layers)) if (key !== 'pale') {
      img.style.transition = white && name ? '' : name ? 'none' : 'opacity 0s .55s';
      img.classList.toggle('on', key === name);
    }
    town.classList.toggle('picked', !!name);
  };
  const shut = back => { if (!open) return; const was = open; open = null; was.setAttribute('aria-expanded', 'false'); card.hidden = true; paint(null); if (back) was.focus({preventScroll: true}); };
  for (const pin of $$('.pin a')) {
    const name = pin.dataset.pick;
    pin.setAttribute('role', 'button'); pin.setAttribute('aria-expanded', 'false'); pin.setAttribute('aria-controls', 'card');
    for (const early of ['pointerenter', 'focus']) pin.addEventListener(early, () => { pale(); cut(name); });
    pin.addEventListener('keydown', e => { if (e.key === ' ') { e.preventDefault(); pin.click(); } });
    pin.addEventListener('click', e => {
      e.preventDefault();
      if (open === pin) return shut();
      open?.setAttribute('aria-expanded', 'false'); open = pin; pin.setAttribute('aria-expanded', 'true');
      $('h2', card).textContent = pin.textContent; $('.state', card).textContent = pin.dataset.state;
      $('.ask', card).textContent = 'What we want to find out: ' + pin.dataset.ask; $('.more', card).href = pin.hash;
      card.dataset.for = name; card.hidden = false; paint(name);
      const {bottom} = card.getBoundingClientRect();              // on a phone the card opens under the town
      if (bottom > innerHeight) scrollBy({top: bottom - innerHeight + 16, behavior: calm.matches ? 'auto' : 'smooth'});
    });
  }
  $('.shut', card).addEventListener('click', () => shut(true));
  $('.more', card).addEventListener('click', () => shut());
  town.addEventListener('click', e => { if (!e.target.closest('.pin, .card')) shut(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') shut(true); });
  small.addEventListener('change', () => { shut(); for (const i of Object.values(layers)) i.remove(); layers = {}; });
  addEventListener('load', () => setTimeout(pale, 600));           // ready before the first click

  // ---- the lights round the buttons: off when out of sight
  new IntersectionObserver(([e]) => town.classList.toggle('away', !e.isIntersecting)).observe(town);
  // ---- copy buttons
  for (const b of $$('[data-copy]')) b.addEventListener('click', async () => {
    const from = document.getElementById(b.dataset.copy);
    try { await navigator.clipboard.writeText(from.textContent); b.textContent = 'Copied'; $('#said').textContent = 'Copied'; }
    catch { getSelection().selectAllChildren(from); b.textContent = 'Selected'; $('#said').textContent = 'Text selected. Copy it with your keyboard.'; }
    setTimeout(() => { b.textContent = 'Copy'; $('#said').textContent = ''; }, 2500);
  });
}
