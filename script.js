document.addEventListener("DOMContentLoaded", function () {
  // Mobile menu toggle
  const menuIcon = document.getElementById("menu-icon");
  const navLinks = document.querySelector(".nav-links");

  if (menuIcon && navLinks) {
    menuIcon.addEventListener("click", function () {
      navLinks.classList.toggle("active");
    });
  }

  // Highlight active menu link
  const currentPath = window.location.pathname.split("/").pop();
  const navLinkEls = document.querySelectorAll("nav a");
  navLinkEls.forEach(link => {
    const href = link.getAttribute("href");
    if (href === currentPath) {
      link.classList.add("active");
    } else {
      link.classList.remove("active");
    }
  });

  // Theme toggle
  const themeToggle = document.getElementById("theme-toggle");
  const currentTheme = localStorage.getItem("theme");
  if (currentTheme === "dark") {
    document.body.classList.add("dark");
  }
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      document.body.classList.toggle("dark");
      localStorage.setItem("theme", document.body.classList.contains("dark") ? "dark" : "light");
    });
  }

  // Animate on scroll
  if (typeof AOS !== "undefined") {
    AOS.init({ duration: 800, easing: "ease-in-out", once: true });
  }

  // Scroll-to-top button
  const scrollTopBtn = document.querySelector(".scroll-top");
  if (scrollTopBtn) {
    window.onscroll = function () {
      if (document.body.scrollTop > 100 || document.documentElement.scrollTop > 100) {
        scrollTopBtn.style.display = "block";
      } else {
        scrollTopBtn.style.display = "none";
      }
    };
    scrollTopBtn.addEventListener("click", function () {
      document.body.scrollTop = 0;
      document.documentElement.scrollTop = 0;
    });
  }

  // Animate donate form
  const formSection = document.querySelector(".donate-form");
  if (formSection) {
    formSection.style.opacity = 0;
    formSection.style.transform = "translateY(20px)";
    setTimeout(() => {
      formSection.style.transition = "all 1s ease";
      formSection.style.opacity = 1;
      formSection.style.transform = "translateY(0)";
    }, 300);
  }

  // Real-Time Counters
  const counters = document.querySelectorAll(".counter");
  if (counters.length) {
    const speed = 200;
    const runCounters = () => {
      counters.forEach(counter => {
        const updateCount = () => {
          const target = +counter.getAttribute("data-target");
          const count = +counter.innerText;
          const inc = Math.ceil(target / speed);
          if (count < target) {
            counter.innerText = count + inc;
            setTimeout(updateCount, 20);
          } else {
            counter.innerText = target.toLocaleString();
          }
        };
        updateCount();
      });
    };

    const impactSection = document.getElementById("impact");
    let fired = false;
    if (impactSection) {
      window.addEventListener("scroll", () => {
        const sectionPos = impactSection.getBoundingClientRect().top;
        const screenPos = window.innerHeight;
        if (sectionPos < screenPos && !fired) {
          runCounters();
          fired = true;
        }
      });
    }
  }

  // ========== AJAX Submit: Donation Form ==========
  const donationForm = document.getElementById("donationForm");
  if (donationForm) {
    donationForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const formData = new FormData(donationForm);

      try {
        const response = await fetch('/submit-donation', {
          method: 'POST',
          body: formData
        });

        const result = await response.json();

        if (response.ok) {
          alert(result.message); // You can customize this alert to a nicer UI message
          donationForm.reset();
        } else {
          alert(result.error || "Failed to submit donation.");
        }
      } catch (error) {
        alert("Network error. Please try again.");
      }
    });
  }

  // ========== AJAX Submit: Volunteer Form ==========
  const volunteerForm = document.getElementById("volunteerForm");
  if (volunteerForm) {
    volunteerForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const formData = new FormData(volunteerForm);

      try {
        const response = await fetch('/submit-volunteer', {
          method: 'POST',
          body: formData
        });

        const result = await response.json();

        if (response.ok) {
          alert(result.message);
          volunteerForm.reset();
        } else {
          alert(result.error || "Failed to submit volunteer request.");
        }
      } catch (error) {
        alert("Network error. Please try again.");
      }
    });
  }

  // ========== LOGIN FORM ==========
  const loginForm = document.querySelector('form[action="/login"]');
  if (loginForm) {
    loginForm.addEventListener("submit", async function (e) {
      e.preventDefault();

      const formData = new FormData(loginForm);
      const message = document.getElementById("login-message");

      try {
        const response = await fetch('/login', {
          method: 'POST',
          body: formData,
        });

        if (response.redirected) {
          window.location.href = response.url;
        } else {
          const text = await response.text();
          message.textContent = text;
          message.style.color = "red";
        }
      } catch (error) {
        message.textContent = "❌ Network error. Please try again.";
        message.style.color = "red";
      }
    });
  }

  // ========== REGISTER FORM ==========
  const registerForm = document.querySelector('form[action="/register"]');
  if (registerForm) {
    registerForm.addEventListener("submit", async function (e) {
      e.preventDefault();

      const formData = new FormData(registerForm);
      let message = document.getElementById("register-message");
      if (!message) {
        message = document.createElement('p');
        message.id = "register-message";
        registerForm.appendChild(message);
      }

      try {
        const response = await fetch('/register', {
          method: 'POST',
          body: formData,
        });

        if (response.redirected) {
          window.location.href = response.url;
        } else {
          const text = await response.text();
          message.textContent = text;
          message.style.color = "red";
        }
      } catch (error) {
        message.textContent = "❌ Network error. Please try again.";
        message.style.color = "red";
      }
    });
  }
});

