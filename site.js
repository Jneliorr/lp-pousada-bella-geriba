"use strict";

const one = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const twoDigits = value => String(value).padStart(2, "0");
const wrap = (i, n) => (i + n) % n;
const header = one("#header");
const menu = one(".menu");
const mobile = window.matchMedia("(max-width: 1000px)");
const navigation = all("#nav a");
const sections = navigation.map(a => one(a.hash));

function toggleMenu(open) {
  header.classList.toggle("menu-open", open);
  menu.setAttribute("aria-expanded", String(open));
  menu.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
}
menu.addEventListener("click", e => {
  const open = !header.classList.contains("menu-open");
  toggleMenu(open);
  if (open && e.detail === 0) navigation[0].focus();
});
document.addEventListener("click", e => {
  if (!e.target.closest(".menu") && header.classList.contains("menu-open")) toggleMenu(false);
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && header.classList.contains("menu-open")) {
    toggleMenu(false);
    menu.focus();
  }
});
header.addEventListener("focusout", e => {
  if (!header.contains(e.relatedTarget)) toggleMenu(false);
});
mobile.addEventListener("change", () => toggleMenu(false));
function updateHeader() {
  header.classList.toggle("scrolled", window.scrollY > 55);
  sections.forEach((section, i) => {
    const rect = section.getBoundingClientRect();
    if (rect.top <= 130 && rect.bottom > 130) navigation[i].setAttribute("aria-current", "location");
    else navigation[i].removeAttribute("aria-current");
  });
}
window.addEventListener("scroll", updateHeader, {passive:true});
updateHeader();

const photos = {
  piscina: ["piscina.jpg", "Piscina e jardim"],
  varanda: ["varanda.webp", "Varanda no jardim"],
  duplo: ["duplo.webp", "Quarto duplo com varanda"],
  cafe: ["cafe.webp", "Café da manhã"],
  patio: ["patio.jpg", "Pátio da piscina"],
  jardim: ["jardim.webp", "Sombra no jardim"],
  suite: ["suite.webp", "Suíte de casal"],
  sacada: ["sacada.webp", "Rede na sacada"],
  coqueiro: ["coqueiro.webp", "Da varanda para a piscina"],
  triplo: ["triplo.webp", "Quarto triplo"],
  quarto: ["quarto.webp", "Suíte com vista para o verde"],
  mesa: ["mesa.webp", "Mesa do café da manhã"],
  lounge: ["lounge.webp", "Varanda ao lado da piscina"],
  quadruplo: ["quadruplo.webp", "Quarto quádruplo"],
  rede: ["rede.webp", "Varanda com rede"],
  recepcao: ["recepcao.webp", "Entrada da pousada"],
  terraco: ["terraco.webp", "Terraço da suíte"],
  anoitecer: ["anoitecer.webp", "Piscina ao anoitecer"]
};
const album = one("#album");
const viewer = one("#viewer");
const lightbox = one("#lightbox");
const gallery = Object.keys(photos);
const highlights = ["piscina","varanda","duplo","cafe","jardim"];
let current = 0;
let frame = 0;
function picture(key) {
  const img = new Image();
  img.alt = photos[key][1];
  img.src = "assets/" + photos[key][0];
  return img;
}
function showFrame(step) {
  frame = wrap(frame + step, highlights.length);
  const key = highlights[frame];
  const stage = one(".scenery");
  const img = picture(key === "piscina" && window.innerWidth <= 760 ? "coqueiro" : key);
  const old = one(".current", stage);
  stage.append(img);
  img.decode().then(() => {
    if (key !== highlights[frame] || img !== stage.lastElementChild) {
      img.remove();
      return;
    }
    old.classList.remove("current");
    img.classList.add("current");
    one(".counter").textContent = twoDigits(frame+1);
    one(".progress i").style.width = (frame+1)*100/highlights.length + "%";
    one(".frame-label").textContent = photos[key][1];
    setTimeout(() => old.remove(), 1100);
  }).catch(() => img.remove());
}
all("[data-hero]").forEach(btn => btn.addEventListener("click", () => showFrame(+btn.dataset.hero)));
function enableSwipe(element, callback) {
  let start;
  element.addEventListener("touchstart", e => {start = e.touches[0];}, {passive:true});
  element.addEventListener("touchend", e => {
    if (!start || e.touches.length) return;
    const dx = e.changedTouches[0].clientX - start.clientX;
    const dy = e.changedTouches[0].clientY - start.clientY;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 1.6 * Math.abs(dy)) callback(dx < 0 ? 1 : -1);
    start = null;
  }, {passive:true});
}
enableSwipe(one(".hero"), showFrame);

