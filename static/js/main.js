// Navbar scroll effect
const navbar = document.getElementById('navbar');
if (navbar) {
  window.addEventListener('scroll', () => {
    navbar.classList.toggle('scrolled', window.scrollY > 50);
  });
}

// Auto-dismiss flash messages after 4s
document.querySelectorAll('.flash').forEach(el => {
  setTimeout(() => el.remove(), 4000);
});

// Confirm watch resume dialog
(function() {
  const resumeInfo = document.querySelector('.watch-resume-info');
  if (resumeInfo) {
    const text = resumeInfo.textContent.trim();
    if (text && !sessionStorage.getItem('resume-shown-' + location.pathname)) {
      sessionStorage.setItem('resume-shown-' + location.pathname, '1');
    }
  }
})();
