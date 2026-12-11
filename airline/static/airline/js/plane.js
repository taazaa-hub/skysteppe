(function () {
  // Хулгана/trackpad-тай төхөөрөмж дээр л ажиллана (утас, таблет дээр ажиллахгүй)
  const hasMouse = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (!hasMouse) return;

  const plane = document.getElementById('plane-cursor');
  if (!plane) return;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ease = reduceMotion ? 1 : 0.25;

  document.body.classList.add('has-plane');

  let x = window.innerWidth / 2, y = window.innerHeight / 2;
  let tx = x, ty = y;
  let angle = 0;

  document.addEventListener('mousemove', (e) => {
    tx = e.clientX;
    ty = e.clientY;
    plane.classList.add('visible');

    const overText = e.target.closest('input, textarea');
    plane.classList.toggle('hidden', !!overText);

    const overLink = e.target.closest('a, button, label');
    plane.classList.toggle('big', !!overLink);
  });

  document.addEventListener('mouseleave', () => plane.classList.remove('visible'));
  document.addEventListener('mousedown', () => plane.classList.add('press'));
  document.addEventListener('mouseup', () => plane.classList.remove('press'));

  function animate() {
    const dx = tx - x;
    const dy = ty - y;

    x += dx * ease;
    y += dy * ease;

    if (Math.hypot(dx, dy) > 3) {
      const target = Math.atan2(dy, dx) * 180 / Math.PI + 90;
      let diff = target - angle;
      diff = ((diff + 540) % 360) - 180;
      angle += diff * 0.2;
    }

    plane.style.transform =
      `translate(${x}px, ${y}px) translate(-50%, -50%) rotate(${angle}deg)`;
    requestAnimationFrame(animate);
  }
  animate();
})();