function showGallery(key) {
  if (!album.childElementCount) {
    for (const id of gallery) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "picture";
      btn.dataset.photo = id;
      const img = picture(id);
      img.loading = "lazy";
      btn.append(img);
      album.append(btn);
    }
  }
  const full = Boolean(key);
  album.hidden = full;
  lightbox.hidden = !full;
  if (full) {
    current = gallery.indexOf(key);
    const img = one("#large-photo");
    img.src = "assets/" + photos[key][0];
    img.alt = photos[key][1];
    one("figcaption").textContent = (current+1) + " / " + gallery.length + "　·　" + img.alt;
  }
  if (!viewer.open) viewer.showModal();
  viewer.scrollTop = 0;
}
function stepImage(dir) { showGallery(gallery[wrap(current+dir,gallery.length)]); }
document.addEventListener("click", e => {
  const btn = e.target.closest("button");
  if (!btn) return;
  if (btn.dataset.photo) showGallery(btn.dataset.photo);
  if (btn.hasAttribute("data-album")) showGallery();
  if (btn.dataset.step) stepImage(+btn.dataset.step);
  if (btn.hasAttribute("data-close")) btn.closest("dialog").close();
});
viewer.addEventListener("keydown", e => {
  if (lightbox.hidden) return;
  if (e.key === "ArrowRight") stepImage(1);
  if (e.key === "ArrowLeft") stepImage(-1);
});
enableSwipe(lightbox, stepImage);
const film = one("#film");
const video = one("video", film);
all("[data-movie]").forEach(btn => btn.addEventListener("click", () => {
  film.showModal();
  video.play().catch(() => video.focus());
}));
film.addEventListener("close", () => video.pause());
film.addEventListener("click", e => {
  if (e.target === film) film.close();
});

const roomImage = one(".room-image");
all("[data-room]").forEach(room => {
  room.addEventListener("toggle", () => {
    if (!room.open) return;
    const id = room.dataset.room;
    const img = picture(id);
    one("img",roomImage).replaceWith(img);
    roomImage.dataset.photo = id;
  });
});

