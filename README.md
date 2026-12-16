# Explore the World

**Discover. Travel. Explore.**

**Explore the World** is a travel information and inspiration web application built with Python Flask, semantic HTML5, modern CSS, and vanilla JavaScript, packaged for consistent execution with Docker.

---

## Features

- **Five-Page Editorial Experience**:
  - **Home (`/`)**: Full-bleed hero banner, brand introduction, featured destinations preview, travel inspiration pillars, gallery mosaic, popular packages preview, and call-to-action.
  - **Destinations (`/destinations`)**: Curated showcase for Paris (France), Bali (Indonesia), Switzerland, Agra (India), and Tokyo (Japan) with highlights and links to holiday packages.
  - **Gallery (`/gallery`)**: Responsive photo gallery with category filtering (*All Locations*, *Heritage*, *Mountains*, *Beaches & Lakes*) and an accessible modal lightbox with keyboard navigation (`Esc`, `ArrowLeft`, `ArrowRight`) and local image fallbacks.
  - **Packages (`/packages`)**: Four curated Indian travel packages (*Goa Beach Holiday*, *Kerala Backwaters*, *Manali Mountain Adventure*, *Rajasthan Royal Tour*) with approximate INR pricing and a responsive comparison table.
  - **Contact (`/contact`)**: Validated enquiry form (`full_name`, `email`, `phone`, `subject`, `message`) with Flask flash feedback, prefilled details when signed in, contact placeholder details, and an interactive FAQ accordion.
  - **Authentication (`/signup`, `/login`, `/logout`)**: SQLite-backed user registration and sign-in with Werkzeug password hashing, anti-CSRF tokens, accessible show/hide password toggles, and session-aware navigation across all pages.
- **Reusable Jinja2 Architecture**: Shared `base.html`, `navbar.html`, `footer.html`, and `flash_messages.html` components.
- **Accessible & Responsive Design**: Keyboard navigation, skip-to-content link, accessible mobile drawer, `:user-invalid` validation sync, `prefers-reduced-motion` support, and fluid layouts from `320px` mobile screens to desktop displays.

---

## Technology Stack

- **Backend**: Python 3.14 (Docker) / Python 3.x, Flask (`>=3.0,<4.0`)
- **Frontend**: Jinja2 templates, semantic HTML5, modular CSS (custom properties, Grid, Flexbox, container queries), vanilla JavaScript
- **Testing**: `pytest`
- **Containerization**: Docker (`python:3.14-slim`)

---

## Project Directory Structure

```text
Simple-website-Docker/
├── app.py
├── auth.py
├── routes.py
├── contact.py
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── .dockerignore
├── README.md
├── templates/
│   ├── base.html
│   ├── components/
│   │   ├── navbar.html
│   │   ├── footer.html
│   │   └── flash_messages.html
│   └── pages/
│       ├── index.html
│       ├── destinations.html
│       ├── gallery.html
│       ├── packages.html
│       ├── contact.html
│       ├── login.html
│       └── signup.html
├── static/
│   ├── css/
│   │   ├── base.css
│   │   ├── components.css
│   │   └── pages/
│   │       ├── home.css
│   │       ├── destinations.css
│   │       ├── gallery.css
│   │       ├── packages.css
│   │       ├── contact.css
│   │       └── auth.css
│   ├── js/
│   │   ├── main.js
│   │   └── gallery.js
│   └── images/
│       ├── agra.jpg
│       ├── bali.jpg
│       ├── home-banner.png
│       ├── Jaipur.jpg
│       ├── Kerala.jpg
│       ├── Manali.jpg
│       ├── paris.jpg
│       ├── switzerland.jpg
│       └── tokyo.jpg
└── tests/
    ├── conftest.py
    └── test_app.py
```

---

## Prerequisites

- **Python 3.10+** and `pip` (for local development and testing)
- **Docker** (optional, for containerized builds and runs)

---

## Local Setup & Running Flask

1. **Create and activate a virtual environment**:

   On Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS / Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements-dev.txt
   ```

3. **Run the Flask application**:
   ```bash
   python app.py
   ```

4. **Open in your browser**:
   - Local URL: `http://localhost:5000` (or `http://127.0.0.1:5000`)

---

## Running Tests

Run the `pytest` suite from the project root:

```bash
python -m pytest -q
```

---

## Docker Setup

1. **Build the Docker image**:
   ```bash
   docker build -t explore-the-world .
   ```

2. **Run the Docker container**:
   ```bash
   docker run --rm -p 5000:5000 explore-the-world
   ```

3. **Open in your browser**:
   - Local URL: `http://localhost:5000`
