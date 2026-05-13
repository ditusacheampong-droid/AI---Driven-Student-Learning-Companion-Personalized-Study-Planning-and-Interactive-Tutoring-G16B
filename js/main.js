(function () {
  'use strict';

  const header = document.querySelector('.header');
  const menuToggle = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.nav');
  const navLinks = document.querySelectorAll('.nav-link');

  // Mobile menu toggle
  if (menuToggle && nav) {
    menuToggle.addEventListener('click', function () {
      const isOpen = nav.classList.contains('is-open');
      nav.classList.toggle('is-open');
      menuToggle.setAttribute('aria-label', isOpen ? 'Open menu' : 'Close menu');
      menuToggle.classList.toggle('is-open', !isOpen);
      document.body.classList.toggle('menu-open', !isOpen);
    });
  }

  // Close mobile menu when a link is clicked
  navLinks.forEach(function (link) {
    link.addEventListener('click', function () {
      nav.classList.remove('is-open');
      menuToggle.classList.remove('is-open');
      menuToggle.setAttribute('aria-label', 'Open menu');
      document.body.classList.remove('menu-open');
    });
  });

  // Optional: header background on scroll
  if (header) {
    function onScroll() {
      if (window.scrollY > 20) {
        header.classList.add('is-scrolled');
      } else {
        header.classList.remove('is-scrolled');
      }
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Fallback: if hero image fails to load, circle still has a gradient (handled in CSS)
  const heroImg = document.querySelector('.hero-circle-img');
  if (heroImg) {
    heroImg.addEventListener('error', function () {
      this.style.display = 'none';
    });
  }
})();
