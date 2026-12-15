/* ==========================================================================
   Explore the World — Core Site Interactions
   ========================================================================== */

(() => {
  "use strict";

  const reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

  /* 1. Sticky Header Elevation */
  const initHeaderScroll = () => {
    const header = document.getElementById("site-header");
    if (!header) return;

    const updateHeaderState = () => {
      header.classList.toggle("is-scrolled", window.scrollY > 12);
    };

    updateHeaderState();
    window.addEventListener("scroll", updateHeaderState, { passive: true });
  };

  /* 2. Dialog Light-Dismiss Fallback (for browsers without closedby="any") */
  const attachDialogLightDismissFallback = (dialog) => {
    if (!dialog || "closedBy" in HTMLDialogElement.prototype) return;

    const isOutside = (event) => {
      const rect = dialog.getBoundingClientRect();
      return (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      );
    };

    let pressedOutside = false;

    dialog.addEventListener("pointerdown", (event) => {
      pressedOutside = isOutside(event);
    });

    dialog.addEventListener("pointerup", (event) => {
      if (pressedOutside && isOutside(event)) {
        dialog.close();
      }
      pressedOutside = false;
    });
  };

  /* 3. Accessible Mobile Navigation Drawer */
  const initMobileDrawer = () => {
    const drawer = document.getElementById("mobile-nav-drawer");
    const openBtn = document.getElementById("mobile-nav-open");
    const closeBtn = document.getElementById("mobile-nav-close");

    if (!drawer || !openBtn || typeof drawer.showModal !== "function") return;

    attachDialogLightDismissFallback(drawer);

    openBtn.addEventListener("click", () => {
      drawer.showModal();
      openBtn.setAttribute("aria-expanded", "true");
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        drawer.close();
      });
    }

    drawer.addEventListener("close", () => {
      openBtn.setAttribute("aria-expanded", "false");
    });

    drawer.querySelectorAll("a[href]").forEach((link) => {
      link.addEventListener("click", () => {
        drawer.close();
      });
    });
  };

  /* 4. Back-to-Top Button */
  const initBackToTop = () => {
    const btn = document.getElementById("back-to-top");
    if (!btn) return;

    btn.hidden = false;

    const updateVisibility = () => {
      btn.classList.toggle("is-visible", window.scrollY > 420);
    };

    updateVisibility();
    window.addEventListener("scroll", updateVisibility, { passive: true });

    btn.addEventListener("click", () => {
      window.scrollTo({
        top: 0,
        behavior: reducedMotionQuery.matches ? "auto" : "smooth",
      });
    });
  };

  /* 5. Scroll-Triggered Reveal Animations (Content & Media) */
  const initScrollReveal = () => {
    const targets = document.querySelectorAll(".reveal, .reveal-media");
    if (!targets.length) return;

    if (
      reducedMotionQuery.matches ||
      typeof IntersectionObserver !== "function"
    ) {
      targets.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    document.documentElement.classList.add("js-reveal");

    const observer = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            obs.unobserve(entry.target);
          }
        });
      },
      {
        threshold: 0.08,
        rootMargin: "0px 0px -24px 0px",
      }
    );

    targets.forEach((el) => observer.observe(el));
  };

  /* 6. Accessible Form Validation Sync (:user-invalid + ARIA + fallback) */
  const initFormValidation = () => {
    const form = document.querySelector(".contact-form");
    if (!form) return;

    const supportsUserInvalid = CSS.supports("selector(:user-invalid)");
    const dirtyState = new WeakMap();

    const linkError = (el, shown) => {
      const errorId = el.dataset.error;
      if (!errorId) return;
      const ids = (el.getAttribute("aria-describedby") || "")
        .split(/\s+/)
        .filter((id) => id && id !== errorId);
      if (shown) ids.push(errorId);
      if (ids.length) el.setAttribute("aria-describedby", ids.join(" "));
      else el.removeAttribute("aria-describedby");
    };

    const syncField = (el) => {
      if (!el.matches?.("input, select, textarea")) return;

      const isInvalid = supportsUserInvalid
        ? el.matches(":user-invalid")
        : Boolean(dirtyState.get(el)?.showError) && !el.validity.valid;

      if (!supportsUserInvalid && dirtyState.get(el)?.showError) {
        el.classList.toggle("user-invalid-fallback", !el.validity.valid);
        el.classList.toggle("user-valid-fallback", el.validity.valid);
      }

      el.setAttribute("aria-invalid", isInvalid ? "true" : "false");
      linkError(el, isInvalid);
    };

    form.querySelectorAll("input, select, textarea").forEach((el) => {
      el.setAttribute("aria-invalid", "false");
    });

    form.addEventListener(
      "blur",
      (event) => {
        const el = event.target;
        if (!el.matches?.("input, select, textarea")) return;
        if (!supportsUserInvalid) {
          const state = dirtyState.get(el) || { interacted: false, showError: false };
          if (state.interacted) state.showError = true;
          dirtyState.set(el, state);
        }
        syncField(el);
      },
      true
    );

    form.addEventListener("input", (event) => {
      const el = event.target;
      if (!el.matches?.("input, select, textarea")) return;
      if (!supportsUserInvalid) {
        const state = dirtyState.get(el) || { interacted: false, showError: false };
        state.interacted = true;
        dirtyState.set(el, state);
      }
      syncField(el);
    });

    form.addEventListener(
      "change",
      (event) => {
        const el = event.target;
        if (!el.matches?.("select")) return;
        if (!supportsUserInvalid) {
          dirtyState.set(el, { interacted: true, showError: true });
        }
        syncField(el);
      },
      true
    );

    form.addEventListener(
      "invalid",
      (event) => {
        const el = event.target;
        if (!supportsUserInvalid) {
          dirtyState.set(el, { interacted: true, showError: true });
        }
        syncField(el);
      },
      true
    );

    form.addEventListener("reset", () => {
      window.setTimeout(() => {
        form.querySelectorAll("input, select, textarea").forEach((el) => {
          dirtyState.delete(el);
          el.classList.remove("user-invalid-fallback", "user-valid-fallback");
          el.setAttribute("aria-invalid", "false");
          linkError(el, false);
        });
      }, 0);
    });
  };

  window.__etwAttachDialogLightDismiss = attachDialogLightDismissFallback;

  document.addEventListener("DOMContentLoaded", () => {
    initHeaderScroll();
    initMobileDrawer();
    initBackToTop();
    initScrollReveal();
    initFormValidation();
  });
})();
