/**
 * scroll-reveal.js
 * IntersectionObserver-based scroll reveal for .reveal elements.
 */

/**
 * Initialize scroll reveal for all elements with the .reveal class.
 * Elements become visible when they enter the viewport.
 */
export function initScrollReveal() {
  const targets = document.querySelectorAll('.reveal');

  if (!targets.length) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    },
    {
      threshold: 0.1,
      rootMargin: '0px 0px -40px 0px',
    }
  );

  targets.forEach((el) => observer.observe(el));
}
