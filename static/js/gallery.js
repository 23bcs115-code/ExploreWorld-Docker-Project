/* ==========================================================================
   Explore the World — Gallery Filtering & Accessible Lightbox
   ========================================================================== */

(() => {
  "use strict";

  document.addEventListener("DOMContentLoaded", () => {
    const grid = document.getElementById("gallery-grid");
    const filterButtons = Array.from(document.querySelectorAll(".filter-btn"));
    const cards = Array.from(document.querySelectorAll(".photo-card"));
    const countLabel = document.getElementById("gallery-count");

    const lightbox = document.getElementById("lightbox");
    const lightboxImg = document.getElementById("lightbox-img");
    const lightboxCaption = document.getElementById("lightbox-caption");
    const lightboxCounter = document.getElementById("lightbox-counter");
    const lightboxStage = lightbox ? lightbox.querySelector(".lightbox-dialog__stage") : null;
    const closeBtn = document.getElementById("lightbox-close");
    const prevBtn = document.getElementById("lightbox-prev");
    const nextBtn = document.getElementById("lightbox-next");

    if (!cards.length) return;

    /* 1. Graceful Local Image Fallback for External Gallery Photos */
    document.querySelectorAll("img[data-fallback]").forEach((img) => {
      const applyFallback = () => {
        const fallbackSrc = img.dataset.fallback;
        if (fallbackSrc && img.getAttribute("src") !== fallbackSrc) {
          img.src = fallbackSrc;
        }
      };

      if (img.complete && img.naturalWidth === 0) {
        applyFallback();
      } else {
        img.addEventListener("error", applyFallback, { once: true });
      }
    });

    /* 2. Category Filtering */
    const updateCount = (visibleCount) => {
      if (!countLabel) return;
      const noun = visibleCount === 1 ? "photograph" : "photographs";
      countLabel.textContent = `Showing ${visibleCount} ${noun}`;
    };

    const filterGallery = (category, activeBtn) => {
      filterButtons.forEach((btn) => {
        const isCurrent = btn === activeBtn;
        btn.classList.toggle("active", isCurrent);
        btn.setAttribute("aria-pressed", isCurrent ? "true" : "false");
      });

      if (grid) {
        grid.classList.toggle("is-filtered", category !== "all");
      }

      let visibleCount = 0;
      cards.forEach((card) => {
        const matches =
          category === "all" || card.dataset.category === category;
        card.hidden = !matches;
        if (matches) {
          visibleCount += 1;
          card.classList.add("is-visible");
          const media = card.querySelector(".reveal-media");
          if (media) media.classList.add("is-visible");
        }
      });

      updateCount(visibleCount);
    };

    filterButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const category = btn.dataset.filter || "all";
        filterGallery(category, btn);
      });
    });

    /* 3. Accessible Lightbox (<dialog>) */
    if (!lightbox || !lightboxImg || !lightboxCaption) return;

    if (typeof window.__etwAttachDialogLightDismiss === "function") {
      window.__etwAttachDialogLightDismiss(lightbox);
    }

    let currentIndex = 0;

    const getVisibleCards = () => cards.filter((card) => !card.hidden);

    const renderLightboxItem = (index) => {
      const visibleCards = getVisibleCards();
      if (!visibleCards.length) return;

      const wrappedIndex =
        ((index % visibleCards.length) + visibleCards.length) %
        visibleCards.length;
      currentIndex = wrappedIndex;

      const card = visibleCards[wrappedIndex];
      const img = card.querySelector("img");
      const titleEl = card.querySelector(".photo-card__title") || card.querySelector("figcaption");

      if (img) {
        lightboxImg.hidden = false;
        lightboxImg.src = img.currentSrc || img.src;
        lightboxImg.alt = img.alt || "";
      }

      if (titleEl) {
        lightboxCaption.textContent = titleEl.textContent.trim();
      }

      if (lightboxCounter) {
        lightboxCounter.textContent = `Photo ${wrappedIndex + 1} of ${visibleCards.length}`;
      }

      const hasMultiple = visibleCards.length > 1;
      if (prevBtn) prevBtn.disabled = !hasMultiple;
      if (nextBtn) nextBtn.disabled = !hasMultiple;
    };

    const openLightboxForCard = (card) => {
      const visibleCards = getVisibleCards();
      const index = visibleCards.indexOf(card);
      if (index === -1) return;

      renderLightboxItem(index);
      if (typeof lightbox.showModal === "function") {
        lightbox.showModal();
      } else {
        lightbox.setAttribute("open", "");
      }
    };

    const closeLightbox = () => {
      if (typeof lightbox.close === "function" && lightbox.open) {
        lightbox.close();
      } else {
        lightbox.removeAttribute("open");
      }
    };

    lightbox.addEventListener("close", () => {
      lightboxImg.hidden = true;
      lightboxImg.removeAttribute("src");
    });

    cards.forEach((card) => {
      const trigger = card.querySelector(".photo-card__trigger");
      if (trigger) {
        trigger.addEventListener("click", () => openLightboxForCard(card));
      }

      const caption = card.querySelector("figcaption");
      if (caption) {
        caption.addEventListener("click", () => openLightboxForCard(card));
      }
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", closeLightbox);
    }

    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        renderLightboxItem(currentIndex - 1);
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        renderLightboxItem(currentIndex + 1);
      });
    }

    lightbox.addEventListener("keydown", (event) => {
      if (!lightbox.open) return;

      if (event.key === "ArrowLeft") {
        event.preventDefault();
        renderLightboxItem(currentIndex - 1);
      } else if (event.key === "ArrowRight") {
        event.preventDefault();
        renderLightboxItem(currentIndex + 1);
      }
    });

    /* Touch swipe support for mobile lightbox */
    if (lightboxStage) {
      let touchStartX = null;
      lightboxStage.addEventListener(
        "touchstart",
        (event) => {
          if (event.touches.length === 1) {
            touchStartX = event.touches[0].clientX;
          }
        },
        { passive: true }
      );

      lightboxStage.addEventListener(
        "touchend",
        (event) => {
          if (touchStartX === null || event.changedTouches.length !== 1) return;
          const deltaX = event.changedTouches[0].clientX - touchStartX;
          touchStartX = null;
          if (Math.abs(deltaX) > 48) {
            renderLightboxItem(deltaX > 0 ? currentIndex - 1 : currentIndex + 1);
          }
        },
        { passive: true }
      );
    }
  });
})();