// Pontos de acesso usados também no mapa e no vídeo. O centro de uma praia
// pode ficar longe do fim da rua indicada para chegar até ela.
const accessPoints = {
  geriba: "-22.778221,-41.905659",
  ferradurinha: "-22.780910,-41.899955",
  porto: "-22.769258,-41.911100",
  pedras: "-22.756115,-41.888159",
  orla: "-22.752657,-41.884211"
};
const routes = [
  ["geriba", "Praia de Geribá", "850 m", "A pé pela Rua Vieira Câmara até o acesso à praia. A faixa de areia é ampla e as ondas atraem surfistas."],
  ["ferradurinha", "Praia da Ferradurinha", "1,8 km", "Siga a pé em direção ao canto esquerdo de Geribá. Um caminho entre as casas leva à pequena enseada cercada por pedras."],
  ["porto", "Porto da Barra", "1,2 km", "Vá a pé até a orla de Manguinhos. Chegue antes do fim da tarde para ver o pôr do sol e jantar de frente para os barcos."],
  ["pedras", "Rua das Pedras", "3,2 km", "Vá de carro até as imediações do centro e siga a pé pelo calçadão de lojas, cafés e restaurantes."],
  ["orla", "Orla Bardot", "3,4 km", "De carro até a orla, junto à estátua de Brigitte Bardot. Continue a pé pela beira-mar, com vista para os barcos da Praia da Armação."]
];
function chooseRoute(id) {
  for (const [other] of routes) {
    const selected = other === id;
    one("#detail-" + other).hidden = !selected;
    one("#route-" + other).setAttribute("aria-expanded",String(selected));
    one("#mark-" + other).setAttribute("aria-pressed",String(selected));
  }
  for (const line of all(".track polyline")) {
    line.setAttribute("points", routePoints[id]);
    line.getAnimations().forEach(anim => {anim.cancel();anim.play();});
  }
}
routes.forEach(([key,name,distance,desc],i) => {
  const [x,y] = routePoints[key].split(" ").at(-1).split(",");
  const marker = document.createElement("button");
  marker.className = "marker";
  marker.id = "mark-" + key;
  marker.style.left = x/1688*100 + "%";
  marker.style.top = y/1536*100 + "%";
  marker.setAttribute("aria-label", "Mostrar rota para " + name);
  marker.setAttribute("aria-controls","detail-" + key);
  marker.textContent = twoDigits(i+1);
  marker.title = name;
  one(".map-art").append(marker);
  const card = document.createElement("div");
  card.className = "place";
  const url = new URL("https://www.google.com/maps/dir/");
  url.search = new URLSearchParams({
    api:1, origin:"-22.7708633,-41.9039611",
    destination:accessPoints[key],
    travelmode:i<3 ? "walking" : "driving"
  });
  card.innerHTML = '<button id="route-'+key+'" type="button" aria-controls="detail-'+key+'"><b>'+twoDigits(i+1)+'</b><span>'+name+'</span><small>'+distance+'</small></button>'+
    '<div id="detail-'+key+'"><p>'+desc+'</p><a target="_blank" rel="noopener" class="line-link">Abrir rota '+(i<3?'a pé':'de carro')+'<svg class="icon"><use href="#external"/></svg></a></div>';
  one("a",card).href = url;
  one("a",card).setAttribute("aria-label", "Abrir rota para " + name + " no Google Maps");
  one("#destinations").append(card);
  one("button",card).addEventListener("click", () => chooseRoute(key));
  marker.addEventListener("click", () => chooseRoute(key));
});
chooseRoute("geriba");

let pair = 0;
all("[data-review]").forEach(button => button.addEventListener("click", () => {
  pair = wrap(pair + Number(button.dataset.review),2);
  all(".quotes article").forEach(article => {
    all("blockquote",article).forEach((quote,i) => {
      quote.hidden = i !== pair;
      quote.nextElementSibling.hidden = i !== pair;
    });
  });
  one("#review-counter").textContent = twoDigits(pair+1) + " / 02";
}));

const checkIn = one('[name="checkin"]');
const checkOut = one('[name="checkout"]');
const adults = one('[name="group_adults"]');
function validDates() {
  const today = new Intl.DateTimeFormat("sv-SE", {
    timeZone:"America/Sao_Paulo",year:"numeric",month:"2-digit",day:"2-digit"
  }).format(new Date());
  checkIn.min = today;
  const first = checkIn.value > today ? checkIn.value : today;
  const nextDay = new Date(first + "T00:00:00Z");
  nextDay.setUTCDate(nextDay.getUTCDate() + 1);
  checkOut.min = nextDay.toISOString().slice(0,10);
  if (checkOut.value && checkOut.value < checkOut.min) checkOut.value = "";
}
validDates();
checkIn.addEventListener("change", validDates);
window.addEventListener("pageshow", validDates);
all("[data-people]").forEach(link => link.addEventListener("click", () => {
  adults.value = link.dataset.people;
}));

if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      entry.target.animate(
        [{ opacity: .25, transform: "translateY(20px)" }, { opacity: 1, transform: "none" }],
        { duration: 700, easing: "cubic-bezier(.2,.7,.2,1)" }
      );
    }
  }, { rootMargin: "0px 0px 25px" });
  all(".section h2, .intro-image, .movie-title, .mosaic, .room-layout").forEach(el => observer.observe(el));
}
