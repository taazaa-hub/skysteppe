(function () {
  const track = document.getElementById('carTrack');
  if (!track) return;

  function step() {
    const card = track.querySelector('.reco-card');
    return card ? card.offsetWidth + 20 : track.clientWidth;
  }

  const next = document.querySelector('.car-btn.next');
  const prev = document.querySelector('.car-btn.prev');
  if (!next || !prev) return;

  next.addEventListener('click', function () {
    track.scrollBy({ left: step(), behavior: 'smooth' });
  });
  prev.addEventListener('click', function () {
    track.scrollBy({ left: -step(), behavior: 'smooth' });
  });
})();