// Smooth anchor scroll
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener("click", function (e) {
    const href = this.getAttribute("href");
    const target = document.querySelector(href);
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: "smooth" });
    }
  });
});

// Chat toggle
function toggleChat() {
  const chatBox = document.getElementById("chatBox");
  if (chatBox) {
    chatBox.style.display = chatBox.style.display === "flex" ? "none" : "flex";
  }
}

// Other existing JS (like image preview, prediction fetch etc.) remains unchanged
// Detect page image preview and upload handling

document.addEventListener('DOMContentLoaded', () => {
  const imageInput = document.getElementById('image');
  const previewContainer = document.getElementById('preview-container');
  const previewImage = document.getElementById('preview');
  const form = document.getElementById('uploadForm');
  const resultDiv = document.getElementById('result');

  if (imageInput) {
    // Image preview
    imageInput.addEventListener('change', function() {
      const file = this.files[0];
      if (file) {
        const reader = new FileReader();

        reader.addEventListener('load', function() {
          previewImage.setAttribute('src', this.result);
          previewContainer.style.display = 'block';
        });

        reader.readAsDataURL(file);
      } else {
        previewContainer.style.display = 'none';
        previewImage.setAttribute('src', '');
      }
    });
  }

  if (form) {
    // Form submission
    form.addEventListener('submit', async function(e) {
      e.preventDefault();

      resultDiv.textContent = 'Detecting...';

      const formData = new FormData();
      formData.append('image', imageInput.files[0]);

      try {
        const response = await fetch('/predict', {
          method: 'POST',
          body: formData
        });

        const data = await response.json();

        if (response.ok) {
          if (data.result && !data.result.error) {
            resultDiv.textContent = `Result: ${data.result.label} (Confidence: ${(data.result.confidence * 100).toFixed(2)}%)`;
          } else if (data.result && data.result.error) {
            resultDiv.textContent = `Error: ${data.result.error}`;
          } else {
            resultDiv.textContent = 'Unknown response from server.';
          }
        } else {
          resultDiv.textContent = `Error: ${data.error || 'Failed to get prediction'}`;
        }
      } catch (error) {
        resultDiv.textContent = 'Error connecting to server.';
        console.error(error);
      }
    });
  }
});
